"""An orbit around one frozen instant from the two B takes, for the programme.

There is no extra physics step. The last photograph is a separate take from
the same lens. Use one booth lighting setup for legibility, except for the
red gate signal which only belongs to a rejected return.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator

from . import optics, shoot, weather
from .edit import SHOTS
from .studio import develop, lens

LAST = 60
WHEN = 0.806
SEED = 1040


def path(u):
    # match the first full red frame
    marks = np.array(
        [
            [0, *optics._gap(31.5)],
            [8, -19, -58, 364, -16, -165, 367, 54, 22, 108.2],
            [16, -54, -42, 368, -17, -162, 367.5, 49, 22, 128],
            [24, -100, -30, 370, -15, -158, 370, 45, 19, 156],
            [32, -150, -31, 376, -12, -149, 378, 43, 17, 180],
            [40, -214, -46, 381, -8, -135, 386, 42, 16, 214],
            [48, -274, -82, 390, -6, -117, 393, 44, 14, 267],
            [56, -298, -99, 394, -2, -106, 395, 44, 12.5, 291],
            [60, -305, -101.22, 395.61, 0, -101.22, 395.61, 44, 12.5, 300],
        ]
    )
    a = PchipInterpolator(marks[:, 0], marks[:, 1:])(u)
    return lens(0.001 * a[:3], 0.001 * a[3:6], a[6], a[7], a[8] * 0.001)


def setup():
    old, live = shoot.roll("tape"), shoot.roll("b")
    a, b = old.record["score"], live.record["score"]
    if (old.end, a["reason"], b["reason"]) != (WHEN, "window", "pass"):
        raise ValueError("Need the two original film tracks")
    if not (
        a["seed"] == b["seed"] and a["flip"] == b["flip"] and a["mode"] == b["mode"]
    ):
        raise ValueError("Unmatched cases")
    for track in [old, live]:
        idx = round(WHEN / track.dt)
        pose, g = track.at(WHEN)
        if not np.allclose(
            track.src["kinematics"][idx, 0], pose[-1, :3, 3], rtol=0, atol=1.0e-12
        ):
            raise ValueError("Frame is not aligned to the ball record")
    if not np.array_equal(old.at(WHEN)[1], live.at(WHEN)[1]):
        raise ValueError("Window moved between takes")
    # The final camera looks along +X through the middle of the aperture.
    if np.linalg.norm(path(LAST)[1:3] - g) > 0.00001 or not np.allclose(
        path(LAST)[9:12], (1, 0, 0)
    ):
        raise ValueError("Final sightline")
    return old, live


def render(stage, index, tracks):
    sh = SHOTS["slit"]
    stamp = sh.offset + 31.5
    if sh.at(stamp) != WHEN or not 0 <= index <= LAST + 1:
        raise ValueError("Plate or instant")
    compare = index > LAST
    # Same projection at both ends of the comparison. The opening macro
    # uses the film camera with a taller 3:2 gate for the stills.
    cam = np.stack([path(min(index, LAST))] * 2)
    stage.reset()
    params = shoot.case(stage, sh, stamp, stamp, stamp, "tape", tracks[int(compare)])
    if compare:
        stage.paints[stage.coats["gatetube"], 3:6] = shoot.rgb("65e4d1") * 1.42
    img, _ = stage.expose(cam, 1440, 960, 16, 3, seq=SEED)
    img = shoot.polish(img, 0.892)
    img = weather.volume(stage, img, cam, weather.indoor_lights("tape"))
    return develop(img, **params, grain=0.004, seed=SEED)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    cv2.setNumThreads(1)
    tracks = setup()
    args.out.mkdir(parents=True, exist_ok=True)
    stage = shoot.ready("room", threads=args.jobs, production=True)
    for i in [0, LAST, LAST + 1, *range(1, LAST)]:
        dst = args.out / f"{i:02}.webp"
        if dst.exists():
            with Image.open(dst) as im:
                im.load()
                if im.size != (1152, 768):
                    raise ValueError(dst)
            continue
        picture = Image.fromarray(render(stage, i, tracks)).resize(
            (1152, 768), Image.Resampling.LANCZOS
        )
        temp = dst.with_suffix(".partial")
        picture.save(temp, format="WEBP", quality=94, method=6)
        temp.replace(dst)
        print(dst, dst.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
