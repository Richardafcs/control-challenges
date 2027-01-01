"""Reconstruct the tightest step of every window approach from logged ball strikes.

From a strike to a window the ball is in unforced flight under gravity.
No controller or simulation code is replaced. Predictions made from the
strike are checked against the actual simulated positions and scores.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from math import dist, sqrt
from pathlib import Path

from rally.player import Player
from rally.run import simulate
from rally.scene import Case, draw
from rally.spec import GATE_HALF, G, H, R

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "viewer/crossings.jsonl"


def trials():
    for name in ("rally", "endurance"):
        with (ROOT / "results" / name / "trials.jsonl").open(encoding="utf-8") as f:
            for row in map(json.loads, f):
                if row.pop("control", "player") == "player":
                    yield row


def closest(scene, hit, end):
    """Return time at step start, bound, midpoint offset and section envelope.

    Time is in ms and lengths are integer micrometres. The final number is
    the mathematical limiting side. +Y points right and +Z points up here.
    """
    x0, y0, z0 = hit["ball"]
    vx, vy, vz = map(float, hit["outgoing"])
    steps = round((end["time"] - hit["time"]) / H)
    ty = H / 2 * (abs(vy) + scene.amplitudes[0] * scene.omega[0])
    tz = H / 2 * (scene.amplitudes[1] * scene.omega[1])
    dt = steps * H
    check = (x0 + vx * dt, y0 + vy * dt, z0 + dt * (vz - (dt + H) * G / 2))
    if dist(check, end["ball"]) > 1e-10:
        raise ValueError("Free-flight endpoint disagrees with physics")
    best = float("inf")
    result = None
    for k in range(steps + 1):
        # In a semi-implicit Euler step the segment velocity includes
        # the entire current step's gravity increment.
        dt = k * H
        x1 = x0 + vx * dt
        x2 = x1 + vx * H
        dx = max(0, (0 if x1 * x2 <= 0 else min(abs(x1), abs(x2))) - GATE_HALF)
        if dx >= R:
            continue
        r = sqrt(R**2 - dx**2)
        t = hit["time"] + dt
        gy, gz = scene.gate(t + H / 2)
        v_next = vz - (dt + H) * G
        y = y0 + (dt + H / 2) * vy - gy
        z = z0 + dt * (vz - (dt + H) * G / 2) + H / 2 * v_next - gz
        ry, rz = r + ty, r + tz + H / 2 * abs(v_next)
        sides = (
            scene.window[0] + y - ry,
            scene.window[0] - y - ry,
            scene.window[1] + z - rz,
            scene.window[1] - z - rz,
        )
        least = min(sides)
        if least < best:
            best = least
            result = [
                round(1000 * t),
                *(round(value * 1e6) for value in (least, y, z, r, ry, rz)),
                sides.index(least),
            ]
    if result is None:
        raise ValueError("No ball section crossed the slab")
    if end["kind"] == "clear":
        if best <= 0 or abs(best - end["margin"]) > 1e-10:
            raise ValueError("Clearance disagrees with the simulator")
    elif best > 0 or result[0] != round(1000 * end["time"]):
        raise ValueError("Reconstructed rejection happened on the wrong step")
    return result


def extract(reference):
    spec = Case(*(reference[k] for k in ("seed", "mode", "flip", "goal")))
    scene = draw(spec)
    events = []
    score = simulate(spec, Player, log=events)
    if "return_s" in reference:
        score["return_s"] = [event["time"] for event in events if event["kind"] == "hit"][1:]
    if score != reference:
        raise ValueError(f"Reference does not reproduce: {spec}")
    points = []
    hit = None
    for e in events:
        if e["kind"] == "hit":
            hit = e
        elif e["kind"] == "clear" or (e["kind"] == "end" and e["reason"] == "window"):
            if hit is None or hit["index"] != len(points) + 1:
                raise ValueError("Strike order mismatch")
            points.append(closest(scene, hit, e))
            hit = None
    if len(points) != score["cleared"] + int(score["reason"] == "window"):
        raise ValueError("Unexpected number of approaches")
    if min(p[1] for p in points) != round(score["gate_mm"] * 1000):
        raise ValueError("The episode minimum does not match")
    item = {**vars(spec), "half": [round(d * 1e6) for d in scene.window], "points": points}
    return json.dumps(item, separators=(",", ":")) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="Write a new file instead of checking the archived traces")
    p.add_argument("--jobs", type=int, default=2)
    args = p.parse_args()
    if args.jobs < 1:
        p.error("Use a positive worker count")
    rows = list(trials())
    path = args.out or OUT
    approaches = 0
    with (
        path.open("x" if args.out else "r", encoding="utf-8") as stream,
        ProcessPoolExecutor(args.jobs) as pool,
    ):
        for i, line in enumerate(pool.map(extract, rows), 1):
            if args.out:
                stream.write(line)
            elif stream.readline() != line:
                raise ValueError(f"Crossing record {i} does not match")
            approaches += len(json.loads(line)["points"])
            if i % 128 == 0:
                print(i, len(rows), approaches, flush=True)
        if not args.out and stream.read():
            raise ValueError("Unexpected extra data")
    print(f"Matched {len(rows)} complete episodes and {approaches} approaches.")


if __name__ == "__main__":
    main()
