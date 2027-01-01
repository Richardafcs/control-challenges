"""Paired, one-return channel substitutions on fresh stress layouts.

Playback is a diagnostic. The request tape of the target wind is available
offline. Only the unmodified Player, scored separately, responds to images.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import json
from pathlib import Path
import secrets
from unittest.mock import patch

import numpy as np

from . import look, run
from .look import ROOT, dump, lines, require
from .scene import Case, draw
from .spec import H, CONTROL_HZ
from .study import signature, digest, Recorded, Playback

RESULTS = ROOT / "results" / "aim"
N = 256
CHANNELS = {"old": (), "move": (1,), "tilt": (4,), "both": (1, 4)}
LABELS = ("player", *CHANNELS)
PERIOD = 1000 // CONTROL_HZ


def previous():
    used = look.prior().union(look.design(look.RESULTS))
    require(len(used) == 15616, "Earlier plans changed")
    return used


def sources():
    extra = ("rally/look.py", "rally/aim.py", "docs/aim-plan.md", "results/look/plan.json")
    return {**signature(), **{p: digest(ROOT / p) for p in extra}}


def design(folder):
    plan = json.loads((folder / "plan.json").read_bytes())
    require(plan["sha256"] == sources(), "Source or design changed")
    ids = plan["seeds"]
    require(len(ids) == len(set(ids)) == N and not previous().intersection(ids), "Duplicate layout")
    require(all(2**39 <= k < 2**46 for k in ids), "Bad seed")
    return ids


def freeze(folder):
    folder.mkdir(exist_ok=True, parents=True)
    if any(folder.iterdir()):
        raise FileExistsError("Specify an empty output directory")
    old = previous()
    seeds = []
    rng = secrets.SystemRandom()
    while len(seeds) < N:
        k = rng.randrange(2**39, 2**46)
        if k not in old and k not in seeds:
            seeds.append(k)
    with (folder / "plan.json").open("x", encoding="utf8") as f:
        f.write(dump({"sha256": sources(), "seeds": seeds}))
    design(folder)
    print("Frozen", N, "new stress pairs")


def observe(case, user, name):
    points, events = [], []

    class Track(run.Plant):
        def begin(self):
            super().begin()
            points.append(self.p.copy())

    with patch.object(run, "Plant", Track):
        score = run.simulate(case, lambda: user, log=events)
    require(score["reason"] not in ("solver", "timeout"), score)
    first = next((e for e in events if e["kind"] == "hit" and e["index"] == 1), None)
    gust = next((e for e in events if e["kind"] == "wind"), None)
    hit = next((e for e in events if e["kind"] == "hit" and e["index"] == 2), None)
    clear = next((e for e in events if e["kind"] == "clear" and e["index"] == 2), None)
    require(bool(hit) == (score["completed"] >= 1), "Return mismatch")
    require(bool(clear) == (score["cleared"] >= 2), "Window mismatch")
    if hit:
        require(gust and hit["side"] != first["side"], "Unexpected receiver")
        points = points[: round(hit["time"] / H)]  # Last point is at the impulse step start.
    row = {
        "seed": case.seed,
        "flip": case.flip,
        "condition": name,
        "wind_ms": round(1000 * gust["time"]) if gust else None,
        "hit_ms": round(1000 * hit["time"]) if hit else None,
        "radial_mm": 1000 * float(hit["radial"]) if hit else None,
        "clear_ms": round(1000 * clear["time"]) if clear else None,
        "bound_mm": 1000 * float(clear["margin"]) if clear else None,
        "stop": None if clear else score["reason"],
    }
    return row, first, np.array(points)


def substitute(old, new, receiver, axes, hit_ms):
    n = min(len(old), len(new))
    if hit_ms is not None:
        n = min(n, (hit_ms + PERIOD - 1) // PERIOD)
    out = old.copy()
    if axes:
        out[:n, receiver, list(axes)] = new[:n, receiver, list(axes)]
    for k, arm, field in np.argwhere(out != old):
        require(k < n and arm == receiver and field in axes, "Channel leakage")
    return out


def layout(seed):
    cases = [Case(seed, "stress", flip, 2) for flip in (False, True)]
    require(all(draw(c) == draw(Case(seed, c.mode, c.flip, 8)) for c in cases), "Scene drift")
    rec = [Recorded(), Recorded()]
    refs = [observe(c, u, "player") for c, u in zip(cases, rec)]
    tapes = [np.stack(u.tape) for u in rec]
    onset = refs[0][0]["wind_ms"]
    require(onset == refs[1][0]["wind_ms"] and refs[0][1] == refs[1][1], "Changed serve")
    n = min(map(len, tapes)) if onset is None else onset // PERIOD + draw(cases[0]).lag + 1
    require(np.array_equal(tapes[0][:n], tapes[1][:n]), "Early response")
    result = []
    for i, case in enumerate(cases):
        base, serve, incoming = refs[i]
        receiver = 1 - serve["side"] if serve else int(draw(case).start[0] < 0)
        result.append(base)
        paths = [incoming]
        for label, axes in CHANNELS.items():
            tape = substitute(tapes[1 - i], tapes[i], receiver, axes, base["hit_ms"])
            row, first, points = observe(case, Playback(tape), label)
            require(serve == first and row["wind_ms"] == onset, "Serve or wind drift")
            result.append(row)
            paths.append(points)
        for a, b in combinations(paths, 2):
            m = min(len(a), len(b))
            require(m > 0 and np.array_equal(a[:m], b[:m]), "Incoming ball changed")
    return result


def analyze(rows, ids):
    require(len(rows) == len(ids) * 2 * len(LABELS), "Wrong row count")
    results = {
        k: {"hit_pairs": 0, "clear_pairs": 0, "safe5_pairs": 0, "hits": 0, "clears": 0} for k in LABELS
    }
    table = dict(tilt_only=0, move_only=0, both=0, neither=0)
    counts = dict(
        both_hit=0,
        move_closer=0,
        tilt_closer=0,
        move_nearer_tilt_pass=0,
        tilt_nearer_move_pass=0,
        repeated_in_both=0,
    )
    itr = iter(rows)
    for seed in ids:
        passed = {}
        winds = set()
        for flip in (False, True):
            for label in LABELS:
                row = next(itr)
                idx = (row["seed"], row["flip"], row["condition"])
                require(idx == (seed, flip, label), "Record order")
                a, b, c = row["wind_ms"], row["hit_ms"], row["clear_ms"]
                winds.add(a)
                require((b is None) == (row["radial_mm"] is None), "Incomplete hit")
                require((c is None) == (row["stop"] is not None) == (row["bound_mm"] is None), "Stop")
                if b is not None:
                    require(a is not None and a < b and row["radial_mm"] >= 0.0, "Invalid hit")
                if c is not None:
                    require(b is not None and b < c and row["bound_mm"] > 0.0, "Invalid crossing")
                passed[idx] = row
        require(len(winds) == 1, "Wind drift")
        ok = {}
        for label in LABELS:
            pair = [passed[seed, flip, label] for flip in (False, True)]
            hits = sum(r["hit_ms"] is not None for r in pair)
            clears = sum(r["clear_ms"] is not None for r in pair)
            ok[label] = clears == 2
            results[label]["hits"] += hits
            results[label]["clears"] += clears
            results[label]["hit_pairs"] += hits == 2
            results[label]["clear_pairs"] += ok[label]
            results[label]["safe5_pairs"] += all((r["bound_mm"] or 0.0) >= 5.0 for r in pair)
        table[
            {
                (True, False): "tilt_only",
                (False, True): "move_only",
                (True, True): "both",
                (False, False): "neither",
            }[ok["tilt"], ok["move"]]
        ] += 1
        reverse = 0
        for flip in (False, True):
            a, b = (passed[seed, flip, key] for key in ("move", "tilt"))
            m, t = a["radial_mm"], b["radial_mm"]
            if m is not None and t is not None:
                counts["both_hit"] += 1
                counts["move_closer"] += m < t
                counts["tilt_closer"] += t < m
                reverse += m < t and a["clear_ms"] is None and b["clear_ms"] is not None
                counts["tilt_nearer_move_pass"] += (
                    t < m and b["clear_ms"] is None and a["clear_ms"] is not None
                )
        counts["move_nearer_tilt_pass"] += reverse
        counts["repeated_in_both"] += reverse == 2
    return {
        "pairs": len(ids),
        "conditions": results,
        "tilt_vs_move": table,
        "difference_pairs": table["tilt_only"] - table["move_only"],
        "reversals": counts,
    }


def execute(folder, write, repeat, jobs):
    ids = design(folder)
    path, summary = folder / "trials.jsonl", folder / "summary.json"
    if write or repeat:
        if write and (path.exists() or summary.exists()):
            raise FileExistsError("Results already present")
        rows = []
        with ProcessPoolExecutor(jobs) as pool:
            for i, group in enumerate(pool.map(layout, ids), 1):
                rows.extend(group)
                if i % 32 == 0:
                    print(i, "layouts", flush=True)
        if write:
            with path.open("x", encoding="utf8") as f:
                f.write(lines(rows))
        else:
            require(path.read_bytes() == lines(rows).encode(), "Replay differs from archive")
    else:
        rows = list(map(json.loads, path.read_bytes().splitlines()))
    report = analyze(rows, ids)
    doc = dump({**report, "sha256": {"plan": digest(folder / "plan.json"), "trials": digest(path)}})
    if write:
        with summary.open("x", encoding="utf8") as f:
            f.write(doc)
    else:
        require(summary.read_bytes() == doc.encode(), "Summary disagrees")
    print(doc, "Verified", len(rows), "single-direction records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "run", "verify", "pilot"])
    parser.add_argument("--folder", type=Path, default=RESULTS)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    if args.jobs < 1 or (args.repeat and args.action != "verify"):
        parser.error("Use positive jobs, --repeat only with verify")
    if args.action == "pilot":
        block = layout(look.EXAMPLE)
        print(dump(block), dump(analyze(block, [look.EXAMPLE])))
    elif args.action == "freeze":
        freeze(args.folder)
    else:
        execute(args.folder, args.action == "run", args.repeat, args.jobs)
