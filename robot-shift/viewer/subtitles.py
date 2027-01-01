"""Short, optional English subtitles for the two Chinese comparisons.

Match the cut edges exactly and include explanatory text shown only on
screen. The Mandarin audio and the Chinese lettering stay on the picture.
"""

import argparse
import re
from pathlib import Path

from breakdown import cue

MEDIA = Path(__file__).resolve().parents[1] / "media"
SPLIT = (
    (0, "Same gust. The left replays\na past shot."),
    (56, "The right side tracks the ball\nand slides left."),
    (123, "Both hit. Near the rim\nor the center?"),
    (177, "On the right, the paddle\ntilts too."),
    (230, "Which one clears the window?"),
    (271, "The replay stops short."),
    (312, "Right side clears.\n24 returns."),
)

# One row per caption interval. A pause means there is no line to read.
TRANSLATION = (
    "The whole ball has to fit through\nthis moving window.",
    "The wind shifts.",
    "Which paddle can send it back through?",
    "We replay the last game's\ncommands twice.",
    "One change at a time.",
    "Left, slide under the ball.",
    "On the right, change the tilt.",
    "Just over four degrees\nbetween the paddles.",
    "",
    "A hit near the center goes wide.",
    "The hit near the rim squeaks through.",
    "Is tilt all it takes?",
    "Tilt only on both sides.\nOpposite winds.",
    "Reverse the wind. No luck.",
    "A hairline gap.\nToo close to call.",
    "Now change both position and tilt.",
    "",
    "Both go through.",
    "Let's try 256 new layouts.",
    "One light per layout. The first return\nmust clear in both winds.",
    "Slide only.",
    "Tilt only.",
    "Slide and tilt.",
    "Two lights are still out.",
    "How does it choose a shot?",
    "Here's what the robot sees.",
    "We wrote a control policy that updates\nits plan as it watches.",
    "First, where will the ball land?",
    "Then, where will the window be\nwhen the ball comes back?",
    "Watch it again.",
    "[Simulated rally at actual speed]",
)


def timecode(frame):
    sec, ms = divmod(round(frame * 1000 / cue.FPS), 1000)
    minutes, seconds = divmod(sec, 60)
    return f"00:{minutes:02d}:{seconds:02d},{ms:03d}"


def movies():
    cue.verify()
    split = [(a, b, s) for (a, s), b in zip(SPLIT, [i for i, _ in SPLIT[1:]] + [357], strict=True)]
    source = Path(__file__).with_name("screen.in").read_text(encoding="utf-8")
    caption_list = source.split("const lines=[", 1)[1].split("];", 1)[0]
    if [int(n) for n in re.findall(r'\[(\d+),"', caption_list)] != [s[0] for s in split]:
        raise ValueError("Comparison subtitle times no longer match the screening room")
    main = [(a, b, words) for (a, b, _), words in zip(cue.CAPTIONS, TRANSLATION, strict=True)]
    yield "one-shot", main
    yield "one-ball", split


def render(rows):
    blocks = []
    for a, b, s in rows:
        if not s:
            continue
        # The last English description leaves the final exchanges clear.
        if a == cue.END:
            b = a + 72
        if (
            max(map(len, s.splitlines())) > 42
            or len(s.splitlines()) > 2
            or len(s) * cue.FPS > 17.5 * (b - a)
        ):
            raise ValueError(f"Review reading time and line lengths at {a}: {s}")
        blocks.append(f"{len(blocks) + 1}\n{timecode(a)} --> {timecode(b)}\n{s}")
    return ("\n\n".join(blocks) + "\n").encode("utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    for name, rows in movies():
        data = render(rows)
        path = MEDIA / (name + ".en.srt")
        if args.check:
            if path.read_bytes() != data:
                raise ValueError(f"{path} has changed")
        else:
            path.write_bytes(data)
        print(path.name, data.count(b" --> "), "cues")
