"""Replay the film scene in a fixed window coordinate frame.

Each circular section is a conservative envelope for 2 ms. The clock,
positions and pass/fail event come from the unchanged live simulator.
The pilot is excluded from the population strip below the viewer.
"""

import argparse
import json
import struct
import zlib
from base64 import b64encode
from hashlib import sha256
from itertools import pairwise
from math import sqrt
from pathlib import Path
from unittest.mock import patch

import numpy as np

from rally import look, run
from rally.look import require
from rally.player import Player
from rally.scene import Case, draw
from rally.spec import GATE_HALF, H, R
from viewer.guess import forecast

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "media/one-look.html"
PILOT = Case(look.EXAMPLE, "stress", True, 2)
OPTIONS = (*look.LEVELS, "full")


def image(array):
    """Lossless indexed PNG. Use a single stored block for portable byte checks."""
    h, w, c = array.shape
    palette, indices = np.unique(array.reshape(-1, c), axis=0, return_inverse=True)
    require(c == 3 and array.dtype == np.uint8 and len(palette) <= 256, "RGB palette")
    data = np.pad(indices.reshape(h, w).astype(np.uint8), ((0, 0), (1, 0))).tobytes()
    n = len(data)
    require(n < 65536, "Image too large")
    block = b"\x78\x01\x01" + struct.pack("<HH", n, 65535 - n) + data
    block += struct.pack(">I", zlib.adler32(data))
    require(zlib.decompress(block) == data, "Stored PNG block")

    def chunk(name, payload):
        return (
            struct.pack(">I", len(payload)) + name + payload + struct.pack(">I", zlib.crc32(name + payload))
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0))
        + chunk(b"PLTE", palette.tobytes())
        + chunk(b"IDAT", block)
        + chunk(b"IEND", b"")
    )
    return {
        "src": "data:image/png;base64," + b64encode(png).decode(),
        "sha": sha256(array.tobytes()).hexdigest(),
    }


def section(scene, t, x, y, z, vx, vy, vz):
    """Explicit swept cross-section, in mm, with the window centre at (0,0)."""
    half = H / 2
    low, high = sorted((x, x + H * vx))
    offset = max(0, low - GATE_HALF, -GATE_HALF - high)
    radius = sqrt(max(0, R * R - offset**2))
    inner = scene.gate(t + half)
    u, v = y + half * vy - inner[0], z + half * vz - inner[1]
    du, dv = [half * (abs(speed) + a * w) for speed, a, w in zip((vy, vz), scene.amplitudes, scene.omega)]
    dy = scene.window[0] - abs(u) - du - radius
    dz = scene.window[1] - abs(v) - dv - radius
    axis = ("left" if u < 0 else "right") if dy <= dz else ("bottom" if v < 0 else "top")
    return {
        "t": round(1000 * t),
        "edge": axis,
        **{
            k: round(float(v) * 1000, 7)
            for k, v in zip(("x", "y", "r", "dx", "dy", "gap"), (u, -v, radius, du, dv, min(dy, dz)))
        },
    }


def replay(label, reference, onset):
    """Instrument margin(), not the policy, and compare to a second run."""
    sections = []
    last = {}
    events = []
    original = run.margin

    def witness(scene, t, *args):
        value = original(scene, t, *args)
        if len(events) and events[-1]["kind"] == "hit" and events[-1]["index"] == 2 and np.isfinite(value):
            frame = section(scene, t, *args)
            require(abs(frame["gap"] - 1000 * value) < 1e-6, "Envelope disagrees with scorer")
            sections.append(frame)
        return value

    def observe(t, robot, player, view, scene):
        strike = player.plan
        if strike is not None and strike.side == 0 and t < 0.596 and strike is not last.get("strike"):
            last.update(
                strike=strike,
                stamp=round(view.stamp * 1000),
                time=round(t * 1000),
                images=view.images.copy(),
            )

    def new():
        return Player() if label == "full" else look.Cutoff(onset, int(label))

    with patch.object(run, "margin", witness):
        result = run.simulate(PILOT, new, log=events, observe=observe)
    check = []
    require(
        result == run.simulate(PILOT, new, log=check) and check == events,
        "Observation altered the run",
    )
    clear = next((e for e in events if e["kind"] == "clear" and e["index"] == 2), None)
    hit = next(e for e in events if e["kind"] == "hit" and e["index"] == 2)
    require(round(hit["time"] * 1000) == reference["hit_ms"] and hit["side"] == 0, "First hit")
    require(all(b["t"] - a["t"] == 2 for a, b in pairwise(sections)), "Cut inside crossing")
    worst = min(range(len(sections)), key=lambda k: sections[k]["gap"])
    bound = sections[worst]["gap"]
    require(bool(clear) == (reference["clear_ms"] is not None) == (bound > 0), "Changed score")
    if clear:
        require(abs(bound - reference["gap_mm"]) < 1e-6, "Clearance")
    else:
        require(result["reason"] == "window" and abs(result["gate_mm"] - bound) <= 0.00051, "Window stop")
        require(worst == len(sections) - 1, "Simulated after rejection")
    require(last["stamp"] == 420 + 10 * (8 if label == "full" else int(label)), "Last plan change")
    require(last["time"] == last["stamp"] + 20, "Camera lag")
    trace = {
        "frames": sections,
        "closest": worst,
        "pass": bool(clear),
        "stamp": last["stamp"],
        "command": last["time"],
        "roll": round(float(np.rad2deg(last["strike"].target[4])), 5),
        "landing": round(1000 * last["strike"].landing[1], 6),
    }
    return trace, last["images"]


def pilot():
    refs = {r["condition"]: r for r in look.layout(PILOT.seed) if r["flip"]}
    onset = refs["full"]["wind_ms"]
    require(onset == 424, "Pilot onset")
    views, traces = {}, {}
    for label in OPTIONS:
        trace, rgb = replay(label, refs[label], onset)
        traces[label] = trace
        stamp = str(trace["stamp"])
        if stamp in views:
            require(views[stamp] == [image(a) for a in rgb], "Inconsistent sensor pair")
        else:
            views[stamp] = [image(a) for a in rgb]
    require(traces["8"] == traces["full"], "Plan should already be locked in the film example")
    require([k for k, t in traces.items() if not t["pass"]] == ["1"], "Review narrative")
    window = [round(1000 * h) for h in draw(PILOT).window]
    require(window == [57, 61] and R == 0.016 and H == 0.002, "Geometry")
    diagram = forecast(PILOT, onset)
    require(diagram["split"][1] == traces["5"]["landing"], "Different plan in forecast")
    return {"images": views, "runs": traces, "onset": onset, "window": window, "guess": diagram}


def population():
    look.execute(look.RESULTS, False, False, 1)
    seeds = look.design(look.RESULTS)
    trials = list(map(json.loads, (look.RESULTS / "trials.jsonl").read_bytes().splitlines()))
    table = {(r["condition"], r["seed"], r["flip"]): r["clear_ms"] is not None for r in trials}
    return {
        k: "".join("1" if table[k, s, False] and table[k, s, True] else "0" for s in seeds) for k in OPTIONS
    }


def export(check):
    data = {**pilot(), "field": population()}
    template = Path(__file__).with_name("look.in").read_text(encoding="utf-8")
    require(template.count("%%LOOK%%") == 1, "Missing template token")
    html = template.replace("%%LOOK%%", json.dumps(data, allow_nan=False, separators=(",", ":")))
    if check:
        require(PAGE.read_bytes() == html.encode(), "Regenerate with python -m viewer.look")
        print("Verified the aperture, the two sensor images per instant and the paired cutoff strip.")
    else:
        PAGE.write_bytes(html.encode())
        print("Wrote", PAGE.name)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--check", action="store_true")
    export(arg.parse_args().check)
