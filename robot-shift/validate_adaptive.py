"""Fourth beam study: replay the development sets and score untouched pairs."""

import argparse
import json
import secrets
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

import validate_guard as prior
from adaptive import AdaptiveBrake
from braking import BrakingPolicy
from confirm import digest
from guard import Guard
from run import simulate
from scenes import Test
from study import ROOT, interval, load, write_data

TARGET = ROOT / "results/adaptive"
SIZES = {"stress": 4096, "standard": 512, "shift": 1024, "edge": 1024, "shift_edge": 512}
POLICIES = {"braking": BrakingPolicy, "guard": Guard, "adaptive": AdaptiveBrake}
KNOWN = "replay/"


def signature():
    return {
        **prior.contract(),
        **{
            name: digest(ROOT / name)
            for name in (
                "adaptive.py",
                "validate_adaptive.py",
                "docs/adaptive-plan.md",
                "results/guard/plan.json",
                "results/guard/summary.json",
                "results/guard/trials.jsonl",
            )
        },
    }


def freeze(folder, small):
    if any((folder / name).exists() for name in ("plan.json", "trials.jsonl", "summary.json")):
        raise FileExistsError("Choose an empty output directory")
    if prior.compare(prior.TARGET) != load(prior.TARGET / "summary.json"):
        raise ValueError("Earlier data not reproducible")
    sig = signature()
    rng = secrets.SystemRandom()
    sets = {}
    used = set()
    for group, count in SIZES.items():
        chosen = []
        while len(chosen) < (small or count):
            s = rng.randrange(2**51, 2**52)
            if s in used or (group.endswith("edge") and not prior.edge(s)):
                continue
            used.add(s)
            chosen.append(s)
        sets[group] = chosen
    folder.mkdir(parents=True, exist_ok=True)
    write_data(folder / "plan.json", {"version": 1, "sha256": sig, "smoke": small, "sets": sets})
    print("Fresh paired layouts", len(used), flush=True)


def old_results():
    current = {}
    with (prior.TARGET / "trials.jsonl").open() as stream:
        for line in stream:
            r = json.loads(line)
            key = r["seed"], r["stress"], r["flip"]
            current.setdefault(key, {})[r["mode"]] = r
    return current


def schedule(folder):
    p = load(folder / "plan.json")
    if p["version"] != 1 or p["sha256"] != signature():
        raise ValueError("Study or previous results changed after freeze")
    small = p["smoke"]
    counters = Counter()
    for tag, c, mode in prior.cases(prior.TARGET):
        if mode != "guard":
            continue
        oldname = ("old_stress" if c.stress else "old_standard") if tag == prior.ARCHIVE else tag
        if not c.flip:
            counters[oldname] += 1
        if small and counters[oldname] > small:
            continue
        yield KNOWN + oldname, c, "adaptive"
    used = set()
    for tag, n in SIZES.items():
        sample = p["sets"][tag]
        if len(sample) != (small or n):
            raise ValueError("Sample size changed")
        for seed in sample:
            if (
                not 2**51 <= seed < 2**52
                or seed in used
                or (tag.endswith("edge") and not prior.edge(seed))
            ):
                raise ValueError("Overlapping or incorrect seed")
            used.add(seed)
            for flip in (False, True):
                for mode in POLICIES:
                    yield tag, Test("beam", seed, flip, tag != "standard"), mode


def score(job):
    tag, c, mode = job
    changed = tag.removeprefix(KNOWN).startswith("shift")
    with prior.generator("shift" if changed else "normal"):
        return {"set": tag, "mode": mode, **simulate(c, controller=POLICIES[mode])}


def stats(rs):
    passed = [r for r in rs if r["passed"]]
    pairs = [a["passed"] and b["passed"] for a, b in zip(rs[::2], rs[1::2])]
    return pairs, {
        "both": sum(pairs),
        "passed": len(passed),
        "wilson95": interval(sum(pairs), len(pairs)),
        "failures": dict(Counter(r["reason"] for r in rs if not r["passed"])),
        "median_success_recovery_s": median([r["settled_s"] for r in passed]) if passed else None,
        "max_tilt_deg": max(r["tilt_deg"] for r in rs),
    }


def conditions(row):
    return tuple(row[k] for k in ("seed", "stress", "flip", "kick_s", "nominal_dv_mm_s", "goal_mm"))


def paired(a, b):
    return {
        "gained": sum(y and not x for x, y in zip(a, b, strict=True)),
        "lost": sum(x and not y for x, y in zip(a, b, strict=True)),
    }


def summary(folder):
    archive = old_results()
    known = set()
    by_group = {}
    total = 0
    with (folder / "trials.jsonl").open(encoding="utf-8") as handle:
        for tag, c, mode in schedule(folder):
            r = json.loads(next(handle))
            if (
                r["set"],
                r["mode"],
                r["task"],
                r["seed"],
                r["stress"],
                r["flip"],
                r["masked"],
                r["passed"],
            ) != (tag, mode, "beam", c.seed, c.stress, c.flip, False, r["reason"] == "pass"):
                raise ValueError("Bad row or misaligned key")
            total += 1
            name = tag.removeprefix(KNOWN)
            outside = not 2.38 <= r["kick_s"] <= 2.86
            if name.startswith("shift") != outside or (
                name.endswith("edge") and (abs(r["goal_mm"]) < 94 or abs(r["nominal_dv_mm_s"]) < 449)
            ):
                raise ValueError("Wrong test condition")
            group = by_group.setdefault(tag, {k: [] for k in POLICIES})
            if tag.startswith(KNOWN):
                key = (c.seed, c.stress, c.flip)
                if key in known:
                    raise ValueError("Duplicate regression case")
                known.add(key)
                for old, row in archive[key].items():
                    group[old].append(row)
            group[mode].append(r)
        if handle.read().strip():
            raise ValueError("Unexpected trailing rows")
    if not load(folder / "plan.json")["smoke"] and known != archive.keys():
        raise ValueError("Incomplete regression")
    results = []
    for name, group in by_group.items():
        ref = group["adaptive"]
        item = {"set": name, "pairs": len(ref) // 2}
        if len(ref) % 2:
            raise ValueError("Unpaired trial")
        for a, b in zip(ref[::2], ref[1::2]):
            if (
                a["flip"]
                or not b["flip"]
                or conditions(a)
                != conditions({**b, "flip": False, "nominal_dv_mm_s": -b["nominal_dv_mm_s"]})
            ):
                raise ValueError("Twin mismatch")
        pairs = {}
        for mode, rs in group.items():
            if any(conditions(x) != conditions(y) for x, y in zip(ref, rs, strict=True)):
                raise ValueError("Conditions differ between controllers")
            pairs[mode], item[mode] = stats(rs)
        for other in ("braking", "guard"):
            item["vs_" + other] = paired(pairs[other], pairs["adaptive"])
        results.append(item)
    return {
        "plan_sha256": digest(folder / "plan.json"),
        "trials_sha256": digest(folder / "trials.jsonl"),
        "physical_runs": total,
        "regressions": len(known),
        "groups": results,
    }


def run(folder, n):
    final = folder / "trials.jsonl"
    if final.exists() or (folder / "summary.json").exists():
        raise FileExistsError("Use a new directory")
    tmp = folder / "trials.partial"
    jobs = list(schedule(folder))
    with tmp.open("w", encoding="utf-8", newline="\n") as handle, ProcessPoolExecutor(n) as pool:
        for i, row in enumerate(pool.map(score, jobs, chunksize=6), 1):
            handle.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
            if i % 1024 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)} {row['set']}", flush=True)
                handle.flush()
    tmp.replace(final)
    write_data(folder / "summary.json", summary(folder))


def verify(folder, n, full, sample):
    if summary(folder) != load(folder / "summary.json"):
        raise ValueError("Digest or aggregate mismatch")
    print("Verified pairing, regression coverage, trial alignment, summaries and digests.")
    if not full and not sample:
        return
    queue = []
    with (folder / "trials.jsonl").open() as stream:
        for job in schedule(folder):
            row = json.loads(next(stream))
            if full or (row["mode"] == "adaptive" and not row["passed"]) or row["seed"] % 113 == 0:
                queue.append((job, row))
    with ProcessPoolExecutor(n) as pool:
        for actual, (job, expected) in zip(
            pool.map(score, [x[0] for x in queue], chunksize=6), queue, strict=True
        ):
            if actual != expected:
                raise ValueError(f"Resimulation mismatch on {job}")
    print("Matched", len(queue), "independent reruns.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "run", "verify"))
    p.add_argument("--out", type=Path, default=TARGET)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--smoke", type=int, default=0)
    p.add_argument("--sample", action="store_true")
    p.add_argument("--all", action="store_true")
    a = p.parse_args()
    if not 0 <= a.smoke <= 512 or a.jobs < 1:
        p.error("Invalid sample or worker count")
    if a.action == "freeze":
        freeze(a.out, a.smoke)
    elif a.action == "run":
        run(a.out, a.jobs)
    else:
        verify(a.out, a.jobs, a.all, a.sample)


if __name__ == "__main__":
    main()
