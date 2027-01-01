"""Shoot both winds of the example only. Does not draw any test layouts."""

import argparse
from pathlib import Path
from unittest.mock import patch
import json

import numpy as np

from rally import aim, run
from rally.scene import Case, draw
from rally.spec import H, R, THICK, FACE
from rally.study import Recorded, Playback
from viewer.switches import SEED, START, experiment

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "one-shot"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def event(log, kind, n):
    return next((e for e in log if e["kind"] == kind and e.get("index") == n), None)


def perform(case, tape):
    trace = []
    events = []
    scene = draw(case)
    cells = []
    sensors = []
    times = []

    class Negative(run.Plant):
        def begin(self):
            super().begin()
            face = self.face[0]
            pos = np.column_stack((self.d.xpos, self.d.xquat))
            t = len(trace) * H
            trace.append(pos)
            cells.append([t, *self.p, *self.d.xpos[face], *self.d.xmat[face], *scene.gate(t)])

    def read(t, plant, subject, view, world):
        times.append([t, view.stamp])
        sensors.append(view.images.copy())

    with patch.object(run, "Plant", Negative):
        score = run.simulate(case, lambda: Playback(tape), log=events, observe=read)
    # No silent change to an event when the camera is attached.
    original = []
    bare = run.simulate(case, lambda: Playback(tape), log=original)
    check(bare == score and events == original, "Observation affected the simulation")
    hit = event(events, "hit", 2)
    last = event(events, "clear", 2) or events[-1]
    passed = last["kind"] == "clear"
    check(hit["side"] == 0 and (passed or last["reason"] == "window"), "Unexpected example")
    k = round(hit["time"] / H) - 1
    n = round(last["time"] / H) + 1
    poses = np.array(trace[:n])
    a = np.array(cells[:n])
    check(len(poses) == len(a) == n, "Frame count")
    check(np.array_equal(poses[:, -1, :3], a[:, 1:4]), "Ball pose")
    check(np.array_equal(a[-1, 1:4], last["ball"]), "Overran the check")
    f = a[k]
    normal = f[7:16].reshape(3, 3)[:, 2]
    offset = f[1:4] - f[4:7]
    radial = np.linalg.norm(offset - normal * (offset @ normal))
    check(abs(radial - hit["radial"]) < 1e-12 and radial < FACE, "Radial distance")
    check(abs(offset @ normal - R - THICK - hit["gap"]) < 1e-12, "Contact plane")
    summary = dict(
        impulse=k * H,
        hit=hit["time"],
        cutoff=last["time"],
        clear=passed,
        radial=hit["radial"],
        bound=last.get("margin"),
        normal=normal.tolist(),
    )
    m = 1 + int(last["time"] * 100 + 0.0001)
    return summary, dict(pose=poses, state=a, sensors=np.array(sensors[:m]), clocks=np.array(times[:m]))


def build(dest):
    existing, interactive = experiment()
    cases = [Case(SEED, "stress", flip, 2) for flip in (False, True)]
    subjects = [Recorded(), Recorded()]
    originals = [aim.observe(c, p, "player") for c, p in zip(cases, subjects)]
    tapes = [np.stack(p.tape) for p in subjects]
    pilot = aim.layout(SEED)
    data = {}
    meta = {}
    for i, case in enumerate(cases):
        ref, serve, _ = originals[i]
        check(serve["side"] == 1, "Wrong serving side")
        for name in aim.LABELS:
            key = ("b" if i else "a") + "_" + name
            tape = (
                tapes[i]
                if name == "player"
                else aim.substitute(tapes[1 - i], tapes[i], 0, aim.CHANNELS[name], ref["hit_ms"])
            )
            row, arrays = perform(case, tape)
            saved = next(r for r in pilot if r["condition"] == name and r["flip"] == case.flip)
            check(
                saved["clear_ms"] == (round(row["cutoff"] * 1000) if row["clear"] else None), "Clear label"
            )
            check(abs(saved["radial_mm"] - row["radial"] * 1000) < 1.0e-9, "Distance label")
            if i == 1:
                state = arrays["state"][round(START / H) :, 1:]
                check(
                    np.array_equal(state.round(8), interactive["frames"][name]),
                    "Interactive mismatch: " + key,
                )
                check(row["cutoff"] == existing["return"][name]["outcome_s"], "Clock")
            data.update({key + "_" + k: v for k, v in arrays.items()})
            meta[key] = row
            print(
                f"{key:8} impulse {row['impulse']:.3f}  radial {row['radial'] * 1000:5.2f} mm "
                f"  end {row['cutoff']:.3f}  clear {row['clear']}"
            )
    for wind in ("a", "b"):
        for key in aim.LABELS:
            name = wind + "_" + key
            until = round(min(meta[name]["impulse"], meta[wind + "_old"]["impulse"]) / H) + 1
            check(
                np.array_equal(data[name + "_state"][:until, 1:4], data[wind + "_old_state"][:until, 1:4]),
                "Incoming paths",
            )
    m = meta["b_move"]["normal"]
    t = meta["b_tilt"]["normal"]
    angle = float(np.rad2deg(np.arccos(np.dot(m, t))))
    print(f"Angle between the two normals in B: {angle:.4f}°")
    if dest:
        dest.mkdir(exist_ok=True, parents=True)
        np.savez_compressed(dest / "shots.npz", **data)
        (dest / "shots.json").write_text(json.dumps(meta, indent=2, allow_nan=False) + "\n")
    return data, meta


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="Save checked motion negatives here, otherwise just verify.")
    build(p.parse_args().out)
