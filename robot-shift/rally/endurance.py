"""Independently drawn long rallies. Every checkpoint comes from the same trajectory."""

import argparse
import json
import secrets
from concurrent.futures import ProcessPoolExecutor
from itertools import pairwise
from pathlib import Path
from statistics import median

from study import ROOT, interval, load, write_data

from .player import Player
from .run import simulate
from .scene import Case
from .spec import GOAL, TIMEOUT
from .study import TARGET as BASE
from .study import digest, scores, signature

TARGET = ROOT / "results/endurance"
MARKS = (8, 16, 24, 32, 48, 64)
N = 128
MODES = ("stress", "shift")


def files():
    extra = (
        "docs/endurance-plan.md",
        "rally/endurance.py",
        "results/rally/plan.json",
        "results/rally/summary.json",
    )
    return {**signature(), **{key: digest(ROOT / key) for key in extra}}


def freeze(folder, smoke=0):
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise ValueError("Use a new directory")
    if not 0 <= smoke < N:
        raise ValueError("Use 0 for a full draw or 1–127 for a smoke test")
    source = signature()
    if source != load(BASE / "plan.json")["sha256"]:
        raise ValueError("Base study source changed")
    sig = files()
    count = smoke or N
    seeds = secrets.SystemRandom().sample(range(2**47, 2**48), count * 2)
    plan = {
        "version": 1,
        "smoke": smoke,
        "sha256": sig,
        "sets": {mode: seeds[i * count : (i + 1) * count] for i, mode in enumerate(MODES)},
    }
    write_data(folder / "plan.json", plan)
    print("Frozen", len(seeds), "paired layouts")


def cases(folder):
    p = load(folder / "plan.json")
    if p["version"] != 1 or p["sha256"] != files():
        raise ValueError("Study files changed")
    seen = set()
    for mode in MODES:
        seeds = p["sets"][mode]
        if len(seeds) != (p["smoke"] or N):
            raise ValueError("Wrong layout count")
        for seed in seeds:
            if seed in seen or not 2**47 <= seed < 2**48:
                raise ValueError("Invalid seed")
            seen.add(seed)
            for flip in (False, True):
                yield Case(seed, mode, flip, MARKS[-1])


def play(case):
    events = []
    row = simulate(case, Player, log=events)
    hits = [e for e in events if e["kind"] == "hit"]
    if any(x["side"] == y["side"] for x, y in pairwise(hits)):
        raise ValueError("Same side consecutive hit")
    row["return_s"] = [e["time"] for e in hits[1:]]
    return row


def reached(row, n):
    limit = TIMEOUT + (n - GOAL) * 0.65
    return (
        row["reason"] != "solver" and row["completed"] >= n and row["return_s"][n - 1] <= limit + 1e-8
    )


def read(folder):
    with (folder / "trials.jsonl").open(encoding="utf-8") as handle:
        for c, line in zip(cases(folder), handle, strict=True):
            row = json.loads(line)
            if any(row[k] != v for k, v in vars(c).items()):
                raise ValueError("Case mismatch")
            times = row["return_s"]
            if (
                len(times) != row["completed"]
                or len(times) != max(0, row["returns"] - 1)
                or any(a >= b for a, b in pairwise(times))
                or (times and times[-1] > row["seconds"])
                or row["passed"] != reached(row, MARKS[-1])
                or row["passed"] != (row["reason"] == "pass")
            ):
                raise ValueError("Inconsistent event times or score")
            yield c, row


def describe(data):
    checkpoints = []
    for n in MARKS:
        ok = [reached(row, n) for row in data]
        both = sum(x and y for x, y in zip(ok[::2], ok[1::2], strict=True))
        paired = len(ok) // 2
        t = [row["return_s"][n - 1] for row, good in zip(data, ok) if good]
        checkpoints.append(
            {
                "goal": n,
                "pairs": paired,
                "both": both,
                "wilson95": interval(both, paired),
                "episodes": len(ok),
                "passed": sum(ok),
                "median_s": median(t) if t else None,
            }
        )
    return {"mode": data[0]["mode"], "full": scores(data), "checkpoints": checkpoints}


def summary(folder):
    rows = [row for _, row in read(folder)]
    return {
        "plan_sha256": digest(folder / "plan.json"),
        "trials_sha256": digest(folder / "trials.jsonl"),
        "total": len(rows),
        "groups": [describe([r for r in rows if r["mode"] == mode]) for mode in MODES],
    }


def run(folder, workers):
    final = folder / "trials.jsonl"
    if final.exists() or (folder / "summary.json").exists():
        raise FileExistsError("Use verify or draw a new plan")
    queue = list(cases(folder))
    tmp = folder / "trials.partial"
    with tmp.open("x", encoding="utf-8", newline="\n") as f, ProcessPoolExecutor(workers) as pool:
        for i, row in enumerate(pool.map(play, queue), 1):
            f.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
            if i % 16 == 0 or i == len(queue):
                f.flush()
                print(f"{i}/{len(queue)} {row['mode']}", flush=True)
    tmp.replace(final)
    write_data(folder / "summary.json", summary(folder))


def verify(folder, workers, all_rows):
    if summary(folder) != load(folder / "summary.json"):
        raise ValueError("Digest or summary mismatch")
    print("Verified sources, seeds, records, checkpoints, digests and totals.")
    if all_rows:
        checks = list(read(folder))
        with ProcessPoolExecutor(workers) as pool:
            for actual, (c, expected) in zip(
                pool.map(play, [c for c, _ in checks]), checks, strict=True
            ):
                if actual != expected:
                    raise ValueError(f"Rerun mismatch on {c}")
        print("Matched", len(checks), "new long rallies including every return time.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "run", "verify"))
    p.add_argument("--out", type=Path, default=TARGET)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--smoke", type=int, default=0)
    p.add_argument("--all", action="store_true")
    a = p.parse_args()
    if a.action == "freeze":
        freeze(a.out, a.smoke)
    elif a.action == "run":
        run(a.out, a.jobs)
    else:
        verify(a.out, a.jobs, a.all)


if __name__ == "__main__":
    main()
