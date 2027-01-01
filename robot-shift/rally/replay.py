"""Run both winds with a local policy, then save an offline interactive comparison.

No Node.js is needed. Read the shared code from the released viewer, discard its
example scenes and inject fresh gzipped data. Do not touch the published file.
"""

import argparse
import base64
import gzip
import json
from pathlib import Path

import numpy as np

from viewer.rally_export import capture, package

from .run import policy_class
from .scene import Case
from .spec import GOAL
from .study import Playback

ROOT = Path(__file__).resolve().parents[1]
MARK = '<script id="payload" type="application/octet-stream">'


def record_pair(seed, mode, goal, policy, transfer):
    if abs(seed) > 2**53 - 1:
        raise ValueError("Keep seeds inside the JavaScript exact-integer range")
    cls = policy_class(policy)
    tapes = [[], []]
    clips = []
    cases = [Case(seed, mode, flip, goal) for flip in (False, True)]

    def instrument(tape):
        class Recorded(cls):
            def step(self, view):
                command = super().step(view)
                tape.append(np.array(command, copy=True))
                return command

        return Recorded

    for i, case in enumerate(cases):
        label = "AB"[i]
        note = f"{policy} 在 {label} 局的实际控制。两局首次穿窗后的每次扰动方向相反。"
        clips.append(
            capture(case, instrument(tapes[i]) if transfer else cls, f"{label} · 当前策略", note)
        )
    if transfer:
        for i, case in enumerate(cases):
            dest, src = "AB"[i], "BA"[i]
            tape = tapes[1 - i]
            clips.append(
                capture(
                    case,
                    lambda tape=tape: Playback(tape),
                    f"{dest} · 复播 {src} 的指令",
                    f"在 {dest} 局执行 {src} 的原始指令，不看图。用完 {len(tape)} 帧指令后请求零速度。",
                )
            )
    return clips


def write(clips, path):
    template = (ROOT / "media/window-rally.html").read_text(encoding="utf-8")
    before, marker, tail = template.partition(MARK)
    _, close, after = tail.partition("</script>")
    if not marker or not close:
        raise ValueError("Cannot find the payload in media/window-rally.html")
    data = package(clips)
    data["meshes"] = json.loads((ROOT / "viewer/meshes.json").read_bytes())
    raw = json.dumps(data, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
    packed = base64.b64encode(gzip.compress(raw, 5, mtime=0)).decode("ascii")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        f.write(before + marker + packed + close + after)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("seed", type=int)
    p.add_argument("--mode", choices=("standard", "stress", "shift"), default="stress")
    p.add_argument("--goal", type=int, default=GOAL)
    p.add_argument("--policy", default="rally.player:Player", help="module:Class with step(view)")
    p.add_argument(
        "--transfer", action="store_true", help="also replay each side's requests on the other"
    )
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    out = a.out or Path("work") / f"rally-{a.seed}-{a.mode}-{a.goal}.html"
    if out.suffix.lower() != ".html" or out.exists():
        p.error("Choose an unused HTML path")
    clips = record_pair(a.seed, a.mode, a.goal, a.policy, a.transfer)
    for rec in clips:
        s = rec["score"]
        print(rec["title"], s["reason"], f"{s['completed']}/{s['goal']}")
    write(clips, out)
    print("Open", out)


if __name__ == "__main__":
    main()
