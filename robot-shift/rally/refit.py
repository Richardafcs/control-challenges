"""Post hoc diagnostic of the jump seen between four and five new camera samples.

Only the existing Player.segment_flight option changes, as in UniformFlight.
Do not alter Player or use these trials as a new sample of layouts.
"""

import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .look import RESULTS, Cutoff, design, dump, execute, play, require
from .scene import Case
from .study import digest

RECORD = RESULTS / "refit.json"
LEVELS = ("4", "5")


def compare(row):
    """Replay the original fully, then repeat without fitting a change of slope."""
    case = Case(row["seed"], "stress", row["flip"], 2)
    n, onset = int(row["condition"]), row["wind_ms"]
    a, b = Cutoff(onset, n), Cutoff(onset, n)
    b.segment_flight = False
    reference = play(case, a)
    require({"condition": str(n), **reference} == row, "Archived cutoff did not reproduce")
    other = play(case, b)
    require(other["wind_ms"] == onset and a.used == b.used, "Initial condition or cutoff changed")
    prefix = onset // 10 + 3
    require(a.used == prefix + n, "Not enough new images")
    joint = min(len(a.record), len(b.record))
    actions = np.array(a.record[:joint])
    alt = np.array(b.record[:joint])
    first = np.flatnonzero(np.any(actions != alt, axis=(1, 2)))
    change_at = None if len(first) == 0 else int(first[0] + 1 - prefix)
    if change_at is None:
        require(other == reference, "A changed return needs a change in the action")
    else:
        require(1 <= change_at <= n, "Commands differ outside the intervention")
    return {
        "seed": case.seed,
        "flip": case.flip,
        "frames": n,
        "different_at": change_at,
        "segmented_clear": row["clear_ms"] is not None,
        "one_slope_clear": other["clear_ms"] is not None,
        "one_slope_hit_ms": other["hit_ms"],
        "one_slope_gap_mm": other["gap_mm"],
        "one_slope_stop": other["stop"],
    }


def report(seeds, rows):
    table = {(r["seed"], r["frames"], r["flip"]): r for r in rows}
    require(len(table) == len(rows) == 4 * len(seeds), "Incomplete refit data")
    result = {}
    for n in (4, 5):
        group = [r for r in rows if r["frames"] == n]
        both, only_split, only_one, neither = [], [], [], []
        for s in seeds:
            pair = [table[s, n, f] for f in (False, True)]
            a = all(r["segmented_clear"] for r in pair)
            b = all(r["one_slope_clear"] for r in pair)
            (both if a and b else only_split if a else only_one if b else neither).append(s)
        first = Counter(str(r["different_at"] or "unchanged") for r in group)
        result[n] = {
            "both": len(both),
            "split_only": len(only_split),
            "one_slope_only": len(only_one),
            "neither": len(neither),
            "episodes_by_first_changed_command": dict(sorted(first.items())),
            "one_slope_hits": sum(r["one_slope_hit_ms"] is not None for r in group),
            "one_slope_passes": sum(r["one_slope_clear"] for r in group),
        }
    for s in seeds:
        for flip in (False, True):
            a, b = (table[s, i, flip]["different_at"] for i in (4, 5))
            require(a == (b if b != 5 else None), "Cutoff changed an earlier command")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="create the post hoc diagnostic file once"
    )
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("Expect a positive number of workers")
    if args.write and RECORD.exists():
        raise FileExistsError(RECORD)
    execute(RESULTS, False, False, 1)
    seeds = design(RESULTS)
    original = RESULTS / "trials.jsonl"
    jobs = [
        r for r in map(json.loads, original.read_bytes().splitlines()) if r["condition"] in LEVELS
    ]
    rows = []
    with ProcessPoolExecutor(args.jobs) as pool:
        for i, r in enumerate(pool.map(compare, jobs), 1):
            rows.append(r)
            if i % 128 == 0:
                print(i, "comparisons on the same layouts", flush=True)
    metrics = report(seeds, rows)
    data = {
        "post_hoc": True,
        "source": digest(Path(__file__)),
        "archive": digest(original),
        "totals": metrics,
        "comparisons": rows,
    }
    if args.write:
        with RECORD.open("x", encoding="utf8") as f:
            f.write(dump(data))
    else:
        require(RECORD.read_bytes() == dump(data).encode(), "Changed refit diagnostic")
    print(dump(metrics))


if __name__ == "__main__":
    main()
