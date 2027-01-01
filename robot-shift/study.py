"""Freeze a fresh draw, evaluate all conditions or audit a released study."""

import argparse
import json
import math
import platform
import secrets
import statistics as stats
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path

import mujoco
import numpy

from run import simulate
from scenes import TASKS, Test

ROOT = Path(__file__).resolve().parent
FILES = (
    "assets/piper.xml",
    "requirements.txt",
    "scenes.py",
    "piper.py",
    "policy.py",
    "run.py",
    "study.py",
    "docs/protocol.md",
)
MODES = ("reference", "masked", "permuted")
LEVELS = ("standard", "stress")


def fingerprint():
    return {k: sha256((ROOT / k).read_bytes()).hexdigest() for k in FILES}


def write_data(path, obj):
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8"
    )


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def freeze(folder, n):
    if not 1 <= n <= 100000:
        raise ValueError("Use 1..100000 pairs per task")
    folder.mkdir(exist_ok=True, parents=True)
    if any((folder / k).exists() for k in ("plan.json", "trials.jsonl", "summary.json")):
        raise FileExistsError("Choose a new --out folder to protect earlier measurements")
    digest = fingerprint()
    fresh = secrets.SystemRandom().sample(range(100000, 2**31), len(TASKS) * n)
    plan = {
        "version": 1,
        "pairs": n,
        "sha256": digest,
        "runtime": {
            "python": platform.python_version(),
            "numpy": numpy.__version__,
            "mujoco": mujoco.__version__,
            "platform": platform.system(),
            "arch": platform.machine(),
        },
        "seeds": {task: fresh[i * n : (i + 1) * n] for i, task in enumerate(TASKS)},
    }
    write_data(folder / "plan.json", plan)
    print(f"Frozen {n} pairs per task in {folder / 'plan.json'}")


def jobs(folder):
    plan = load(folder / "plan.json")
    if plan["version"] != 1 or plan["sha256"] != fingerprint():
        raise ValueError("Evaluation files changed. Restore them or freeze a fresh draw under --out.")
    seeds = plan["seeds"]
    ordered = [(t, s) for t in TASKS for s in seeds[t]]
    if any(len(seeds[t]) != plan["pairs"] for t in TASKS) or len({s for t, s in ordered}) != len(
        ordered
    ):
        raise ValueError("Incomplete or repeated seeds")
    return ordered


def conditions(job):
    t, s = job
    for stress in (False, True):
        for flip in (False, True):
            for mode in MODES:
                yield Test(t, s, flip, stress), mode


def score(case, mode):
    return {"mode": mode, **simulate(case, masked=mode == "masked", permuted=mode == "permuted")}


def evaluate(job):
    return [score(c, mode) for c, mode in conditions(job)]


def interval(passed, n):
    """Wilson interval treating the layout and its twin as one Bernoulli observation."""
    z = 1.959963984540054
    p = passed / n
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0, min(1, (p + z * z / (2 * n) + s * r) / (1 + z * z / n))), 6) for s in (-1, 1)]


def summarize(folder):
    expected = jobs(folder)
    file = folder / "trials.jsonl"
    groups = {(t, lv, mode): [] for t in TASKS for lv in LEVELS for mode in MODES}
    mismatch = Counter()
    with file.open(encoding="utf-8") as handle:
        for job in expected:
            for case, mode in conditions(job):
                rec = json.loads(next(handle))
                for k, v in {
                    "task": case.task,
                    "seed": case.seed,
                    "flip": case.flip,
                    "stress": case.stress,
                    "mode": mode,
                    "masked": mode == "masked",
                    "passed": rec["reason"] == "pass",
                }.items():
                    if rec[k] != v or type(v) is not type(rec[k]):
                        raise ValueError(f"Invalid {k} for {case} / {mode}")
                if rec["passed"] and rec["events"]:
                    raise ValueError("A fault cannot pass")
                key = case.task, LEVELS[int(case.stress)]
                groups[*key, mode].append(rec)
                if mode == "permuted":
                    reference = groups[*key, "reference"][-1]
                    if {**rec, "mode": "reference"} != reference:
                        mismatch[key] += 1
        if handle.read().strip():
            raise ValueError("Unexpected additional results")
    rows = []
    for (t, lv, mode), records in groups.items():
        n = len(records) // 2
        pv = [r["passed"] for r in records]
        both = sum(a and b for a, b in zip(pv[::2], pv[1::2]))
        one = sum(pv) - 2 * both
        row = {
            "task": t,
            "level": lv,
            "mode": mode,
            "trials": len(pv),
            "passed": sum(pv),
            "pairs": n,
            "both": both,
            "one": one,
            "neither": n - both - one,
            "both_wilson95": interval(both, n),
            "failures": dict(Counter(r["reason"] for r in records if not r["passed"])),
        }
        if mode == "permuted":
            row["different_records"] = mismatch[t, lv]
        if t == "beam" and any(pv):
            times = [r["settled_s"] for r in records if r["passed"]]
            row["successful_recovery_median_s"] = round(stats.median(times), 3)
        rows.append(row)
    return {
        "total": len(expected) * 12,
        "plan_sha256": sha256((folder / "plan.json").read_bytes()).hexdigest(),
        "trials_sha256": sha256(file.read_bytes()).hexdigest(),
        "groups": rows,
    }


def run(folder, workers):
    ordered = jobs(folder)
    final = folder / "trials.jsonl"
    if final.exists() or (folder / "summary.json").exists():
        raise FileExistsError("For a replay use verify --all or a new --out with a copy of plan.json")
    temp = folder / "trials.partial"
    with temp.open("w", encoding="utf-8", newline="\n") as out, ProcessPoolExecutor(workers) as pool:
        for i, part in enumerate(pool.map(evaluate, ordered), 1):
            for rec in part:
                out.write(json.dumps(rec, separators=(",", ":"), allow_nan=False) + "\n")
            if i % 16 == 0 or i == len(ordered):
                out.flush()
                print(f"{i}/{len(ordered)} layouts, {i * 12} episodes", flush=True)
    temp.replace(final)
    write_data(folder / "summary.json", summarize(folder))


def replay(job):
    case, mode, reference = job
    current = score(case, mode)
    if reference != current:
        return (
            case,
            mode,
            reference["reason"],
            current["reason"],
            [k for k in current if current[k] != reference.get(k)],
        )
    return None


def verify(folder, workers, count, all_rows):
    summary = summarize(folder)
    if load(folder / "summary.json") != summary:
        raise ValueError("Summary or file digest does not match")
    print("Plan, ordering, record counts, file digests and summary verified.")
    if count > 0 or all_rows:
        check = []
        with (folder / "trials.jsonl").open(encoding="utf-8") as handle:
            per_task = Counter()
            for job in jobs(folder):
                per_task[job[0]] += 1
                for case, mode in conditions(job):
                    ref = json.loads(next(handle))
                    if (
                        all_rows
                        or per_task[job[0]] <= count
                        or (mode == "reference" and not ref["passed"])
                    ):
                        check.append((case, mode, ref))
        with ProcessPoolExecutor(workers) as pool:
            errors = [r for r in pool.map(replay, check, chunksize=4) if r is not None]
        if errors:
            raise ValueError(f"{len(errors)} reruns differed, first 3 are {errors[:3]}")
        print(f"Matched {len(check)} physics reruns including every reference failure.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "run", "verify"])
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    parser.add_argument("--pairs", type=int, default=256, help="fresh layouts per task at freeze")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument(
        "--sample",
        type=int,
        default=0,
        help="rerun first N layouts of each task and all reference failures",
    )
    parser.add_argument("--all", action="store_true", help="rerun every row in verify")
    args = parser.parse_args()
    if args.action == "freeze":
        freeze(args.out, args.pairs)
    elif args.action == "run":
        run(args.out, args.jobs)
    else:
        verify(args.out, args.jobs, args.sample, args.all)


if __name__ == "__main__":
    main()
