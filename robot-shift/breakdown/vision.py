"""Where the controller aimed. Log the frozen plan before the ball reaches the bat."""

import argparse
import json
from pathlib import Path

import numpy as np
from rally import run
from rally.scene import Case, draw
from rally.study import Recorded
from rally.spec import CENTRE, PPM, Z_MID, Y_MID, WIDTH, HEIGHT, R
from cinema.capture import SEED, TRIALS


ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs" / "first-aim.json"


def measure(captures=None, output=None):
    b = Case(SEED, "stress", True, 24)
    ctr = Recorded()
    history = []
    eyes = []
    times = []

    def read(t, robot, player, view, scene):
        if t > 0.89:
            return
        times.append([t, view.stamp])
        eyes.append(view.images.copy())
        history.append(player.plan)

    dataset = [json.loads(row) for row in TRIALS.read_bytes().splitlines()]
    logs = []
    score = run.simulate(b, lambda: ctr, observe=read, log=logs)
    if {"control": "player", **score} not in dataset:
        raise ValueError("No matching archive")
    if output is not None:
        output.update(eyes=np.asarray(eyes), times=np.asarray(times), events=logs)
    regions = draw(b).window
    hit = next(e for e in logs if e["kind"] == "hit" and e["index"] == 2)
    passage = next(e for e in logs if e["kind"] == "clear" and e["index"] == 2)
    # Freeze at the last plan set before that return. Do not optimise
    # the forecast against the realised landing or crossing.
    idx = next(i for i, (t, _) in enumerate(times) if t >= hit["time"]) - 1
    plan = history[idx]
    final = next(i for i, p in enumerate(history) if p is plan)
    if final != 52 or not all(p is plan for p in history[final : idx + 1]):
        raise ValueError("Change of final plan")
    if not (
        times[final][1] < times[final][0] < plan.time < hit["time"] < plan.crossing[0] < passage["time"]
    ):
        raise ValueError("Plan time")
    if captures:
        with np.load(captures / "b.npz") as f:
            if not (
                np.array_equal(eyes, f["eyes"][: len(eyes)])
                and np.array_equal(times, f["clocks"][: len(eyes)])
                and np.array_equal(ctr.tape, f["commands"])
            ):
                raise ValueError("Camera frames or actions changed")
            b_pose = f["poses"][:184].copy()
            b_gate = f["gates"][:184].copy()
        # The opening shots can be used through .365 inclusive.
        with np.load(captures / "a.npz") as f:
            if not (np.array_equal(b_pose, f["poses"][:184]) and np.array_equal(b_gate, f["gates"][:184])):
                raise ValueError("No match at the prologue cut")
    u, v = CENTRE
    x, y, z = plan.landing
    t, gy, gz = plan.crossing
    projections = []
    for i, mid in enumerate((Z_MID, Y_MID)):
        row = v - ((gz, gy)[i] - mid) * PPM
        delta = regions[1 - i] * PPM
        projections.append(
            dict(centre=[u + x * PPM, v - ((z, y)[i] - mid) * PPM], aperture=[u, row - delta, row + delta])
        )
    return dict(
        seed=SEED,
        wind="B",
        command_index=final,
        command_s=times[final][0],
        exposure_s=times[final][1],
        landing=list(plan.landing),
        landing_s=plan.time,
        aperture_centre=[gy, gz],
        crossing_s=t,
        image_size=[WIDTH, HEIGHT],
        projections=projections,
        ball_radius_px=R * PPM,
        hit_registered_s=hit["time"],
        trailing_edge_clear_s=passage["time"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--captures", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    text = json.dumps(measure(args.captures), indent=2, allow_nan=False) + "\n"
    if args.check:
        if text.encode() != PLAN.read_bytes():
            raise ValueError("Plan mismatch")
    else:
        PLAN.write_text(text)
    print("Verified first return. Forecast locked at t=0.520 s.")
