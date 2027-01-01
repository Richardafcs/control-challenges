"""Make the standalone doorknock and the same scene inside the screening room.

The finished page carries four exposures and six short pieces of released
mixes. Rebuilding the wrapper or validating its contents is standard-library
only. --plates also requires the rendered JPEGs and FFmpeg.
"""

import argparse
import base64
import json
import math
import subprocess
import sys
from array import array
from hashlib import sha256
from pathlib import Path

from cinema.echo import SIDES, cues

TEMPLATE = Path(__file__).with_suffix(".in")
MEDIA = TEMPLATE.resolve().parents[1] / "media"
FILM = MEDIA / "after-hours.html"
RATE = 24000
COUNT = 5280
VIEWS = ("off", "tap", "L", "R")
INTRO = "<!-- door opens -->"
OUTRO = "<!-- door closes -->"
DATA = '<script type="application/json" id="late-reel">'


def encoded(data):
    return base64.b64encode(data).decode("ascii")


def decode(source):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(source),
            "-map",
            "0:a:0",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-f",
            "s16le",
            "pipe:1",
        ]
    )
    data = array("h", raw)
    if sys.byteorder == "big":
        data.byteswap()
    return data


def sound(material, time):
    # Leave 4 ms before each switch closes. Fade the surrounding room tone
    # into the alley and preserve the different attacks of the five strikes.
    first = round((time - 0.004) * RATE)
    clip = material[first : first + COUNT]
    if len(clip) != COUNT:
        raise ValueError("Truncated mix")
    strength = 15360 / max(map(abs, clip))
    for i, a in enumerate(clip):
        x = min(1.0, i / 65, (COUNT - i - 1) / 2208)
        clip[i] = round(a * strength * (0.5 - 0.5 * math.cos(x * math.pi)))
    if sys.byteorder == "big":
        clip.byteswap()
    return encoded(clip.tobytes())


def soundtrack():
    taps = decode(MEDIA / "five.m4a")
    knock = sound(decode(MEDIA / "one-ball.mp4"), 6.9963)
    return [knock] + [sound(taps, t) for t in cues()[1]]


def payload(plates):
    return {
        "pictures": [encoded((plates / f"{key}.jpg").read_bytes()) for key in VIEWS],
        "clips": soundtrack(),
        "sides": list(SIDES),
        "hz": RATE,
    }


def archive():
    page = FILM.read_text(encoding="utf-8")
    data = json.loads(page.split(DATA, 1)[1].split("</script>", 1)[0])
    if data["sides"] != list(SIDES) or data["hz"] != RATE:
        raise ValueError("Button order or sample rate has changed")
    exposures = [base64.b64decode(s, validate=True) for s in data["pictures"]]
    if (
        len(exposures) != 4
        or len(set(exposures)) != 4
        or not all(x.startswith(b"\xff\xd8") and x.endswith(b"\xff\xd9") for x in exposures)
    ):
        raise ValueError("Expected four distinct JPEGs")
    if len(data["clips"]) != 6 or any(
        len(base64.b64decode(s, validate=True)) != COUNT * 2 for s in data["clips"]
    ):
        raise ValueError("Audio excerpts have changed length")
    return data


def build(data):
    raw = json.dumps(data, separators=(",", ":"))
    if "<" in raw or "@" in raw:
        raise ValueError("Expected self-contained base64 and metadata")
    return TEMPLATE.read_text(encoding="utf-8").replace("@@REEL@@", raw)


def embedded():
    return build(archive()).split(INTRO, 1)[1].split(OUTRO, 1)[0].strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--plates", type=Path, help="Import off, tap, L and R JPEGs and re-cut the sounds"
    )
    ap.add_argument("--check", action="store_true", help="Compare with the standalone page on disk")
    ap.add_argument(
        "--audio", action="store_true", help="Also compare with fresh decodes of both mixes"
    )
    args = ap.parse_args()
    data = payload(args.plates) if args.plates else archive()
    src = build(data).encode("utf-8")
    if args.check:
        if src != FILM.read_bytes():
            raise ValueError("The standalone scene differs from the template or supplied assets")
    else:
        FILM.write_bytes(src)
    if args.audio:
        for a, b in zip(data["clips"], soundtrack(), strict=True):
            x, y = (array("h", base64.b64decode(s)) for s in (a, b))
            if sys.byteorder == "big":
                x.byteswap()
                y.byteswap()
            if max(abs(i - j) for i, j in zip(x, y, strict=True)) > 20:
                raise ValueError("Mix excerpt differs from reference")
    print(FILM.name, len(src), sha256(src).hexdigest())


if __name__ == "__main__":
    main()
