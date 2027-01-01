"""Frozen follow-up on two changes to the Window Rally player, with both ablations."""

import argparse
import json
import secrets
from concurrent.futures import ProcessPoolExecutor
from itertools import pairwise
from math import comb
from pathlib import Path
from statistics import median

from study import ROOT, load, write_data

from .endurance import MODES, describe, files, reached
from .follow import Follow, RollOnly, ServeOnly
from .player import Player
from .run import simulate
from .scene import Case
from .study import digest

OUT = ROOT / "results/follow"
POLICIES = {"player": Player, "serve": ServeOnly, "roll": RollOnly, "follow": Follow}
N = 128
GOAL = 64
LIMITS = (0, 5, 10)


def signature():
    extra = (
        "rally/follow.py",
        "rally/follow_study.py",
        "docs/follow-plan.md",
        "results/endurance/plan.json",
        "results/endurance/summary.json",
        "results/endurance/trials.jsonl",
    )
    return {**files(), **{name: digest(ROOT / name) for name in extra}}


def freeze(folder, smoke):
    if not 0 <= smoke < N:
        raise ValueError("For a partial study use 1 to 127 pairs per group")
    folder.mkdir(exist_ok=True, parents=True)
    if any(folder.iterdir()):
        raise ValueError("Choose an unused folder")
    if files() != load(ROOT / "results/endurance/plan.json")["sha256"]:
        raise ValueError("The original long-rally study has changed")
    n = smoke or N
    seeds = secrets.SystemRandom().sample(range(2**52, 2**53), n * len(MODES))
    plan = {
        "version": 1,
        "smoke": smoke,
        "goal": GOAL,
        "policies": list(POLICIES),
        "sha256": signature(),
        "sets": {m: seeds[j * n : (j + 1) * n] for j, m in enumerate(MODES)},
    }
    write_data(folder / "plan.json", plan)
    print("Frozen", len(seeds), "new layouts. Plan SHA-256", digest(folder / "plan.json"))


def jobs(folder):
    plan = load(folder / "plan.json")
    if plan["version"] != 1 or plan["sha256"] != signature() or plan["goal"] != GOAL:
        raise ValueError("A locked study input changed")
    if plan["policies"] != list(POLICIES) or set(plan["sets"]) != set(MODES):
        raise ValueError("Different controls or test groups")
    seen = set()
    for mode in MODES:
        ids = plan["sets"][mode]
        if len(ids) != (plan["smoke"] or N):
            raise ValueError("Wrong group size")
        for seed in ids:
            if seed in seen or not 2**52 <= seed < 2**53:
                raise ValueError("Expected unique seeds in the reserved range")
            seen.add(seed)
            for key in POLICIES:
                for flip in (False, True):
                    yield (mode, seed, key, flip)


def play(job):
    mode, seed, key, flip = job
    ev = []
    score = simulate(Case(seed, mode, flip, GOAL), POLICIES[key], log=ev)
    hits = [e for e in ev if e["kind"] == "hit"]
    if any(a["side"] == b["side"] for a, b in pairwise(hits)):
        raise ValueError("Non-alternating touches")
    windows = [round(1000 * e["margin"], 3) for e in ev if e["kind"] == "clear"]
    if score["reason"] == "window":
        windows.append(score["gate_mm"])
    return {"control": key, **score, "return_s": [e["time"] for e in hits[1:]], "window_mm": windows}


def check(row, job):
    mode, seed, key, flip = job
    if (row["mode"], row["seed"], row["control"], row["flip"]) != (mode, seed, key, flip):
        raise ValueError("Mismatched row or trial order")
    n, times, gaps = row["completed"], row["return_s"], row["window_mm"]
    if (
        row["goal"] != GOAL
        or not 0 <= n <= row["cleared"] <= row["returns"] <= GOAL + 1
        or n != max(0, row["returns"] - 1)
        or row["passed"] != (row["reason"] == "pass")
        or row["passed"] != (n == GOAL)
        or row["passed"] != reached(row, GOAL)
        or row["max_gap_mm"] > 6
        or row["radial_mm"] > 52
    ):
        raise ValueError("Inconsistent score")
    if (
        len(times) != n
        or any(a >= b for a, b in pairwise(times))
        or (times and times[-1] > row["seconds"])
    ):
        raise ValueError("Return timestamps changed")
    if (
        len(gaps) != row["cleared"] + (row["reason"] == "window")
        or (gaps and min(gaps) != row["gate_mm"])
        or any(g < 0 for g in gaps[: row["cleared"]])
        or (row["reason"] == "window" and gaps[-1] > 0)
    ):
        raise ValueError("Gate margins changed")


def records(folder):
    first = {}
    with (folder / "trials.jsonl").open(encoding="utf-8") as stream:
        for job, line in zip(jobs(folder), stream, strict=True):
            row = json.loads(line)
            check(row, job)
            # Before the first gust, signs cannot affect any observation.
            # Roll refinement also cannot yet have activated.
            mode, seed, key, _ = job
            group = (mode, seed, key in ("serve", "follow"))
            initial = row["window_mm"][:1]
            if first.setdefault(group, initial) != initial:
                raise ValueError("Unexpected change before the first gust")
            yield job, row


def paired(rows):
    return [
        min(a["gate_mm"], b["gate_mm"]) if a["passed"] and b["passed"] else None
        for a, b in zip(rows[::2], rows[1::2], strict=True)
    ]


def contrast(a, b, threshold):
    flags = [
        (x is not None and x >= threshold, y is not None and y >= threshold)
        for x, y in zip(a, b, strict=True)
    ]
    counts = [
        sum((left, right) == code for left, right in flags)
        for code in ((True, True), (False, True), (True, False), (False, False))
    ]
    same, gain, loss, neither = counts
    n = gain + loss
    tail = sum(comb(n, k) for k in range(min(gain, loss) + 1))
    return {
        "min_mm": threshold,
        "both_pass": same,
        "gained": gain,
        "lost": loss,
        "neither": neither,
        "difference_pp": round(100 * (gain - loss) / len(flags), 4),
        "exact_two_sided": min(1, 2 * tail / (2**n)),
    }


def summary(folder):
    rows = [row for _, row in records(folder)]
    groups = {}
    for mode in MODES:
        controls = {}
        clear = {}
        for key in POLICIES:
            part = [r for r in rows if r["mode"] == mode and r["control"] == key]
            clear[key] = paired(part)
            wins = [m for m in clear[key] if m is not None]
            controls[key] = {
                **describe(part),
                "median_paired_mm": round(median(wins), 4) if wins else None,
                "both_at_least_mm": {str(v): sum(m >= v for m in wins) for v in LIMITS},
                "failed_before_wind": sum(r["cleared"] == 0 for r in part),
            }
        diffs = {
            key: [contrast(clear["player"], clear[key], v) for v in LIMITS]
            for key in ("serve", "roll", "follow")
        }
        groups[mode] = {"controls": controls, "versus_player": diffs}
    return {
        "plan_sha256": digest(folder / "plan.json"),
        "trials_sha256": digest(folder / "trials.jsonl"),
        "total": len(rows),
        "groups": groups,
    }


def run(folder, n):
    target = folder / "trials.jsonl"
    if target.exists() or (folder / "summary.json").exists():
        raise FileExistsError("Existing study. Use verify or choose a new folder")
    temp = folder / "trials.partial"
    queue = list(jobs(folder))
    with temp.open("x", encoding="utf-8", newline="\n") as stream, ProcessPoolExecutor(n) as pool:
        for i, row in enumerate(pool.map(play, queue), 1):
            check(row, queue[i - 1])
            stream.write(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n")
            if i % 64 == 0 or i == len(queue):
                stream.flush()
                print(i, "/", len(queue), row["mode"], flush=True)
    temp.replace(target)
    write_data(folder / "summary.json", summary(folder))


def verify(folder, n, full):
    result = summary(folder)
    if result != load(folder / "summary.json"):
        raise ValueError("Archive differs from the paired report")
    print("Verified pairing, outcomes, crossings, times and source digests.")
    if full:
        rows = list(records(folder))
        with ProcessPoolExecutor(n) as pool:
            replay = pool.map(play, [job for job, _ in rows])
            for i, (actual, (job, expected)) in enumerate(zip(replay, rows, strict=True), 1):
                if actual != expected:
                    raise ValueError(f"Different outcome at {job}")
                if i % 128 == 0:
                    print(i, "/", len(rows), flush=True)
        print("Matched", len(rows), "reruns including every margin and return time.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "run", "verify"))
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--smoke", type=int, default=0)
    p.add_argument("--all", action="store_true")
    a = p.parse_args()
    if a.jobs < 1:
        p.error("Expected positive worker count")
    if a.action == "freeze":
        freeze(a.out, a.smoke)
    elif a.action == "run":
        run(a.out, a.jobs)
    else:
        verify(a.out, a.jobs, a.all)


if __name__ == "__main__":
    main()
