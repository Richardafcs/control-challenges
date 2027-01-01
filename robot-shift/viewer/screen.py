"""Build the self-contained HTML around the relative film, sound and study files.

Subtitle text, light cues and a tiny fictional encore are embedded for
playback directly from an unpacked folder without a local server or fetch.
"""

import argparse
import json
import re
from pathlib import Path

from cinema.echo import SIDES, cues, times

from .knock import embedded

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("screen.in")
TIMING = re.compile(r"(\d\d:\d\d:\d\d,\d\d\d) --> (\d\d:\d\d:\d\d,\d\d\d)")


def seconds(stamp):
    h, m, s, ms = map(int, re.split("[:,]", stamp))
    if m >= 60 or s >= 60:
        raise ValueError(stamp)
    return h * 3600 + m * 60 + s + ms / 1000


def read_srt(filename):
    data = []
    for i, block in enumerate(filename.read_text(encoding="utf-8").strip().split("\n\n"), 1):
        n, timing, caption = block.split("\n", maxsplit=2)
        match = TIMING.fullmatch(timing)
        if n != str(i) or match is None or not caption.strip():
            raise ValueError(f"Malformed cue {i} in {filename}")
        a, b = map(seconds, match.groups())
        if not 0 <= a < b <= 2530 / 24 or (data and a < data[-1][1]):
            raise ValueError(f"Overlapping or out-of-range cue {i}")
        data.append([a, b, caption])
    if len(data) != 43:
        raise ValueError(f"Incomplete captions in {filename}")
    return data


def encoded(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def page(bundle):
    cc = {
        k: read_srt(ROOT / "media" / f"borrowed-light.{code}.srt")
        for k, code in [("zh-CN", "zh"), ("en", "en")]
    }
    if [q[:2] for q in cc["en"]] != [q[:2] for q in cc["zh-CN"]]:
        raise ValueError("Caption clocks changed")
    # The two passages have different sources but the same irregular metre.
    strikes = [[round(x, 3) for x in row] for row in times()]
    for row in strikes:
        timed = [(a, b) for a, b, _ in cc["en"] if a == row[0] and row[-1] < b]
        if len(row) != len(SIDES) or len(timed) != 1:
            raise ValueError("Five-beat caption must open on the first note and hold the last")
    paths = {
        "R": "robot-shift/" if bundle else "",
        "HALL": "lab.html#tasks" if bundle else "#foyer",
        "LAB": (
            '<a href="lab.html">全部任务和演示 ↗</a>'
            if bundle
            else '<a href="media/replay.html">前三项双臂任务 ↗</a>'
        ),
        "CAPTIONS": encoded(cc),
        "CUES": encoded(cues()),
        "RHYTHM": encoded([strikes, SIDES]),
        "ENCORE": embedded(),
    }
    html = TEMPLATE.read_text(encoding="utf-8")
    for key, value in paths.items():
        html = html.replace("@@" + key + "@@", value)
    if "@@" in html:
        raise ValueError("Unresolved screening page token")
    return html.encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, help="Also generate the top-level anthology page")
    parser.add_argument("--check", action="store_true", help="Verify existing files without writing")
    args = parser.parse_args()
    jobs = [(ROOT, False)]
    if args.bundle:
        if not (args.bundle / "lab.html").is_file():
            parser.error("Expected the anthology with lab.html")
        jobs.append((args.bundle, True))
    for directory, bundle in jobs:
        path = directory / "index.html"
        src = page(bundle)
        if args.check:
            if path.read_bytes() != src:
                raise ValueError(
                    f"{path} does not match the template, captions, listening cues and encore"
                )
        else:
            path.write_bytes(src)
        print(f"{path} OK ({len(src)} bytes, Chinese and English)")


if __name__ == "__main__":
    main()
