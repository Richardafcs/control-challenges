"""Repeat the historical paired audit and the first two interventions."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bench import Copula, Policy, PUSH, run
from history.sweep import Policy as Sweep
from history.waypoint import Policy as Waypoint

POLICIES = {'original': Copula, 'sweep': Sweep, 'waypoint': Waypoint, 'release': Policy}


def trial(job):
    name, reverse, seed = job
    r = run(PUSH, seed, POLICIES[name], force=2, reverse=reverse)
    return dict(policy=name, reverse=reverse, **r)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    with args.out.open('x') as f, ProcessPoolExecutor(args.jobs) as pool:
        for name in POLICIES:
            for rev in ([False, True] if name in ('original', 'release') else [False]):
                results = list(pool.map(trial, [(name, rev, i) for i in range(20000, 20100)]))
                for r in results:
                    print(json.dumps(r, separators=(',', ':')), file=f)
                print(name, 'reverse' if rev else 'default', sum(r['passed'] for r in results), '/', len(results), flush=True)


if __name__ == '__main__':
    main()
