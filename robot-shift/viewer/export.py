"""Record 100 Hz physical poses and readouts of cases from the released study."""

import base64
import json
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from braking import BrakingPolicy, Policy
from run import simulate
from scenes import DOORHEIGHT, TASKS
from scenes import Test as Case
from study import load, summarize

FOLDER = ROOT / "results"
SCALE = 32000


def geoms(model):
    objects = []
    for i in range(model.ngeom):
        g = model.geom(i)
        if "link" in g.name:
            continue
        objects.append(
            {
                "name": g.name,
                "body": int(g.bodyid[0]),
                "kind": mj.mjtGeom(g.type[0]).name.removeprefix("mjGEOM_").lower(),
                "pos": g.pos.tolist(),
                "size": g.size.tolist(),
                "quat": g.quat.tolist(),
            }
        )
    return objects


def record(row, controller=None):
    case = Case(row["task"], row["seed"], row["flip"], row["stress"])
    rec = {"task": case.task, "score": row}
    stream = bytearray()
    values = []
    stages = []

    def capture(k, layout, m, d, ctrl, read, hidden):
        if k == 0:
            rec.update(
                bodies=m.nbody - 1, geoms=geoms(m), stations=layout.stations, target=layout.target
            )
        pose = np.column_stack((d.xpos[1:], d.xquat[1:]))
        if np.abs(pose).max() > 1.00001:
            raise ValueError("pose overflow")
        stream.extend(np.rint(pose * SCALE).astype("<i2").tobytes())
        phase = str(getattr(ctrl, "phase", "custom"))
        if not stages or stages[-1][1] != phase:
            stages.append((k, phase))
        q = d.qpos
        if case.task == "weigh":
            v = [dict(read)["L"], dict(read)["R"], (q[18] - 0.023) * 1000, (q[25] - 0.023) * 1000]
        elif case.task == "gate":
            v = [
                read * 1000,
                (DOORHEIGHT - q[17]) * 1000,
                q[16] * 1000,
                (q[19] - layout.target[1]) * 1000,
            ]
        else:
            v = [
                (read - layout.target[0]) * 1000,
                (q[17] - layout.target[0]) * 1000,
                d.qvel[17] * 1000,
                np.degrees(q[16]),
            ]
        values.append([round(float(x), 3) for x in v])

    if controller is None:
        controller = BrakingPolicy if row["mode"] == "braking" else Policy
    score = simulate(case, masked=row["masked"], observe=capture, controller=controller)
    if score != {k: v for k, v in row.items() if k != "mode"}:
        raise ValueError(f"Replay verification failed for {case}")
    rec.update(
        frames=base64.b64encode(stream).decode(), count=len(values), series=values, phases=stages
    )
    assert len(values) == round(score["seconds"] * 100) + 1
    return rec


def label(task, level, flip, masked):
    return "/".join([task, level, "B" if flip else "A", "masked" if masked else "reference"])


def main():
    assert summarize(FOLDER) == load(FOLDER / "summary.json")
    plan = load(FOLDER / "plan.json")
    rows = {}
    for line in (FOLDER / "trials.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["mode"] != "permuted":
            rows[row["task"], row["stress"], row["seed"], row["flip"], row["masked"]] = row
    clips = {}
    for task in TASKS:
        seeds = plan["seeds"][task]
        samples = [("standard", False, seeds[0]), ("stress", True, seeds[0])]
        # Use the first reference failure in the pre-drawn order. Keep both of
        # its twins and both matched controls, even when they also fail.
        for stress in (False, True):
            first = next(
                (
                    s
                    for s in seeds
                    if not all(rows[task, stress, s, flip, False]["passed"] for flip in (False, True))
                ),
                None,
            )
            if first is not None and first != seeds[0]:
                samples.append(("fail" if stress else "regularfail", stress, first))
        # Include the remaining failure from development. Both controllers
        # hit the end-stop on one sign, so viewers can inspect the limit.
        if task == "beam" and 1256692231 in seeds:
            samples.append(("limit", True, 1256692231))
        for level, stress, seed in samples:
            for flip in (False, True):
                for masked in (False, True):
                    row = rows[task, stress, seed, flip, masked]
                    key = label(task, level, flip, masked)
                    clips[key] = record(row)
                    print(key, seed, row["reason"], row["seconds"])
                if task == "beam":
                    key = label(task, level, flip, False).replace("reference", "braking")
                    # Braking was developed after the first study. Independently
                    # rerun without the observer before recording its trajectory.
                    row = {
                        "mode": "braking",
                        **simulate(Case(task, seed, flip, stress), controller=BrakingPolicy),
                    }
                    clips[key] = record(row)
                    print(key, seed, row["reason"], row["seconds"])
    out = ROOT / "work/clips.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        json.dumps(
            {"rate": 100, "scale": SCALE, "clips": clips}, separators=(",", ":"), allow_nan=False
        )
    )
    print(f"Verified all {len(clips)} observed simulations.")


if __name__ == "__main__":
    main()
