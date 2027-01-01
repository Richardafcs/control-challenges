"""Post-study checks for delayed image estimates and A/B command divergence.

Run this only for the published paired layouts. Privileged coordinates are
collected in the observer AFTER step and never supplied to a policy.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from statistics import median

import numpy as np

from study import load, write_data

from .player import Player
from .run import simulate
from .scene import Case
from .spec import CONTROL_HZ, GOAL
from .study import TARGET, digest, records, summary


def distance(positions, truth):
    v = np.asarray(positions)
    valid = np.isfinite(v).all(axis=1)
    errors = np.linalg.norm(v[valid] - np.asarray(truth)[valid], axis=1) * 1000
    return {
        "n": int(valid.sum()),
        "median_mm": round(float(np.median(errors)), 4),
        "q95_mm": round(float(np.quantile(errors, 0.95)), 4),
    }


class Trace(Player):
    def __init__(self):
        super().__init__()
        self.commands = []
        self.frames = []
        self.timestamps = []

    def step(self, view):
        # Only retain digests. This subclass performs no extra control.
        self.frames.append(sha256(view.images).digest())
        self.timestamps.append(view.stamp)
        out = super().step(view)
        self.commands.append(np.array(out, copy=True))
        return out


def inspect(row):
    raw = []
    estimates = []
    truth = []
    t = Trace()

    def after(now, plant, ctrl, view, scene):
        raw.append((*plant.p, *scene.gate(now)))
        truth.append(raw[round(view.stamp * CONTROL_HZ)])
        estimates.append((*(ctrl.ball or [np.nan] * 3), *(ctrl.gate or [np.nan] * 2)))

    case = Case(row["seed"], row["mode"], row["flip"])
    events = []
    observed = simulate(case, lambda: t, observe=after, log=events)
    if observed != {k: v for k, v in row.items() if k != "control"}:
        raise ValueError(f"Reference score changed {case}")
    gust = next((a["time"] for a in events if a["kind"] == "wind"), None)
    truth, estimates = np.array(truth), np.array(estimates)
    return (
        t,
        gust,
        {
            "frames": len(raw),
            "ball": distance(estimates[:, :3], truth[:, :3]),
            "window": distance(estimates[:, 3:], truth[:, 3:]),
        },
    )


def pair(job):
    x, y = job
    a, g, ea = inspect(x)
    b, g2, eb = inspect(y)
    if g != g2:
        raise ValueError("Wind onset changed")
    first_frame = next((i for i, (u, v) in enumerate(zip(a.frames, b.frames)) if u != v), None)
    n = min(len(a.commands), len(b.commands))
    diff = np.flatnonzero(np.any(np.array(a.commands[:n]) != np.array(b.commands[:n]), axis=(1, 2)))
    first_action = int(diff[0]) if len(diff) else None
    if first_frame is not None and (g is None or a.timestamps[first_frame] <= g):
        raise ValueError("Image changed without a post-wind observation")
    if first_action is not None and (first_frame is None or first_frame > first_action):
        raise ValueError("Command changed before usable visual evidence")

    def delay(tick):
        return round(1000 * (tick / CONTROL_HZ - g)) if tick is not None else None

    return {
        "mode": x["mode"],
        "seed": x["seed"],
        "A": ea,
        "B": eb,
        "gust_s": g,
        "frame_ms": delay(first_frame),
        "action_ms": delay(first_action),
    }


def report(rows):
    results = []
    for mode, subset in groupby(rows, lambda r: r["mode"]):
        data = list(subset)
        sides = [r[k] for r in data for k in ("A", "B")]
        actions = [r["action_ms"] for r in data if r["action_ms"] is not None]
        first = [r["frame_ms"] for r in data if r["frame_ms"] is not None]
        result = {
            "mode": mode,
            "pairs": len(data),
            "ticks": sum(a["frames"] for a in sides),
            "with_gust": sum(r["gust_s"] is not None for r in data),
            "with_image_change": len(first),
            "with_command_change": len(actions),
            "median_first_frame_ms": median(first),
            "median_first_command_ms": median(actions),
            "too_early": sum(
                r["action_ms"] is not None and (r["frame_ms"] is None or r["action_ms"] < r["frame_ms"])
                for r in data
            ),
        }
        for name in ("ball", "window"):
            observed = sum(a[name]["n"] for a in sides)
            result[name] = {
                "frames": observed,
                "coverage": round(observed / result["ticks"], 6),
                "typical_median_mm": round(median(a[name]["median_mm"] for a in sides), 4),
                "typical_q95_mm": round(median(a[name]["q95_mm"] for a in sides), 4),
            }
        results.append(result)
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--out", type=Path, default=TARGET / "vision.json")
    p.add_argument(
        "--verify", action="store_true", help="check an existing result by rerunning the study players"
    )
    a = p.parse_args()
    if a.out.exists() and not a.verify:
        raise FileExistsError("Use --verify for existing data")
    if summary(TARGET) != load(TARGET / "summary.json"):
        raise ValueError("Base study mismatch")
    inputs = [
        [r for r in rows if r["control"] == "player" and r["goal"] == GOAL]
        for job, rows in records(TARGET)
    ]
    data = []
    with ProcessPoolExecutor(a.jobs) as pool:
        for i, row in enumerate(pool.map(pair, inputs), 1):
            data.append(row)
            if i % 64 == 0:
                print(f"{i}/{len(inputs)}", flush=True)
    out = {
        "audit_sha256": digest(Path(__file__)),
        "trial_sha256": digest(TARGET / "trials.jsonl"),
        "groups": report(data),
        "observations": data,
    }
    if a.verify:
        if load(a.out) != out:
            raise ValueError("Audit rerun did not match")
    else:
        a.out.parent.mkdir(exist_ok=True, parents=True)
        write_data(a.out, out)
    print(json.dumps(out["groups"], ensure_ascii=False))


if __name__ == "__main__":
    main()
