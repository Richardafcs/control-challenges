"""An independent 1,024-layout confirmation for the unchanged Follow controller."""

import argparse
import json
import secrets
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from study import ROOT, load, write_data

from .endurance import describe
from .follow_study import GOAL, LIMITS, check, paired, play, signature
from .study import digest

OUT = ROOT / "results/holdout"
N = 1024
SPAN = range(2**38, 2**39)
SETTINGS = {"version": 1, "mode": "shift", "control": "follow", "goal": GOAL, "pairs": N}


def inputs():
    extra = (
        "docs/holdout-plan.md",
        "rally/holdout.py",
        "results/follow/plan.json",
        "results/follow/summary.json",
        "results/follow/trials.jsonl",
    )
    previous = load(ROOT / "results/follow/plan.json")
    if signature() != previous["sha256"] or previous["smoke"]:
        raise ValueError("The paired-study inputs changed")
    return {**previous["sha256"], **{name: digest(ROOT / name) for name in extra}}


def freeze(folder):
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise FileExistsError("Choose a new directory for another draw")
    before = inputs()
    seeds = secrets.SystemRandom().sample(SPAN, N)
    plan = {**SETTINGS, "sha256": before, "seeds": seeds}
    write_data(folder / "plan.json", plan)
    print("Frozen", N, "layouts, SHA-256", digest(folder / "plan.json"))


def jobs(folder):
    plan = load(folder / "plan.json")
    if plan != {**SETTINGS, "seeds": plan["seeds"], "sha256": inputs()}:
        raise ValueError("The confirmation settings or source files changed")
    seeds = plan["seeds"]
    if (
        len(seeds) != N
        or len(set(seeds)) != N
        or any(type(s) is not int or s not in SPAN for s in seeds)
    ):
        raise ValueError("Invalid or repeated holdout layout")
    for seed in seeds:
        for flip in (False, True):
            yield ("shift", seed, "follow", flip)


def records(folder):
    first = None
    with (folder / "trials.jsonl").open(encoding="utf8") as stream:
        for job, row in zip(jobs(folder), map(json.loads, stream), strict=True):
            check(row, job)
            if not job[-1]:
                first = row["window_mm"][:1]
            elif first != row["window_mm"][:1]:
                raise ValueError("Wind affected the opening window")
            yield job, row


def identify(i, row):
    return {
        "number": i // 2 + 1,
        "seed": row["seed"],
        "wind": "AB"[row["flip"]],
        "completed": row["completed"],
        "reason": row["reason"],
        "seconds": row["seconds"],
        "gate_mm": row["gate_mm"],
    }


def summary(folder):
    rows = [r for _, r in records(folder)]
    margins = paired(rows)
    failures = [identify(i, r) for i, r in enumerate(rows) if not r["passed"]]
    closest = min(
        ((i, r) for i, r in enumerate(rows) if r["passed"]), key=lambda x: x[1]["gate_mm"], default=None
    )
    return {
        "plan_sha256": digest(folder / "plan.json"),
        "trials_sha256": digest(folder / "trials.jsonl"),
        "total": len(rows),
        **describe(rows),
        "both_at_least_mm": {str(x): sum(m is not None and m >= x for m in margins) for x in LIMITS},
        "failed_before_wind": sum(r["cleared"] == 0 for r in rows),
        "failed_episodes": failures,
        "closest_success": None if closest is None else identify(*closest),
    }


def execute(folder, workers, verify=False):
    target = folder / "trials.jsonl"
    report = folder / "summary.json"
    if not verify:
        if target.exists() or report.exists():
            raise FileExistsError("Results exist. Use verify instead of run.")
        queue = list(jobs(folder))
        prior = None
    else:
        archived = list(records(folder))
        queue = [job for job, _ in archived]
        prior = [r for _, r in archived]
    temp = folder / "trials.partial"
    stream = None if verify else temp.open("x", encoding="utf-8", newline="\n")
    try:
        with ProcessPoolExecutor(workers) as pool:
            for i, (job, row) in enumerate(zip(queue, pool.map(play, queue), strict=True)):
                check(row, job)
                if stream is not None:
                    stream.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
                elif row != prior[i]:
                    raise ValueError(f"Rerun differs at {job}")
                if (i + 1) % 128 == 0:
                    if stream is not None:
                        stream.flush()
                    print(i + 1, "/", len(queue), flush=True)
    finally:
        if stream is not None:
            stream.close()
    if not verify:
        temp.replace(target)
        write_data(report, summary(folder))
    else:
        print("Matched", len(queue), "fresh reruns including every return time and clearance.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "run", "verify"))
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--all", action="store_true")
    a = p.parse_args()
    if a.jobs < 1:
        p.error("Choose a positive number of workers")
    if a.action == "freeze":
        freeze(a.out)
    elif a.action == "run":
        execute(a.out, a.jobs)
    else:
        if summary(a.out) != load(a.out / "summary.json"):
            raise ValueError("Archive and confirmation report disagree")
        print("Verified holdout, paired controls, outcomes and source digests.")
        if a.all:
            execute(a.out, a.jobs, verify=True)


if __name__ == "__main__":
    main()
