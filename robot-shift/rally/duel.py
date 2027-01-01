"""Record two controllers on one launch, one wind and one camera-noise sequence.

Use --example to reproduce the release's chosen roll comparison. Original
captures and new captures use the same offline rendering code.
"""

import argparse
import base64
import gzip
from math import degrees
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from viewer.rally_export import capture

from .follow_study import OUT, POLICIES, records
from .replay import MARK, ROOT, write
from .scene import Case
from .spec import CONTROL_HZ

NAMES = {
    "player": "原策略",
    "serve": "调整发球",
    "roll": "修正侧倾",
    "follow": "两项调整",
}


def compare(case, before, after, archive=None):
    if before == after:
        raise ValueError("Choose two different controllers")
    if abs(case.seed) >= 2**53:
        raise ValueError("Use an exactly representable integer seed")
    clips, commands = [], []

    def record(key, tape):
        class Observed(POLICIES[key]):
            def step(self, view):
                command = super().step(view)
                tilt = None if self.plan is None else degrees(float(self.plan.target[4]))
                tape.append((np.array(command, copy=True), tilt))
                return command

        name = NAMES[key]
        info = "同一发球、风向与干扰。分屏中可切换两边的输入图像。橙点表示球路，蓝圈是接球预判。"
        clip = capture(case, Observed, name, info)
        if len(clip["series"]) != len(tape):
            raise ValueError("A recorded controller step is missing")
        for frame, (_, tilt) in zip(clip["series"], tape, strict=True):
            frame["tilt"] = None if tilt is None else round(tilt, 5)
        clip["duel"] = {"name": name, "key": key}
        if archive is not None:
            row = archive[key]
            score = clip["score"]
            times = [e["time"] for e in clip["events"] if e["kind"] == "hit"][1:]
            margins = [round(e["margin"] * 1000, 3) for e in clip["events"] if e["kind"] == "clear"]
            if score["reason"] == "window":
                margins.append(score["gate_mm"])
            if {**score, "control": key, "return_s": times, "window_mm": margins} != row:
                raise ValueError("The comparison differs from the new study")
        return clip

    for key in (before, after):
        tape = []
        clips.append(record(key, tape))
        commands.append(tape)
    left, right = clips
    change = next(
        (i for i, (a, b) in enumerate(zip(*commands)) if not np.array_equal(a[0], b[0])), None
    )
    marks = []
    if change is not None:
        t = change / CONTROL_HZ
        if any(left["series"][i]["rgb"] != right["series"][i]["rgb"] for i in range(change + 1)):
            raise ValueError("Observations diverged before any command changed")
        # Labels refer to the first controller's event times.
        gusts = [e for e in left["events"] if e["kind"] == "wind" and e["time"] < t]
        if gusts:
            marks.append(["上一阵风", gusts[-1]["time"]])
        marks.append(["指令首次不同", t])
        contact = next((e for e in left["events"] if e["kind"] == "hit" and e["time"] > t), None)
        if contact:
            marks.append(["随后触拍", contact["time"]])
        left["duel"]["start"] = t
    failed = [c["score"]["seconds"] for c in clips if not c["score"]["passed"]]
    end = min(c["score"]["seconds"] for c in clips)
    marks.append(["首次失误" if failed else "先完成", min(failed) if failed else end])
    left["duel"]["marks"] = marks
    return clips


def example():
    """First shift pair, then A before B, meeting the described illustrative criterion."""
    pairs = {}
    for (mode, seed, key, flip), row in records(OUT):
        if mode == "shift":
            pairs.setdefault(seed, {False: {}, True: {}})[flip][key] = row
    for index, (seed, twins) in enumerate(pairs.items(), 1):
        for flip in (False, True):
            chosen = twins[flip]
            old = chosen["player"]
            if (
                0 < old["completed"] < 64
                and old["reason"] == "window"
                and all(rows[k]["passed"] for rows in twins.values() for k in ("roll", "follow"))
            ):
                return index, Case(seed, "shift", flip, 64), chosen
    raise ValueError("No eligible example")


def unpack(path):
    """Compare uncompressed samples and the playback code across gzip versions."""
    prefix, marker, data = path.read_text(encoding="utf-8").partition(MARK)
    payload, close, suffix = data.partition("</script>")
    if not marker or not close:
        raise ValueError("Missing replay payload")
    return prefix, gzip.decompress(base64.b64decode(payload.strip(), validate=True)), suffix


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("seed", type=int, nargs="?")
    p.add_argument("--mode", choices=("standard", "stress", "shift"), default="shift")
    p.add_argument("--flip", action="store_true")
    p.add_argument("--goal", type=int, default=64)
    p.add_argument("--before", choices=tuple(POLICIES), default="player")
    p.add_argument("--after", choices=tuple(POLICIES), default="follow")
    p.add_argument("--example", action="store_true")
    p.add_argument("--out", type=Path)
    p.add_argument("--check", action="store_true", help="rebuild and compare an existing file")
    a = p.parse_args()
    if (a.seed is None) != a.example:
        p.error("Give a seed or --example")
    archive = None
    if a.example:
        number, case, archive = example()
        print("Archived shift pair", number, case)
        before, after = "player", "roll"
    else:
        case = Case(a.seed, a.mode, a.flip, a.goal)
        before, after = a.before, a.after
    if before == after:
        p.error("Choose two different controllers")
    wind = "AB"[case.flip]
    path = (
        a.out or Path("work") / f"duel-{case.seed}-{case.mode}-{wind}-{case.goal}-{before}-{after}.html"
    )
    if a.example and a.check and not a.out:
        path = ROOT / "media/late-roll.html"
    if path.suffix.lower() != ".html" or (path.exists() and not a.check):
        p.error("Choose a new HTML path")
    if a.check and not path.is_file():
        p.error("Choose an existing HTML path to verify")
    clips = compare(case, before, after, archive)
    for clip in clips:
        s = clip["score"]
        print(clip["duel"]["key"], s["reason"], s["completed"], "/", s["goal"])
    print("Comparison markers", clips[0]["duel"]["marks"])
    if a.check:
        with TemporaryDirectory() as tmp:
            test = Path(tmp) / "replay.html"
            write(clips, test)
            if unpack(test) != unpack(path):
                raise ValueError("Replay does not match the recomputed episode pair")
        print("Matched both flights, poses, RGB frames, markers and playback code in", path)
        return
    write(clips, path)
    print("Open", path)


if __name__ == "__main__":
    main()
