"""A separate, paired camera cutoff study for the film's first return.

The experimental clock knows when the gust started. The policy receives no
such information. It simply stops updating its plan after a specified number
of post-onset samples, while the same servo and physics continue running.
"""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import chain
import json
from pathlib import Path
import secrets

import numpy as np

from .player import Player
from .run import simulate
from .scene import Case, draw
from .spec import CONTROL_HZ
from .study import Playback, Recorded, signature, digest

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "look"
EXAMPLE = 8300406382957
N = 256
LEVELS = tuple(map(str, range(9)))
CONDITIONS = ("full", "tape", *LEVELS)


def require(test, issue):
    if not test:
        raise ValueError(issue)


def prior():
    excluded = set()
    for name in (
        "",
        "confirmation",
        "guard",
        "adaptive",
        "reserve",
        "rally",
        "endurance",
        "follow",
        "holdout",
    ):
        plan = json.loads((ROOT / "results" / name / "plan.json").read_bytes())
        if "seeds" in plan:
            raw = plan["seeds"]
        else:
            raw = plan["sets"]
        excluded.update(raw if isinstance(raw, list) else chain.from_iterable(raw.values()))
    require(len(excluded) == 15360 and EXAMPLE in excluded, "Unexpected earlier study population")
    return excluded


def sources():
    files = ("rally/look.py", "docs/look-plan.md")
    return {**signature(), **{n: digest(ROOT / n) for n in files}}


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def design(folder):
    plan = json.loads((folder / "plan.json").read_bytes())
    require(plan["sha256"] == sources(), "Source or plan has changed")
    ids = plan["seeds"]
    require(len(ids) == len(set(ids)) == N and not prior().intersection(ids), "Non-independent seeds")
    require(all(2**39 <= k < 2**46 for k in ids), "Bad seed")
    return ids


def freeze(folder):
    excluded = prior()
    generator = secrets.SystemRandom()
    ids = []
    while len(ids) < N:
        seed = generator.randrange(2**39, 2**46)
        if seed not in excluded and seed not in ids:
            ids.append(seed)
    folder.mkdir(exist_ok=True, parents=True)
    if any(folder.iterdir()):
        raise FileExistsError("Specify a new, empty directory")
    with (folder / "plan.json").open("x", encoding="utf8") as f:
        f.write(dump({"sha256": sources(), "seeds": ids}))
    design(folder)
    print("Frozen", N, "fresh stress layouts, no overlap with previous nine plans.")


class Cutoff(Player):
    def __init__(self, onset_ms, count):
        super().__init__()
        self.onset_ms = onset_ms
        self.limit = count
        self.seen = 0
        self.used = 0
        self.record = []

    def step(self, view):
        fresh = self.onset_ms is not None and round(1000 * view.stamp) > self.onset_ms
        self.seen += int(fresh)
        if self.seen <= self.limit:
            self.used += 1
            action = super().step(view)
        else:
            action = self.action(view)
        self.record.append(np.array(action, copy=True))
        return action


def play(case, agent):
    log = []
    score = simulate(case, lambda: agent, log=log)
    require(score["reason"] not in ("solver", "timeout"), score)
    wind = next((round(1000 * e["time"]) for e in log if e["kind"] == "wind"), None)
    hit = next((e for e in log if e["kind"] == "hit" and e["index"] == 2), None)
    clear = next((e for e in log if e["kind"] == "clear" and e["index"] == 2), None)
    require(bool(hit) == (score["completed"] >= 1), score)
    require(bool(clear) == (score["cleared"] >= 2), score)
    if clear:
        require(hit and clear["margin"] > 0 and clear["time"] > hit["time"], "Crossing order")
    row = {
        "seed": case.seed,
        "flip": case.flip,
        "wind_ms": wind,
        "hit_ms": None if not hit else round(1000 * hit["time"]),
        "clear_ms": None if not clear else round(1000 * clear["time"]),
        "gap_mm": None if not clear else float(clear["margin"] * 1000),
        "stop": None if clear else score["reason"],
    }
    return row


def check_prefix(agent, source, lag):
    used = agent.used
    if agent.onset_ms is not None:
        last = agent.onset_ms * CONTROL_HZ // 1000 + lag + agent.limit
        expected = min(len(agent.record), last + 1)
        require(used == expected, "Cutoff clock drift")
    require(used <= len(source.tape), "Reference ended inside shared steps")
    require(np.array_equal(agent.record[:used], source.tape[:used]), "Changed commands before cutoff")


def layout(seed):
    cases = [Case(seed, "stress", flip, 2) for flip in (False, True)]
    require(
        all(draw(c) == draw(Case(seed, "stress", c.flip, 8)) for c in cases), "Goal altered the scene"
    )
    refs = (Recorded(), Recorded())
    full = [play(c, a) for c, a in zip(cases, refs)]
    onset = full[0]["wind_ms"]
    require(onset == full[1]["wind_ms"], "Wind starts at different times")
    lag = draw(cases[0]).lag
    require(lag == 2, "Wrong delay")
    if onset is not None:
        length = onset * CONTROL_HZ // 1000 + lag + 1
        require(np.array_equal(refs[0].tape[:length], refs[1].tape[:length]), "Wind leaked early")
    out = []
    for side, case in enumerate(cases):
        out.append(dict(condition="full", **full[side]))
        out.append(dict(condition="tape", **play(case, Playback(refs[1 - side].tape))))
        for label in LEVELS:
            agent = Cutoff(onset, int(label))
            row = play(case, agent)
            check_prefix(agent, refs[side], lag)
            out.append(dict(condition=label, **row))
    require(all(row["wind_ms"] == onset for row in out), "Different wind time")
    return out


def lines(rows):
    return "".join(json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n" for r in rows)


def analyze(rows, seeds):
    require(len(rows) == len(seeds) * len(CONDITIONS) * 2, "Wrong number of trials")
    hits, passed, safe = {}, {}, {}
    stops = Counter()
    for i, seed in enumerate(seeds):
        block = rows[i * len(CONDITIONS) * 2 : (i + 1) * len(CONDITIONS) * 2]
        require(len({r["wind_ms"] for r in block}) == 1, "Different onsets")
        for k, label in enumerate(CONDITIONS):
            for flip in (False, True):
                r = block[k + int(flip) * len(CONDITIONS)]
                key = (seed, label, flip)
                require((r["seed"], r["condition"], r["flip"]) == key and key not in passed, key)
                a, b, c = r["wind_ms"], r["hit_ms"], r["clear_ms"]
                passed[key] = c is not None
                hits[key] = b is not None
                require((c is not None) == (r["stop"] is None) == (r["gap_mm"] is not None), key)
                if b is not None:
                    require(a is not None and b > a, key)
                if c is not None:
                    require(b is not None and c > b and r["gap_mm"] > 0, key)
                else:
                    stops[r["stop"]] += 1
                safe[key] = c is not None and r["gap_mm"] >= 5.0

    def groups(status, label):
        return {seed for seed in seeds if status[seed, label, False] and status[seed, label, True]}

    def contrast(label):
        before = groups(passed, "0")
        after = groups(passed, label)
        counts = [
            len(before & after),
            len(after - before),
            len(before - after),
            len(seeds) - len(before | after),
        ]
        return dict(
            zip(("both", "new_only", "zero_only", "neither"), counts),
            difference=(len(after) - len(before)) / len(seeds),
        )

    metrics = {}
    for label in CONDITIONS:
        metrics[label] = {
            "paired_hit": len(groups(hits, label)),
            "paired_clear": len(groups(passed, label)),
            "paired_clear_5mm": len(groups(safe, label)),
            "cleared_episodes": sum(v for (s, k, f), v in passed.items() if k == label),
        }
    reversed_cases = [
        [s, f] for s in seeds for f in (False, True) if passed[s, "0", f] and not passed[s, "1", f]
    ]
    return {
        "layouts": len(seeds),
        "episodes": len(rows),
        "five_vs_zero": contrast("5"),
        "one_vs_zero": contrast("1"),
        "metrics": metrics,
        "single_episodes_zero_not_one": reversed_cases,
        "stop_counts_before_clear": dict(stops),
    }


def execute(folder, write, repeat, jobs):
    seeds = design(folder)
    path = folder / "trials.jsonl"
    meta = folder / "summary.json"
    if write or repeat:
        if write and (path.exists() or meta.exists()):
            raise FileExistsError("Results already present")
        rows = []
        with ProcessPoolExecutor(jobs) as pool:
            for i, block in enumerate(pool.map(layout, seeds), 1):
                rows.extend(block)
                if i % 32 == 0:
                    print(i, "paired layouts", flush=True)
        if write:
            with path.open("x", encoding="utf8") as f:
                f.write(lines(rows))
        else:
            require(path.read_bytes() == lines(rows).encode(), "Rerun differs from the archive")
    else:
        rows = list(map(json.loads, path.read_bytes().splitlines()))
    summary = analyze(rows, seeds)
    result = {**summary, "sha256": {"plan": digest(folder / "plan.json"), "trials": digest(path)}}
    if write:
        with meta.open("x", encoding="utf8") as f:
            f.write(dump(result))
    else:
        require(meta.read_bytes() == dump(result).encode(), "Summary or file hashes disagree")
    print(dump(summary["five_vs_zero"]), "Verified", len(rows), "first-return records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "run", "verify", "pilot"])
    parser.add_argument("--folder", type=Path, default=RESULTS)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--repeat", action="store_true", help="Rerun every trial with verify")
    args = parser.parse_args()
    if args.jobs < 1 or (args.repeat and args.action != "verify"):
        parser.error("Expected positive worker count. --repeat belongs to verify.")
    if args.action == "pilot":
        pilot = layout(EXAMPLE)
        print(dump(analyze(pilot, [EXAMPLE])))
    elif args.action == "freeze":
        freeze(args.folder)
    else:
        execute(args.folder, args.action == "run", args.repeat, args.jobs)
