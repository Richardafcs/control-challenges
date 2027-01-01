"""Record counterpart replays and 500 Hz end-stop clearances.

The physics observer below is local to the exporter. It never supplies a
distance or a trigger to the controller. Every recorded score is compared
with the frozen line produced without instrumentation.
"""

import argparse
import json
import subprocess
import sys
from math import cos, sin, sqrt
from pathlib import Path
from unittest.mock import patch

import mujoco as mj

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import reserve
import run
from adaptive import AdaptiveBrake
from braking import BrakingPolicy
from guard import Guard
from reserve import ExtraReserve
from scenes import Test
from study import load
from validate_guard import generator
from viewer.export import SCALE, record

DATA = ROOT / "results"
OUT = DATA / "adaptive"
WORK = ROOT / "work"
STRATEGIES = {
    "adaptive": AdaptiveBrake,
    "guard": Guard,
    "braking": BrakingPolicy,
    "extra": ExtraReserve,
}


def separation(angle, x, y, z, ends, radius):
    """Sphere against oriented boxes, using the beam's local coordinates."""
    c, s = cos(angle), sin(angle)
    along = c * x - s * z
    high = s * x + c * z
    near = float("inf")
    for centre, half in ends:
        dx = max(0.0, abs(along - centre[0]) - half[0])
        dy = max(0.0, abs(y - centre[1]) - half[1])
        dz = max(0.0, abs(high - centre[2]) - half[2])
        near = min(near, sqrt(dx * dx + dy * dy + dz * dz) - radius)
    return near


class Clearance:
    def __init__(self):
        self.samples = []

    def __getattr__(self, key):
        return getattr(mj, key)

    def gap(self, d):
        tilt, x, y, z = d.qpos[16:20]
        return separation(tilt, x, y - self.y, z - self.z, self.ends, self.radius)

    def mj_fwdPosition(self, m, d):
        mj.mj_fwdPosition(m, d)
        if not self.samples:
            _, self.y, self.z = m.body("beam").pos
            self.orb = m.geom("orb").id
            self.radius = float(m.geom("orb").size[0])
            self.ids = [m.geom(f"end{i}").id for i in range(2)]
            self.ends = [(m.geom(i).pos.copy(), m.geom(i).size.copy()) for i in self.ids]
            self.samples.append(self.gap(d))
        # Cross-check the analytical sampler at all 100 Hz pose records.
        direct = min(mj.mj_geomDistance(m, d, self.orb, i, 1.0, None) for i in self.ids)
        if abs(direct - self.samples[-1]) > 1e-7:
            raise ValueError(f"Clearance mismatch {direct} / {self.samples[-1]}")

    def mj_step(self, m, d):
        mj.mj_step(m, d)
        self.samples.append(self.gap(d))


def take(row):
    audit = Clearance()
    tag = row["set"].split("/")[-1]
    with generator("shift" if tag.startswith("shift") else "normal"), patch.object(run, "mj", audit):
        rec = record({k: v for k, v in row.items() if k != "set"}, STRATEGIES[row["mode"]])
    series = audit.samples
    if len(series) != (rec["count"] - 1) * 5 + 1:
        raise ValueError("Wrong sample count")
    from_kick = round(row["kick_s"] * 500)
    minimum = min(range(from_kick, len(series)), key=series.__getitem__)
    rec["gap"] = [round(float(a * 1000), 4) for a in series]
    rec["nearest"] = round(minimum / 500, 3)
    rec["min_mm"] = round(float(series[minimum] * 1000), 4)
    return rec


def lines(file):
    with file.open() as handle:
        for line in handle:
            yield json.loads(line)


def find_examples():
    archive = {}
    for r in lines(DATA / "guard/trials.jsonl"):
        if r["stress"]:
            archive[r["seed"], r["flip"], r["mode"]] = r
    prior = [
        r
        for r in lines(DATA / "confirmation/trials.jsonl")
        if r["mode"] == "braking" and not r["passed"]
    ]
    assert len(prior) == 7
    old = {r["seed"] for r in prior}
    pairs = []
    current = OUT / "trials.jsonl"
    new = {}
    for r in lines(current):
        if r["stress"]:
            new[r["seed"], r["flip"], r["mode"]] = r
    for j, r in enumerate(prior):
        key = (r["seed"], r["flip"])
        pairs.append(
            (
                f"第 {j + 1} 局 · " + ("左端" if r["goal_mm"] < 0 else "右端"),
                archive[(*key, "braking")],
                new[(*key, "adaptive")],
            )
        )
    for r in archive.values():
        if r["passed"] or r["seed"] in old:
            continue
        extra = r["set"] == "legacy" and r["mode"] == "braking"
        previous = r["set"] == "stress" and r["mode"] == "guard"
        if not (extra or previous):
            continue
        key = (r["seed"], r["flip"], "adaptive")
        if key in new:
            label = "首轮遗留" if extra else "第三轮失误"
            pairs.append((label + " · " + str(r["seed"])[-6:], r, new[key]))

    if len(pairs) != 10:
        raise ValueError("Expected seven confirmation and three follow-up cases")
    for name, label in (
        ("stress", "新压力"),
        ("shift", "换传感器"),
        ("edge", "近端强推"),
        ("shift_edge", "叠加条件"),
    ):
        chosen = set()
        labels = {"end_stop": "撞挡", "early_drift": "提前漂移", "unstable": "未能稳住"}
        for miss in new.values():
            if miss["set"] != name or miss["mode"] != "adaptive" or miss["passed"]:
                continue
            if miss["reason"] in chosen:
                continue
            chosen.add(miss["reason"])
            title = label + " · " + labels.get(miss["reason"], "检查失误")
            pairs.append((title, new[miss["seed"], miss["flip"], "braking"], miss))
            if name == "stress" and miss["reason"] == "end_stop":
                # This is an exploratory replay of an already known failure.
                # It never enters the denominator of either study.
                case = Test("beam", miss["seed"], miss["flip"], True)
                result = run.simulate(case, controller=ExtraReserve)
                candidate = {"mode": "extra", "set": "diagnostic", **result}
                pairs.append(("同一局 · 再留 0.6 mm", miss, candidate))
    if reserve.summary(reserve.TARGET) != load(reserve.TARGET / "summary.json"):
        raise ValueError("Audit extra-reserve comparison first")
    # First changed examples of gain and drift, showing both sides of the tradeoff.
    outcomes = {}
    for (tag, _), rows in reserve.read(reserve.TARGET):
        old_ok, new_ok = all(a["passed"] for a in rows[:2]), all(b["passed"] for b in rows[2:])
        for a, b in zip(rows[:2], rows[2:], strict=True):
            if tag == "shift_edge" and not old_ok and new_ok and a["reason"] == "end_stop":
                outcomes.setdefault("补测 · 少一次撞挡", (a, b))
            if tag == "edge" and old_ok and b["reason"] == "early_drift":
                outcomes.setdefault("补测 · 多一次漂移", (a, b))
    for label, (a, b) in sorted(outcomes.items(), reverse=True):
        pairs.append((label, a, {**b, "set": "reserve/" + b["set"]}))
    return pairs


def build():
    clips = {}
    examples = []
    summary = []
    for j, (title, baseline, current) in enumerate(find_examples()):
        left, right = f"{j}a", f"{j}b"
        old, new = take(baseline), take(current)
        clips[left] = old
        clips[right] = new
        examples.append({"title": title, "keys": [left, right], "score": current})
        summary.append(
            {
                "set": current["set"],
                "seed": current["seed"],
                "flip": current["flip"],
                "kick_s": current["kick_s"],
                "dv_mm_s": current["nominal_dv_mm_s"],
                "from": baseline["mode"],
                "to": current["mode"],
                "initial": baseline["reason"],
                "collision_s": baseline["events"].get("end_stop"),
                "final": current["reason"],
                "nearest_s": new["nearest"],
                "gap_mm": new["min_mm"],
                "recovered_s": current["settled_s"],
            }
        )
    return {
        "data": {"clips": clips, "examples": examples, "rate": 100, "scale": SCALE},
        "summary": summary,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify", action="store_true")
    a = p.parse_args()
    from validate_adaptive import summary

    if summary(OUT) != load(OUT / "summary.json"):
        raise ValueError("Audit experiment first")
    bundle = build()
    where = OUT / "clearance.json"
    if a.verify:
        if bundle["summary"] != load(where):
            raise ValueError("Clearance rerun mismatch")
        print("Matched all recorded scores, events and 500 Hz closest approaches")
        return
    where.write_text(json.dumps(bundle["summary"], indent=2, ensure_ascii=False) + "\n")
    WORK.mkdir(exist_ok=True)
    target = ROOT / "media/guard.html"
    target.parent.mkdir(exist_ok=True)
    inputs = WORK / "guard-data.json"
    inputs.write_text(
        json.dumps(bundle["data"], ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    )
    subprocess.run(
        ["node", str(ROOT / "viewer/build-lab.cjs"), "guard", str(inputs), str(target)], check=True
    )


if __name__ == "__main__":
    main()
