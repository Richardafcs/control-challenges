"""Try a controller on paired layouts, with optional observation order checks."""

import argparse
import json
import random
import secrets
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path

from run import simulate
from scenes import TASKS, Test
from study import interval


def load_policy(spec):
    module, separator, entry = spec.partition(":")
    if not module or not separator or not entry:
        raise ValueError("Specify a local controller as module:Class")
    return getattr(import_module(module), entry)


def evaluate(args):
    spec, case, check = args
    controller = load_policy(spec)
    r = simulate(case, controller=controller)
    if check:
        other = simulate(case, controller=controller, permuted=True)
        r["permuted_matches"] = r == other
    return r


def draw(seed, tasks, size):
    rng = random.Random(seed)
    chosen = rng.sample(range(2**32, 2**48), len(tasks) * size)
    return [(t, s) for i, t in enumerate(tasks) for s in chosen[i * size : (i + 1) * size]]


def aggregate(rows):
    a, b = rows[::2], rows[1::2]
    pairs = len(a)
    if len(a) != len(b) or not pairs:
        raise ValueError("Incomplete twin group")
    if any(x["seed"] != y["seed"] or x["flip"] or not y["flip"] for x, y in zip(a, b)):
        raise ValueError("Twin mismatch")
    good = sum(x["passed"] and y["passed"] for x, y in zip(a, b))
    mismatched = sum(not x.get("permuted_matches", True) for x in rows)
    return {
        "pairs": pairs,
        "both": good,
        "both_wilson95": interval(good, pairs),
        "trials": len(rows),
        "passed": sum(r["passed"] for r in rows),
        "failures": dict(Counter(r["reason"] for r in rows if not r["passed"])),
        "order_differences": mismatched if "permuted_matches" in rows[0] else None,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task", choices=(*TASKS, "all"), default="all")
    ap.add_argument("--level", choices=("standard", "stress", "both"), default="both")
    ap.add_argument("--policy", default="starter:Entry", help="Python module:Class from this project")
    ap.add_argument("--pairs", type=int, default=4, help="layouts per task")
    ap.add_argument("--seed", type=int, help="repeat this batch with the same settings")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--check-order", action="store_true")
    ap.add_argument("--save", type=Path, help="new JSON file, no overwrite")
    args = ap.parse_args()
    if not 1 <= args.pairs <= 50000 or args.jobs < 1:
        ap.error("Choose 1..50000 layouts and a positive worker count")
    if args.save and args.save.exists():
        ap.error("Output already exists. Choose a fresh path.")
    load_policy(args.policy)
    seed = args.seed if args.seed is not None else secrets.randbits(48)
    tasks = TASKS if args.task == "all" else (args.task,)
    levels = ("standard", "stress") if args.level == "both" else (args.level,)
    layouts = draw(seed, tasks, args.pairs)
    print(f"Batch {seed}    Policy {args.policy}    Layouts per task {args.pairs}")
    queue = [
        (args.policy, Test(t, s, flip, lv == "stress"), args.check_order)
        for t, s in layouts
        for lv in levels
        for flip in (False, True)
    ]
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(evaluate, queue, chunksize=2))
    summary = []
    for task in tasks:
        for lv in levels:
            group = [r for r in rows if r["task"] == task and r["stress"] == (lv == "stress")]
            stats = aggregate(group)
            summary.append({"task": task, "level": lv, **stats})
            print(
                f"{task:<6}  {lv:<8}   pairs {stats['both']}/{stats['pairs']}    "
                f"trials {stats['passed']}/{stats['trials']}    faults {stats['failures']}"
            )
            if args.check_order:
                print(f"  Order changes in {stats['order_differences']} records")
            first = next((r for r in group if not r["passed"]), None)
            if first:
                print("  First miss", first["seed"], "B" if first["flip"] else "A", first["reason"])
    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        with args.save.open("x", encoding="utf-8") as handle:
            json.dump(
                {"seed": seed, "policy": args.policy, "summary": summary, "rows": rows},
                handle,
                ensure_ascii=False,
                allow_nan=False,
                indent=2,
            )
            handle.write("\n")
        print("Saved", args.save)


if __name__ == "__main__":
    main()
