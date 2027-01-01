"""Record actual observations and poses. Write one independent offline rally player."""

import argparse
import base64
import json
import subprocess
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rally import endurance
from rally.camera import BACK
from rally.player import FixedPeriod, Player, Strike
from rally.run import simulate
from rally.scene import Case, draw
from rally.spec import (
    CONTROL_HZ,
    FACE,
    GATE_HALF,
    HEIGHT,
    PPM,
    THICK,
    WIDTH,
    Y_MID,
    Z_MID,
    R,
)
from rally.study import TARGET, Playback, Recorded, records, summary
from study import load
from viewer.export import SCALE, geoms

# Group the two added gimbal bodies after the 18 original PiPER bodies.
ORDER = [*range(1, 10), *range(11, 20), 10, 20, 21]
REMAP = {v: i for i, v in enumerate([0] + ORDER)}
WORK = ROOT / "work"


def encoded(data):
    return base64.b64encode(data).decode("ascii")


def compress(img):
    """Pack runs differing from the background, not an estimate of the scene.

    Each independent record is six bytes. A little-endian uint16 gives the
    first pixel, followed by a byte length and the three original channels.
    """
    image = img.reshape(-1, 3)
    where = np.flatnonzero(np.any(image != BACK.reshape(-1, 3), axis=1)).astype("<u2")
    if len(where) == 0:
        return ""
    colors = image[where]
    starts = np.r_[
        0, 1 + np.flatnonzero((np.diff(where) != 1) | np.any(colors[1:] != colors[:-1], axis=1))
    ]
    lengths = np.diff(np.r_[starts, len(where)])
    if np.max(lengths) > 255:
        starts = np.union1d(starts, np.arange(0, len(where), 255))
        lengths = np.diff(np.r_[starts, len(where)])
    rows = np.empty((len(starts), 6), dtype=np.uint8)
    rows[:, :2] = where[starts].view(np.uint8).reshape(-1, 2)
    rows[:, 2] = lengths
    rows[:, 3:] = colors[starts]
    return encoded(rows.tobytes())


def decode(text):
    rows = np.frombuffer(base64.b64decode(text), dtype=np.uint8).reshape(-1, 6)
    result = BACK.copy()
    if len(rows):
        heads = rows[:, 0].astype(int) + 256 * rows[:, 1].astype(int)
        lengths = rows[:, 2]
        starts = np.cumsum(lengths, dtype=int) - lengths
        pos = np.repeat(heads - starts, lengths) + np.arange(sum(map(int, lengths)))
        result.reshape(-1, 3)[pos] = np.repeat(rows[:, 3:], lengths, axis=0)
    return result


def compact(vec):
    return None if vec is None else [round(float(f), 5) for f in vec]


def capture(case, cls, title, note, reference=None):
    stream = bytearray()
    series = []
    events = []
    count = 0
    plant = None
    scene = draw(case)
    drawables = []

    def record_pose(d):
        nonlocal count
        mat = np.column_stack((d.xpos[ORDER], d.xquat[ORDER]))
        if np.abs(mat).max() > 1.0001:
            raise ValueError("Pose outside encoding range")
        stream.extend(np.rint(mat * SCALE).astype("<i2").tobytes())
        count += 1

    def observe(t, robot, ctrl, view, scene):
        nonlocal plant
        if plant is None:
            plant = robot
            for g in geoms(robot.m):
                if g["name"] in ("L7", "L8", "R7", "R8", "footL", "footR", "Lstem", "Rstem"):
                    drawables.append({**g, "body": REMAP[g["body"]]})
            assert [(robot.m.body(i).name) for i in ORDER[-3:]] == ["Lface", "Rface", "ball"]
        record_pose(robot.d)
        inputs = list(map(compress, view.images))
        for raw, code in zip(view.images, inputs, strict=True):
            if not np.array_equal(raw, decode(code)):
                raise ValueError("Frame encoding mismatch")
        tracker = ctrl if isinstance(ctrl, Player) else None
        plan = getattr(tracker, "plan", None)
        # Never send future ball positions to the predictor. Orange point
        # and blue ring are the measurement and current plan at this instant.
        series.append(
            {
                "stamp": view.stamp,
                "rgb": inputs,
                "ball": compact(getattr(tracker, "ball", None)),
                "observed": compact(getattr(tracker, "gate", None)),
                "intent": None
                if not isinstance(plan, Strike)
                else compact((plan.side, plan.time, *plan.landing, plan.lift, *plan.crossing)),
                "window": compact(scene.gate(t)),
                "p": compact(robot.p),
            }
        )

    score = simulate(case, cls, observe=observe, log=events)
    if reference is not None and score != {k: v for k, v in reference.items() if k != "control"}:
        raise ValueError(f"Record mismatch for {case}")
    if score["seconds"] > (count - 1) / CONTROL_HZ + 1e-8:
        mj.mj_fwdPosition(plant.m, plant.d)
        record_pose(plant.d)
    return {
        "title": title,
        "note": note,
        "score": score,
        "count": count,
        "task": "rally",
        "geoms": drawables,
        "stations": [],
        "bodies": len(ORDER),
        "frames": encoded(stream),
        "series": series,
        "end": compact((*plant.p, *scene.gate(score["seconds"]))),
        "window": scene.window,
        "events": events,
    }


def package(clips):
    return {
        "clips": clips,
        "scale": SCALE,
        "rate": CONTROL_HZ,
        "r": R,
        "pad": FACE,
        "thick": THICK,
        "slab": GATE_HALF,
        "eye": {
            "codec": "rgb-spans-v1",
            "width": WIDTH,
            "height": HEIGHT,
            "ppm": PPM,
            "ymid": Y_MID,
            "zmid": Z_MID,
            "base": encoded(BACK.tobytes()),
        },
    }


def preset():
    if summary(TARGET) != load(TARGET / "summary.json"):
        raise ValueError("Verify the study first")
    allrows = [r for _, rows in records(TARGET) for r in rows]

    def first(mode, goal, predicate):
        keep = [
            r for r in allrows if r["mode"] == mode and r["goal"] == goal and r["control"] == "player"
        ]
        return next(
            (r["seed"] for r, s in zip(keep[::2], keep[1::2]) if predicate(r, s)), keep[0]["seed"]
        )

    def get(seed, control, flip, goal=8):
        return next(
            r
            for r in allrows
            if r["seed"] == seed and r["control"] == control and r["flip"] == flip and r["goal"] == goal
        )

    long = first("stress", 24, lambda a, b: a["passed"] and b["passed"])
    phase = first(
        "shift", 8, lambda a, b: a["passed"] and not get(a["seed"], "fixed_period", False)["passed"]
    )
    miss = first("shift", 8, lambda a, b: not a["passed"] or not b["passed"])
    flip = get(miss, "player", False)["passed"]
    clips = []

    def add(seed, which, f, title, note, actor=Player, goal=8):
        row = get(seed, which, f, goal)
        clips.append(capture(Case(seed, row["mode"], f, goal), actor, title, note, row))

    add(
        long,
        "player",
        False,
        "长回合 · 24 次",
        "每次球完全离开窗口，都会遇到一阵新风。两拍轮流回击，接球方必须再次打出有效球。",
        goal=24,
    )
    add(
        long,
        "player",
        False,
        "压力 A · 追球",
        "和长回合相同的开局。切到 B，第一次穿窗以后的每次风向都会反转。",
    )
    add(
        long,
        "player",
        True,
        "压力 B · 反向风",
        "与 A 只有风向相反。看第二次击球前，落点标记怎样跟着球路移动。",
    )
    tape = Recorded()
    simulate(Case(long, "stress"), lambda: tape)
    add(
        long,
        "transfer",
        True,
        "压力 B · 复播 A 的指令",
        "照搬 A 局的全部指令。可看到相机信号，但这组对照完全不读图。",
        lambda: Playback(tape.tape),
    )
    add(
        phase,
        "player",
        False,
        "变频 · 在线估计",
        "窗口偏离常用节奏。机器人从窗边标记的位置变化推断新的振动频率。",
    )
    add(
        phase,
        "fixed_period",
        False,
        "变频 · 固定节奏",
        "同一局面，仍追球并估计窗口相位和振幅，外推时只用标称频率。",
        FixedPeriod,
    )
    add(
        miss,
        "player",
        flip,
        "变频 · 检查失误",
        "同一扇窗换成 B 局风向，在线估计也没能过关。这一对按失败统计。",
    )
    # Include both winds of the very first stress draw, regardless of outcome.
    if endurance.summary(endurance.TARGET) != load(endurance.TARGET / "summary.json"):
        raise ValueError("Endurance summary changed")
    archive = endurance.read(endurance.TARGET)
    try:
        for twin in ("A", "B"):
            case, row = next(archive)
            rec = capture(
                case,
                Player,
                f"64 次挑战 · {twin} 局",
                "独立压力组的第一对。完整播放从发球到最后一次回击。可切换同一时刻核对反向风。",
                {k: v for k, v in row.items() if k != "return_s"},
            )
            if row["return_s"] != [e["time"] for e in rec["events"] if e["kind"] == "hit"][1:]:
                raise ValueError("Long clip diverged from recorded return times")
            clips.append(rec)
    finally:
        archive.close()
    return clips


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "media/window-rally.html")
    a = p.parse_args()
    WORK.mkdir(exist_ok=True)
    clips = preset()
    out = a.out
    out = out.resolve()
    out.parent.mkdir(exist_ok=True, parents=True)
    if out.suffix.lower() != ".html":
        p.error("Output should be HTML")
    file = WORK / "rally-data.json"
    file.write_text(
        json.dumps(package(clips), separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    )
    print("Captured", len(clips), "clips and", sum(len(c["series"]) for c in clips), "view pairs.")
    subprocess.run(
        ["node", str(ROOT / "viewer/build-lab.cjs"), "rally", str(file), str(out)], check=True
    )


if __name__ == "__main__":
    main()
