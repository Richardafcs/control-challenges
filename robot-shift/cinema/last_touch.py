"""The last four milliseconds of B, seen edge-on in three separate stills.

A 50 fps camera misses the contact sample. Use three consecutive stored
states of the 500 Hz solver. No intermediate or future pose is invented.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from rally.spec import H, R, THICK
from . import shoot, twelve, weather
from .edit import Shot
from .enamel import disk, fit, swallow
from .studio import develop, lens

TIMES = (11.066, 11.068, 11.070)
LABELS = ("下落", "触拍", "弹起")
PIXELS = 960


def setup():
    q = shoot.roll("b")
    twelve.check(q)
    if q.bodies[20] != "Rface" or q.dt != H:
        raise ValueError("Not the original right paddle and solver clock")
    event = [e for e in q.events if e["kind"] == "hit"][-1]
    np.testing.assert_allclose(q.src["time"][-3:], TIMES, atol=2e-14, rtol=0)
    track = q.src["kinematics"][-3:]
    np.testing.assert_allclose(
        track[-2:, 1], [event["incoming"], event["outgoing"]], atol=1e-11, rtol=0
    )
    gaps = []
    for time, (centre, _) in zip(TIMES, track):
        m, _ = q.at(time)
        np.testing.assert_allclose(m[-1, :3, 3], centre, atol=1e-12, rtol=0)
        gaps.append((centre - m[20, :3, 3]) @ m[20, :3, 2] - R - THICK)
    np.testing.assert_allclose(gaps[1], event["gap"], atol=1e-12, rtol=0)
    if not (
        gaps[0] > 0 > gaps[1] > -0.0003 and gaps[2] > 0
        and track[1, 1, 2] < 0 < track[2, 1, 2]
        and track[2, 1, 0] < 0 < track[1, 1, 0]
    ):
        raise ValueError("The downstroke, impact and exit must match the rubric")
    print("Signed face gaps (mm)", np.asarray(gaps) * 1000)
    return q


def render(stage, q, stamp):
    camera = lens((0.205, -0.33, 0.1192), (0.200, -0.122, 0.1305), 117, 48)
    cam = np.stack([camera] * 2)
    stage.reset()
    sh = Shot("booth", 1, "room", "b", stamp, stamp, 0)
    params = shoot.case(stage, sh, 0.5, 0, 1, "play", q)
    image, _ = stage.expose(cam, PIXELS, PIXELS, 16, 3, seq=1704)
    image = shoot.polish(image, 0.931)
    image = weather.volume(stage, image, cam, weather.indoor_lights("play"))
    return Image.fromarray(develop(image, **params, grain=0.0032, seed=992))


def strip(images):
    w = PIXELS
    ink, paper = "#0b2224", "#fff2d8"
    aqua, rust, amber = "#87d7c9", "#fb8861", "#ffca85"
    page = Image.new("RGB", (3 * w, w + 374), ink)
    d = ImageDraw.Draw(page)
    swallow(d, 104, 98, 53, aqua, 1, 0.14)
    swallow(d, 253, 98, 53, rust, -1, 0.14)
    disk(d, (179, 99), 9, amber)
    fit(d, (362, 41, 550, 116), "最后一拍", "ming", paper, space=9, align=0)
    fit(d, (1065, 55, 1742, 88), "仿真定格　·　每隔 2 毫秒拍一张", "han", aqua, align=1)
    for k, (pic, mark) in enumerate(zip(images, LABELS, strict=True)):
        x = k * w
        page.paste(pic, (x, 200))
        fit(d, (x, w + 241, w, 91), mark, "ming", paper, space=16)
        if k:
            d.line((x, 200, x, w + 200), fill=ink, width=11)
            d.line((x, w + 246, x, w + 325), fill="#54706a", width=3)
    return page.resize((2160, 1000), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Output JPEG")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--plates", type=Path, help="Also save the three raw stills")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    q = setup()
    stage = shoot.ready("room", threads=args.jobs, production=True)
    prints = []
    for k, t in enumerate(TIMES):
        pic = render(stage, q, t)
        if args.plates is not None:
            args.plates.mkdir(parents=True, exist_ok=True)
            pic.save(args.plates / f"{k}.png")
        prints.append(pic)
        print(t, flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    strip(prints).save(args.output, format="JPEG", quality=96, subsampling=0)


if __name__ == "__main__":
    main()
