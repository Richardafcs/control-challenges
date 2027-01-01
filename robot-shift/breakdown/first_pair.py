"""Recreate the upper-left lamp of the two-channel comparison.

Replay both winds of the first seed in the locked draw. There is no
search over the test set. Cross-check against the corresponding singles
and retain the unrounded cut-off time and original camera poses.
"""

import argparse
import json
import numpy as np
from .take import ROOT, WORK, Case, Recorded, aim, perform, check
from pathlib import Path

PILOT = WORK / "pilot"
NAMES = ("a_first", "b_first")
TAKES = ROOT / "results" / "aim"


def build(out=None):
    seeds = json.loads((TAKES / "plan.json").read_bytes())["seeds"]
    seed = seeds[0]
    rows = [json.loads(s) for s in (TAKES / "trials.jsonl").read_bytes().splitlines()]
    both = {(r["seed"], r["flip"]): r for r in rows if r["condition"] == "both"}
    dark = [(i, s, v) for i, s in enumerate(seeds) for v in (False, True) if not both[s, v]["clear_ms"]]
    check(
        dark == [(52, 23025877042909, False), (52, 23025877042909, True), (73, 48773608669903, True)],
        "Unexpected dark lamps",
    )
    check(all(both[dark[0][1], v]["wind_ms"] is None for v in (False, True)), "Unexpected first serve")
    check(both[dark[-1][1], True]["hit_ms"] is not None, "Second lamp never returned")
    challenge = json.loads((ROOT / "docs" / "one-more.json").read_text())
    check(challenge["seed"] == dark[-1][1], "Interactive case mismatch")
    cases = [Case(seed, "stress", flip, 2) for flip in (False, True)]
    controls = [Recorded(), Recorded()]
    histories = [aim.observe(c, p, "player") for c, p in zip(cases, controls)]
    commands = [np.stack(p.tape) for p in controls]
    check(aim.layout(seed) == [r for r in rows if r["seed"] == seed], "First matches changed")
    data = {}
    meta = {}
    for j, (name, case) in enumerate(zip(NAMES, cases)):
        results, serve, _ = histories[j]
        check(serve["side"] == 1, "Expected the first return by the left paddle")
        tape = aim.substitute(commands[1 - j], commands[j], 0, aim.CHANNELS["both"], results["hit_ms"])
        item, readings = perform(case, tape)
        row = both[seed, case.flip]
        check(item["clear"] and round(item["cutoff"] * 1000) == row["clear_ms"], "Window did not clear")
        check(round(item["hit"] * 1000) == row["hit_ms"], "Unmatched return")
        check(abs(item["radial"] * 1000 - row["radial_mm"]) < 1.0e-9, "Unexpected radial position")
        check(abs(item["bound"] * 1000 - row["bound_mm"]) < 1.0e-9, "Unexpected window clearance")
        data.update({name + "_" + key: a for key, a in readings.items()})
        meta[name] = item
        print(seed, name, item["hit"], "to", item["cutoff"], item["clear"])
    if out:
        out.mkdir(exist_ok=True, parents=True)
        np.savez_compressed(out / "shots.npz", **data)
        (out / "shots.json").write_text(json.dumps(meta, indent=2, allow_nan=False) + "\n")
    return data, meta


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    build(p.parse_args().out)
