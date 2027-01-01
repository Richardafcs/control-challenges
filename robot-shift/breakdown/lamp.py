"""Post hoc controls at a missed first return. Never changes an official result."""

import argparse
import json
from pathlib import Path

import numpy as np

from rally import aim
from rally.scene import Case, draw
from rally.spec import H, R, GATE_HALF, THICK, FACE
from rally.study import Recorded, Playback
from .take import check, perform

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "aim"
PAGE = ROOT / "media" / "one-more.html"
NOTE = ROOT / "docs" / "one-more.json"
SEED = 48773608669903
START = 0.650
CHANGE = (0, 2, 3)
KEYS = ("reach", "lift", "pitch")


def board():
    rows = list(map(json.loads, (RAW / "trials.jsonl").read_text().splitlines()))
    seeds = json.loads((RAW / "plan.json").read_bytes())["seeds"]
    table = {(r["seed"], r["flip"], r["condition"]): r for r in rows}
    check(len(table) == len(rows) == 2560 and len(set(seeds)) == len(seeds) == 256, "Bad count")
    lights = {}
    score = json.loads((RAW / "summary.json").read_bytes())["conditions"]
    for label in aim.LABELS:
        lights[label] = [
            all(table[s, wind, label]["clear_ms"] is not None for wind in (0, 1)) for s in seeds
        ]
        check(sum(lights[label]) == score[label]["clear_pairs"], "Bad lights")
    dark = [s for s, ok in zip(seeds, lights["both"]) if not ok]
    (serve,) = (s for s in dark if table[s, False, "player"]["wind_ms"] is None)
    check(set(dark) == {SEED, serve}, "Recheck the case")
    check(all(table[serve, w, k]["wind_ms"] is None for k in lights for w in (0, 1)), "Serve")
    check(all(table[SEED, w, "player"]["clear_ms"] for w in (0, 1)), "Full feedback")
    check(
        table[SEED, False, "both"]["clear_ms"] and table[SEED, True, "both"]["stop"] == "window",
        "Direction",
    )
    return lights, seeds, table


def get():
    lights, seeds, archive = board()
    cases = [Case(SEED, "stress", f, 2) for f in (False, True)]
    rec = [Recorded(), Recorded()]
    primary = [aim.observe(c, p, "player") for c, p in zip(cases, rec)]
    src, ref = primary
    hit_ms = ref[0]["hit_ms"]
    check(ref[1]["side"] == 1, "First receiver")
    scene = draw(cases[1])
    result = {}
    states = {}
    for k in range(8):
        axes = tuple(i for j, i in enumerate(CHANGE) if (k >> j) & 1)
        tape = aim.substitute(np.stack(rec[0].tape), np.stack(rec[1].tape), 0, (1, 4, *axes), hit_ms)
        row, serve, incoming = aim.observe(cases[1], Playback(tape), "both" if k == 0 else "other")
        check(serve == ref[1] and row["wind_ms"] == ref[0]["wind_ms"], "Serve drift")
        n = min(len(incoming), len(ref[2]))
        check(np.array_equal(incoming[:n], ref[2][:n]), "Incoming path")
        if k == 0:
            check(row == archive[SEED, True, "both"], "Saved direction")
        if k == 7:
            check({**row, "condition": "player"} == archive[SEED, True, "player"], "All five components")
        meta, arrays = perform(cases[1], tape)
        state = arrays["state"]
        first = round(START / H)
        end = round(meta["cutoff"] / H)
        contact = round(meta["impulse"] / H)
        check(end + 1 == len(state) and first < contact < end, "Clock")
        check(row["hit_ms"] == round(meta["hit"] * 1000), "Contact")
        check(row["clear_ms"] == (round(meta["cutoff"] * 1000) if meta["clear"] else None), "Clear")
        check(row["stop"] in (None, "window"), "Unexpected case")
        check(max(abs(state[contact:, 2] - state[contact:, 16])) + R < scene.window[0], "Lateral clearance")
        launch = (state[contact + 1, 1:4] - state[contact, 1:4]) / H
        check(launch[0] > 0.0 and launch[2] > 0.0, "Launch")
        result[k] = dict(
            extra=[v for i, v in zip(CHANGE, KEYS) if i in axes],
            impact_ms=round(meta["impulse"] * 1000),
            radial_mm=round(row["radial_mm"], 4),
            launch_mps=launch.round(6).tolist(),
            end_ms=round(meta["cutoff"] * 1000),
            clear=meta["clear"],
            lower_mm=round(row["bound_mm"], 5) if row["bound_mm"] is not None else None,
            sill_mm=round(1000 * (state[-1, 17] - scene.window[1]), 4),
            z_mm=round(1000 * state[-1, 3], 4),
        )
        # Each sample contains ball xyz, measured playing face centre xyz,
        # unit normal xyz, aperture yz. No extra samples after the stop.
        fields = [1, 2, 3, 4, 5, 6, 9, 12, 15, 16, 17]
        states[k] = state[first:, fields].round(8).tolist()

    mark = json.loads((RAW / "summary.json").read_bytes())["pairs"]
    note = dict(
        seed=SEED,
        wind="B",
        mode="stress",
        original_pairs=mark,
        opposite=archive[SEED, False, "both"],
        runs=result,
    )
    data = dict(
        meta=note,
        step=H,
        start=START,
        radius=R,
        half=GATE_HALF,
        win=scene.window,
        bat=FACE,
        thickness=THICK,
        focus=seeds.index(SEED),
        lamps=lights,
        frames=states,
    )
    return note, data


def publish(path, data, verify):
    if verify:
        check(path.read_bytes() == data.encode("utf8"), "Update " + str(path))
    else:
        path.write_text(data, encoding="utf8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    cli.add_argument("--log", action="store_true", help="Check or write the JSON only")
    opts = cli.parse_args()
    note, data = get()
    publish(NOTE, json.dumps(note, indent=2, allow_nan=False) + "\n", opts.check)
    if not opts.log:
        source = Path(__file__).with_name("lamp.in").read_text(encoding="utf8")
        check(source.count("@@ONE@@") == 1, "Placeholder")
        dump = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
        publish(PAGE, source.replace("@@ONE@@", dump), opts.check)
    print("Verified all eight variants of the same example")
