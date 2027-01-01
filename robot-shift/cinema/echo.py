"""Prepare a listening pair from the two unretimed passages in the finished mix."""

import argparse
import json
from pathlib import Path
import subprocess

from .edit import moment

# The rally and the staged switch performance have separate clocks.
# These are source times in seconds, never points picked by ear.
HITS = (9.212, 9.718, 10.182, 10.572, 11.070)
TAPS = (3.472, 3.978, 4.442, 4.832, 5.330)
SIDES = (1, 0, 1, 0, 1)
LEAD, LENGTH, BREAK = 0.232, 2.330, 0.554
RATE = 48000


def times():
    a = [moment("b", p) for p in HITS]
    b = [moment("outro", p) for p in TAPS]
    for x, y in zip(a, b):
        if abs((y - b[0]) - (x - a[0])) > 1e-8:
            raise ValueError("The picture edit has changed the intervals")
    return a, b


def cues():
    a, b = times()
    return [
        [round(t - row[0] + LEAD + i * (BREAK + LENGTH), 6) for t in row] for i, row in enumerate((a, b))
    ]


def check_captures(path):
    game = json.loads((path / "b.json").read_bytes())
    buttons = json.loads((path / "outro.json").read_bytes())
    hits = [e for e in game["events"] if e["kind"] == "hit"][-5:]
    taps = buttons["notes"][3:8]
    for e, press, t, u, side in zip(hits, taps, HITS, TAPS, SIDES, strict=True):
        if (e["time"], press[1], int(e["ball"][0] > 0), press[0]) != (t, u, side, side):
            raise ValueError("Mismatch between capture and listening pair")
    print("Five rally events and five separately enacted presses verified.", cues())


def excerpt(source, dest):
    filters = ["[0:a:0]aresample=48000,asplit=2[a][b]"]
    for label, row in zip("ab", times()):
        start = round((row[0] - LEAD) * RATE)
        end = start + round(LENGTH * RATE)
        filters.append(
            f"[{label}]atrim=start_sample={start}:end_sample={end},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.025,afade=t=out:st={LENGTH - 0.045:.3f}:d=0.045[{label}cut]"
        )
    filters.extend(
        [
            f"anullsrc=r={RATE}:cl=stereo:d={BREAK}[gap]",
            "[acut][gap][bcut]concat=n=3:v=0:a=1[done]",
        ]
    )
    subprocess.run(
        [
            "ffmpeg",
            "-n",
            "-v",
            "error",
            "-i",
            str(source),
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[done]",
            "-c:a",
            "aac",
            "-b:a",
            "224k",
            "-ar",
            str(RATE),
            "-metadata",
            "title=借光 · 五拍",
            "-movflags",
            "faststart",
            str(dest),
        ],
        check=True,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", type=Path, help="Directory with b.json and outro.json")
    ap.add_argument("--audio", type=Path, help="Full-length stereo mix or MP4")
    ap.add_argument("--out", type=Path, help="Output M4A")
    opts = ap.parse_args()
    if bool(opts.audio) != bool(opts.out):
        ap.error("Supply both --audio and --out, or neither")
    if opts.check:
        check_captures(opts.check)
    if opts.audio:
        excerpt(opts.audio, opts.out)
    if not opts.check and not opts.audio:
        print(times(), cues())
