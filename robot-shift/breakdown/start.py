"""The first real-time frames of B, joined to the uncut dolly of the feature."""

import argparse
from pathlib import Path

import cv2
import numpy as np

from cinema import shoot, optics
from cinema.edit import SHOTS, Shot, FPS
from .prism import project


SECOND = SHOTS["dance"]
# Start 7.5 ms into the serve. No replay or speed change on either side of the cut.
FIRST = Shot(
    "prologue",
    21,
    "pupil",
    "b",
    SECOND.start - 21 / FPS,
    SECOND.start,
    SECOND.offset - 21,
    shutter=SECOND.shutter,
)


def check():
    q = shoot.roll("b")
    if FIRST.stop != SECOND.offset or FIRST.end != SECOND.start:
        raise ValueError("Time discontinuity")
    if not np.allclose(optics.take(FIRST, FIRST.stop), optics.take(SECOND, SECOND.offset)):
        raise ValueError("Camera discontinuity")
    distances = []
    for sh in (FIRST, SECOND):
        stop = sh.stop if sh == FIRST else sh.offset + 179
        for f in np.arange(sh.offset, stop, 0.125):
            t = sh.at(f)
            c = optics.take(sh, f)
            if abs((f - FIRST.offset) / FPS + FIRST.start - t) > 1e-8:
                raise ValueError("Not real time")
            xy = project(c, q.ball(t), 2048, 858)
            d = (q.ball(t) - c[:3]) @ c[9:12]
            distances.append(float(np.min(np.r_[xy, [2048, 858] - xy]) - 0.016 * 1024 / (d * c[12])))
    print("Smallest estimated frame-edge margin", round(min(distances), 2), "pixels")
    if min(distances) < 0:
        raise ValueError("Camera cropped the ball")


def render(folder, proxy):
    check()
    if not folder:
        return
    w, h, spp, quality, fmt = (624, 262, 1, 1, "jpg") if proxy else (2048, 858, 8, 3, "png")
    state = shoot.ready("pupil", threads=1, production=not proxy)
    for j in range(FIRST.offset, FIRST.stop):
        dest = shoot.picture_path(folder, FIRST, j, fmt)
        if not dest.exists():
            image, elapsed, cost = shoot.sample(state, FIRST, j, w, h, spp, quality)
            shoot.store_frame(dest, image, fmt)
            print("Frame", j - FIRST.offset, round(elapsed, 2), round(cost, 2), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--proxy", action="store_true")
    flags = p.parse_args()
    cv2.setNumThreads(1)
    render(flags.out, flags.proxy)
