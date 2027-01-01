"""Produce the motion negatives for Robot Shift, using the frozen simulator.

Run this in its own process. Only the observer records arrays, on a separate
copy at each 2 ms boundary. There is no interpolation in these negatives.
"""

import argparse
import json
from pathlib import Path
from unittest.mock import patch

import mujoco as mj
import numpy as np

from rally import run
from rally.scene import Case, draw
from rally.spec import H
from rally.study import Playback, Recorded

ROOT = Path(__file__).resolve().parents[1]
SEED = 8300406382957
WORK = ROOT / "work/night"
TRIALS = ROOT / "results/rally/trials.jsonl"


def record(case, controller, label, folder):
    trace = []
    frames = []
    times = []
    commands = []
    events = []
    ball = []
    rig = None

    class Observed(run.Plant):
        def snapshot(self):
            trace.append(np.column_stack((self.d.xpos, self.d.xquat)))
            ball.append(np.stack((self.p, self.v)))

        def begin(self):
            super().begin()
            self.snapshot()

        def command(self, requested):
            commands.append(np.array(requested, copy=True))
            super().command(requested)

    def read(t, plant, user, view, scene):
        nonlocal rig
        rig = plant
        times.append((t, view.stamp))
        frames.append(view.images.copy())

    with patch.object(run, "Plant", Observed):
        score = run.simulate(case, lambda: controller, observe=read, log=events)
    refs = [
        r
        for r in map(json.loads, TRIALS.read_bytes().splitlines())
        if all(r[k] == v for k, v in {**vars(case), "control": label}.items())
    ]
    if refs != [dict(control=label, **score)]:
        raise ValueError(f"Run unavailable or changed. {case}/{label}")
    steps = round(score["seconds"] / H)
    if len(trace) == steps:
        mj.mj_fwdPosition(rig.m, rig.d)
        rig.snapshot()
    if len(trace) != steps + 1 or len(frames) != score["frames"]:
        raise ValueError("Expected an inclusive physics track plus one image pair per command")
    for e in events:
        k = round(e["time"] / H)
        if not np.allclose(trace[k][-1, :3], e["ball"], rtol=0, atol=1.0e-10):
            raise ValueError("Misaligned ball")
    scene = draw(case)
    data = {
        "poses": np.stack(trace),
        "kinematics": np.stack(ball),
        "time": np.arange(steps + 1) * H,
        "gates": np.array([scene.gate(k * H) for k in range(steps + 1)]),
        "eyes": np.stack(frames),
        "clocks": np.stack(times),
        "commands": np.stack(commands),
    }
    if folder is not None:
        name = "tape" if label == "transfer" else "b" if case.flip else "a"
        np.savez_compressed(folder / (name + ".npz"), **data)
        out = {
            "control": label,
            "score": score,
            "scene": vars(scene),
            "events": events,
            "bodies": [rig.m.body(i).name for i in range(rig.m.nbody)],
        }
        (folder / (name + ".json")).write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print(label, score)
    return data


def make(folder=None):
    source = Recorded()
    a = record(Case(SEED, "stress", False, 24), source, "player", folder)
    b = record(Case(SEED, "stress", True, 24), Recorded(), "player", folder)
    short = Recorded()
    run.simulate(Case(SEED, "stress", False, 8), lambda: short)
    if not np.array_equal(short.tape, source.tape[: len(short.tape)]):
        raise ValueError("Source commands diverge between goals")
    tape = record(Case(SEED, "stress", True, 8), Playback(short.tape), "transfer", folder)
    if not np.array_equal(tape["commands"], a["commands"][: len(tape["commands"])]):
        raise ValueError("Playback is no longer identical")
    for key in ("eyes", "commands"):
        changed = np.where((a[key][:81] != b[key][:81]).reshape(81, -1).any(1))[0]
        if changed[0] != 45:
            raise ValueError("The first decision point has changed")
    for k in ("poses", "gates", "kinematics"):
        if not np.array_equal(b[k][:226], tape[k][:226]):
            raise ValueError("The two B motions disagree before the first decision")
    print("A/B first change at 0.450 s. Recorded A commands match all 81 replay commands.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="Output directory. Omit to check without writing.")
    args = p.parse_args()
    if args.out:
        args.out.mkdir(exist_ok=True, parents=True)
    make(args.out)
