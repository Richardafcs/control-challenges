"""Post hoc: is a longer lateral history needed for the five-look contrast?

In the original Player, line() uses at most 14 recent detections. Once its
change-of-velocity fit is eligible, predict() uses up to 28 lateral points.
Limit both estimators to the same 14 points and replay the five-look setting.
No other policy, solver, or score change is made. Use the same layouts.
"""

import argparse
import json
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .look import RESULTS, Cutoff, design, dump, execute, play, require
from .refit import RECORD
from .scene import Case
from .study import digest

OUT = RESULTS / "short_memory.json"


def compare(job):
    original, prior = job
    seed, flip, onset = original["seed"], original["flip"], original["wind_ms"]
    case = Case(seed, "stress", flip, 2)
    require(original["condition"] == "5", "Wrong condition")
    a, b = Cutoff(onset, 5), Cutoff(onset, 5)
    a.flight, b.flight = deque(maxlen=14), deque(maxlen=14)
    b.segment_flight = False
    split, linear = play(case, a), play(case, b)
    require(split["wind_ms"] == linear["wind_ms"] == onset, "Initial wind changed")
    for key in ("hit_ms", "gap_mm", "stop"):
        require(linear[key] == prior[f"one_slope_{key}"], "Shortening history changed the baseline")
    prefix = onset // 10 + 3
    require(a.used == b.used == prefix + 5, "Cutoff")
    require(np.array_equal(a.record[:prefix], b.record[:prefix]), "Premature change")
    return {
        "seed": seed,
        "flip": flip,
        "short_split_hit_ms": split["hit_ms"],
        "short_split_gap_mm": split["gap_mm"],
        "short_split_stop": split["stop"],
        "split28": original["clear_ms"] is not None,
        "split14": split["clear_ms"] is not None,
        "line14": linear["clear_ms"] is not None,
    }


def totals(rows, seeds):
    idx = {(r["seed"], r["flip"]): r for r in rows}
    require(len(idx) == len(rows) == 2 * len(seeds), "Unmatched layouts")

    def paired(k):
        return {s for s in seeds if idx[s, False][k] and idx[s, True][k]}

    x, y, z = map(paired, ("split28", "split14", "line14"))
    return {
        "line14": len(z),
        "split14": len(y),
        "split28": len(x),
        "gain_split14_vs_line14": len(y - z),
        "loss_split14_vs_line14": len(z - y),
        "gain_split28_vs_split14": len(x - y),
        "loss_split28_vs_split14": len(y - x),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true", help="create the diagnostic file once")
    p.add_argument("--jobs", type=int, default=2)
    args = p.parse_args()
    if args.jobs < 1:
        p.error("Expect a positive number of workers")
    if args.write and OUT.exists():
        raise FileExistsError(OUT)
    execute(RESULTS, False, False, 1)
    seeds = design(RESULTS)
    controls = {
        (r["seed"], r["flip"]): r
        for r in json.loads(RECORD.read_bytes())["comparisons"]
        if r["frames"] == 5
    }
    inputs = [
        (r, controls[r["seed"], r["flip"]])
        for r in map(json.loads, (RESULTS / "trials.jsonl").read_bytes().splitlines())
        if r["condition"] == "5"
    ]
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(compare, inputs))
    metrics = totals(rows, seeds)
    result = {
        "post_hoc": True,
        "source": digest(Path(__file__)),
        "refit": digest(RECORD),
        "totals": metrics,
        "comparisons": rows,
    }
    if args.write:
        with OUT.open("x", encoding="utf8") as f:
            f.write(dump(result))
    else:
        require(OUT.read_bytes() == dump(result).encode(), "Short history diagnostic changed")
    print(dump(metrics))


if __name__ == "__main__":
    main()
