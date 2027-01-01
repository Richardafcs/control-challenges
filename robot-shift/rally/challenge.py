"""Score a user controller on fresh, seed-reproducible pairs outside the studies."""

import argparse
import json
import random
import secrets
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .run import policy_class, simulate
from .scene import Case
from .study import scores


def draw_pairs(count, seed, mode, goal):
    if not 1 <= count <= 50000 or not 1 <= goal <= 64:
        raise ValueError("Use 1–50000 pairs, goal 1–64")
    chosen = random.Random(seed).sample(range(2**46, 2**47), count)
    return [Case(s, mode, flip, goal) for s in chosen for flip in (False, True)]


def evaluate(args):
    spec, case = args
    return simulate(case, policy_class(spec))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy", default="rally.player:Player")
    p.add_argument("--mode", choices=("standard", "stress", "shift"), default="stress")
    p.add_argument("--pairs", type=int, default=8)
    p.add_argument("--goal", type=int, default=8)
    p.add_argument("--seed", type=int, help="batch seed, printed for reruns")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--out", type=Path, help="optional JSON, must not already exist")
    a = p.parse_args()
    if a.out and a.out.exists():
        p.error("Choose a new report name")
    if a.jobs < 1:
        p.error("Use at least one worker")
    seed = secrets.randbits(48) if a.seed is None else a.seed
    cases = draw_pairs(a.pairs, seed, a.mode, a.goal)
    label = {"policy": a.policy, "mode": a.mode, "goal": a.goal, "batch_seed": seed}
    print(json.dumps(label, ensure_ascii=False), flush=True)
    with ProcessPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(evaluate, [(a.policy, c) for c in cases]))
    totals = scores(rows)
    report = {**label, "totals": totals, "trials": rows}
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with a.out.open("x", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")
    print(json.dumps(totals, indent=2))
    first = next((r for r in rows if not r["passed"]), rows[0])
    print("Example trial", first["seed"], "B" if first["flip"] else "A", first["reason"])


if __name__ == "__main__":
    main()
