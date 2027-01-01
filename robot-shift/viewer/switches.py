"""Post hoc intervention on the film's first return, under the same gust.

Swap *requested velocity channels*, never measured paddle poses.  The study
ends at the next window.  This is a one-serve diagnostic, not a controller or
a new estimate of generalisation.
"""

import argparse
from dataclasses import asdict
from pathlib import Path
import json
from unittest.mock import patch

import numpy as np

from rally import run
from rally.scene import Case, draw
from rally.spec import DT, FACE, THICK, H, R, GATE_HALF
from rally.study import Playback, Recorded

ROOT = Path(__file__).resolve().parents[1]
SEED = 8300406382957
A = Case(SEED, "stress", False, 8)
B = Case(SEED, "stress", True, 8)
FIELDS = {"old": (), "move": (1,), "tilt": (4,), "both": (1, 4)}
START = 0.410
CHANGE = 0.450
LOCK = 0.600
PAGE = ROOT / "media" / "one-return.html"
NOTE = ROOT / "docs" / "one-return.json"


def recorded(case):
    user = Recorded()
    events = []
    score = run.simulate(case, lambda: user, log=events)
    return np.stack(user.tape), events, score


def clip(tape, expected=None):
    # Copy each body transform after kinematics and before the contact step.
    states = []
    events = []
    scene = draw(B)

    class Witness(run.Plant):
        def begin(self):
            super().begin()
            t = round(len(states) * H, 5)
            if t <= 1:
                face = self.face[0]
                state = [*self.p, *self.d.xpos[face], *self.d.xmat[face], *scene.gate(t)]
                states.append((t, state))

    with patch.object(run, "Plant", Witness):
        result = run.simulate(B, lambda: Playback(tape), log=events)
    check = []
    uninstrumented = run.simulate(B, lambda: Playback(tape), log=check)
    if events != check or result != uninstrumented:
        raise ValueError("Observer influenced the experiment")
    if expected is not None and (events != expected[0] or result != expected[1]):
        raise ValueError("Recorded policy changed")
    hit = next(e for e in events if e["kind"] == "hit" and e["index"] == 2)
    if hit["side"] != 0 or abs(hit["time"] - LOCK) > DT:
        raise ValueError("Unexpected receiver")
    end = next(e for e in events if e["kind"] == "end" or e["kind"] == "clear" and e["index"] == 2)
    if end["kind"] == "end" and end["reason"] != "window":
        raise ValueError("Unrelated failure")
    k = round(hit["time"] / H) - 1
    y = np.asarray(states[k][1])
    n = y[6:15].reshape(3, 3)[:, 2]
    rel = y[:3] - y[3:6]
    radial = np.linalg.norm(rel - n * np.dot(rel, n))
    gap = np.dot(rel, n) - R - THICK
    if abs(gap - hit["gap"]) > 1e-11:
        raise ValueError("Wrong distance from the face")
    if abs(radial - hit["radial"]) > 1e-11 or not np.array_equal(n, hit["normal"]):
        raise ValueError("Wrong impulse instant")
    passed = end["kind"] == "clear"
    summary = {
        "pre_step_s": states[k][0],
        "hit_logged_s": hit["time"],
        "radial_mm": round(1000 * radial, 6),
        "normal_gap_mm": round(1000 * float(gap), 6),
        "normal": n.tolist(),
        "centre_mm": (y[3:6] * 1000).round(6).tolist(),
        "incoming_m_s": hit["incoming"],
        "outgoing_m_s": hit["outgoing"],
        "outcome_s": end["time"],
        "cleared_second": passed,
        "bound_mm": round(end["margin"] * 1000, 6) if passed else result["gate_mm"],
    }
    frames = np.array([r for t, r in states if START <= t <= end["time"]])
    if len(frames) != 1 + round((end["time"] - START) / H):
        raise ValueError("Incomplete record")
    if not np.allclose(frames[-1, :3], end["ball"], rtol=0, atol=1e-12):
        raise ValueError("Wrong cut")
    return summary, frames


def experiment():
    a, _, _ = recorded(A)
    b, events, score = recorded(B)
    n0, n1 = round(CHANGE / DT), round(LOCK / DT)
    if not np.array_equal(a[:n0], b[:n0]) or np.array_equal(a[n0], b[n0]):
        raise ValueError("Clock moved")
    scores = {}
    traces = {}
    for name, axes in FIELDS.items():
        # All other commands are A's, including those after the first return.
        c = a.copy()
        c[n0:n1, 0, list(axes)] = b[n0:n1, 0, list(axes)]
        changed = np.argwhere(c != a)
        if len(changed) and not all(n0 <= k < n1 and arm == 0 and axis in axes for k, arm, axis in changed):
            raise ValueError("Bad splice")
        scores[name], traces[name] = clip(c)
    scores["player"], traces["player"] = clip(b, (events, score))
    # Same initial path up to, but not including, the impulse integration.
    ref = traces["old"]
    for name, arr in traces.items():
        k = round((scores[name]["pre_step_s"] - START) / H)
        if not np.array_equal(ref[: k + 1, :3], arr[: k + 1, :3]):
            raise ValueError("Incoming ball changed")
    report = {
        "case": asdict(B),
        "from_s": CHANGE,
        "until_exclusive_s": LOCK,
        "dt_s": DT,
        "axes": FIELDS,
        "return": scores,
    }
    pack = {
        "data": report,
        "start": START,
        "step": H,
        "face": FACE,
        "thick": THICK,
        "r": R,
        "slab": GATE_HALF,
        "half": draw(B).window,
        "wind": draw(B).jets[0],
        "windTime": next(e["time"] for e in events if e["kind"] == "wind"),
        "frames": {k: v.round(8).tolist() for k, v in traces.items()},
    }
    return report, pack


def export(check):
    report, pack = experiment()
    template = Path(__file__).with_name("switches.html").read_text()
    if template.count("%%PLAY%%") != 1:
        raise ValueError("Missing data block")
    page = template.replace("%%PLAY%%", json.dumps(pack, separators=(",", ":")))
    for path, data in ((NOTE, json.dumps(report, indent=2) + "\n"), (PAGE, page)):
        if check:
            if path.read_text(encoding="utf-8") != data:
                raise ValueError(path)
            print("Verified", path.name)
        else:
            path.write_text(data, encoding="utf-8")
            print("Wrote", path.name)
    for key, row in report["return"].items():
        print(key, row["radial_mm"], row["cleared_second"], row["outcome_s"], row["bound_mm"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    export(parser.parse_args().check)
