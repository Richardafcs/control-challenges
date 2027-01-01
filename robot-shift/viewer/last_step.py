"""Post hoc geometry at the 17 safety stops, without changing a score.

Replay to the archived endpoint. Beyond it use only a piecewise-linear
gravity extrapolation. It is deliberately *not* an extra simulated step.
"""

import argparse
import csv
import io
from math import ceil, floor
from pathlib import Path

import numpy as np

from rally.follow import Follow
from rally.holdout import records
from rally.run import simulate
from rally.scene import Case, draw
from rally.spec import GATE_HALF, Y0, Z0, G, H, R
from viewer.crossings import closest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/last-step.csv"
COLS = (
    "pair",
    "wind",
    "attempt",
    "seed",
    "stop_s",
    "edge",
    "bound_mm",
    "step_low_mm",
    "step_high_mm",
    "to_exit_low_mm",
    "to_exit_high_mm",
)
EDGES = ("y-", "y+", "z-", "z+")


def bounds(scene, hit, end, n=2048):
    """Enclose minimum section clearance in the rejected step and through exit.

    All distances here are metres. x is monotone in the extrapolation. The
    bound on section radius is exact on each slice, including near tangency.
    The centre offsets use a Lipschitz bound, so we need no derivative of
    radius. The upper bound is attained at explicit sampled points.
    """
    t = end["time"]
    x, y, z = end["ball"]
    vx, vy, vz = map(float, hit["outgoing"])
    if not (abs(x) < R + GATE_HALF and abs(vx) > 0.25 and n > 0):
        raise ValueError("Unexpected stop or resolution")
    vz -= G * (t - hit["time"] + H)
    leave = (R + GATE_HALF - np.sign(vx) * x) / abs(vx)
    m = ceil(leave / H)
    start = np.arange(m)[:, None] * H
    grid = np.minimum(leave, start + np.linspace(0, H, n + 1)[None, :])
    mid = (grid[:, :-1] + grid[:, 1:]) / 2
    half = (grid[:, 1:] - grid[:, :-1]) / 2

    def offsets(s):
        tr = t + s
        dx = abs(x + vx * s)
        dy = abs(y + vy * s - Y0 - scene.amplitudes[0] * np.sin(scene.phase[0] + tr * scene.omega[0]))
        dz = abs(
            z
            + vz * s
            - G * start * ((start - H) / 2 + s - start)
            - Z0
            - scene.amplitudes[1] * np.sin(scene.phase[1] + tr * scene.omega[1])
        )
        return dx, dy, dz

    def section(dx):
        return np.sqrt(np.maximum(0, R * R - np.maximum(0, dx - GATE_HALF) ** 2))

    w, h = scene.window
    dx, dy, dz = offsets(mid)
    ly = abs(vy) + scene.amplitudes[0] * scene.omega[0]
    lz = abs(vz - G * start) + scene.amplitudes[1] * scene.omega[1]
    low = np.minimum(w - dy - half * ly, h - dz - half * lz) - section(dx - half * abs(vx))
    xx, yy, zz = offsets(grid)
    samples = np.minimum(w - yy, h - zz) - section(xx)
    intervals = [(a.min(), b.min()) for a, b in ((low[0], samples[0]), (low, samples))]
    if any(a > b + 1e-12 for a, b in intervals):
        raise ArithmeticError("Inverted bracket")
    return intervals


def findings():
    for i, (_, row) in enumerate(records(ROOT / "results/holdout")):
        if row["passed"]:
            continue
        case = Case(*(row[k] for k in ("seed", "mode", "flip", "goal")))
        ev = []
        score = simulate(case, Follow, log=ev)
        hits = [e for e in ev if e["kind"] == "hit"]
        full = {
            "control": "follow",
            **score,
            "return_s": [e["time"] for e in hits[1:]],
            "window_mm": [round(e["margin"] * 1000, 3) for e in ev if e["kind"] == "clear"]
            + [score["gate_mm"]],
        }
        if full != row or ev[-1]["reason"] != "window":
            raise ValueError("Failed to reproduce the archived record")
        scene = draw(case)
        hit, end = hits[-1], ev[-1]
        check = closest(scene, hit, end)
        if check[1] != round(score["gate_mm"] * 1000):
            raise ValueError("Endpoint or original bound disagrees with the log")
        bracket = bounds(scene, hit, end)
        for (a, b), (aa, bb) in zip(bracket, bounds(scene, hit, end, 8192), strict=True):
            if not (b - a < 1.0e-6 and a - 1.0e-11 <= aa <= bb <= b + 1.0e-11 and a * b > 0):
                raise ValueError("Unresolved or inconsistent geometry")
        # Outward display rounding with a one-nanometre numerical cushion.
        numbers = [
            f"{f(v * 1e7 + sign * 0.01) / 1e4:.4f}"
            for span in bracket
            for v, f, sign in zip(span, (floor, ceil), (-1, 1), strict=True)
        ]
        yield (
            i // 2 + 1,
            "AB"[i % 2],
            hit["index"],
            case.seed,
            f"{end['time']:.3f}",
            EDGES[check[-1]],
            f"{row['gate_mm']:.3f}",
            *numbers,
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="Write a new report instead of checking it")
    args = p.parse_args()
    rows = list(findings())
    doc = io.StringIO()
    writer = csv.writer(doc, lineterminator="\n")
    writer.writerow(COLS)
    writer.writerows(rows)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="") as f:
            f.write(doc.getvalue())
    elif OUT.read_text(encoding="utf-8") != doc.getvalue():
        raise ValueError("Last-step extrapolation report differs")
    print(
        f"{len(rows)} replayed stops. {sum(float(x[-2]) > 0 for x in rows)} positive through projected exit. No scores changed."
    )


if __name__ == "__main__":
    main()
