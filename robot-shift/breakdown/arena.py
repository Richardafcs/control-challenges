"""A fresh establishing move for the short. Same B roll as the closing wide."""

from pathlib import Path
import argparse
from unittest.mock import patch

import cv2
import numpy as np

from cinema import edit, optics, shoot
from cinema.optics import arc, blend, lens
from .prism import project

CUE = edit.Shot("arena", 58, "room", "b", 0.118, 0.365, 0, shutter=0.41)


def entry(sh, x):
    k = sh.u(x)
    u = 0.63 * k + 0.37 * k * k
    t = edit.edge(sh.at(x), 0.220, 0.145)
    p = arc((0.385, -1.266, 0.339), (0.393, -1.016, 0.211), (0.227, -0.709, 0.226), u)
    a = arc((0.009, -0.119, 0.247), (0.093, -0.117, 0.235), (0.054, -0.112, 0.218), u)
    a[2] += 0.076 * t
    return lens(
        p, a, blend(34.0, 41.0, u * u), 8.0, focus=blend((0, -0.116, 0.298), (0.059, -0.128, 0.306), u)
    )


def check():
    q = shoot.roll("b")
    assert CUE.end == edit.SHOTS["same"].start
    distances = []
    for f in np.arange(CUE.offset, CUE.stop, 0.125):
        t = CUE.at(f)
        c = entry(CUE, f)
        xy = project(c, q.ball(t), 1920, 804)
        d = (q.ball(t) - c[:3]) @ c[9:12]
        distances.append(float(np.min(np.r_[xy, [1920, 804] - xy]) - 0.016 * 960 / (d * c[12])))
    print("Smallest estimated frame-edge margin", round(min(distances), 2), "pixels")
    if min(distances) < 0:
        raise ValueError("Camera cropped the ball")


def render(folder, proxy):
    check()
    if not folder:
        return
    w, h, spp, quality, fmt = (624, 262, 1, 1, "jpg") if proxy else (1920, 804, 8, 3, "png")
    state = shoot.ready("room", threads=1, production=not proxy)
    with patch.object(optics, "take", entry):
        for j in range(CUE.offset, CUE.stop):
            dest = shoot.picture_path(folder, CUE, j, fmt)
            if not dest.exists():
                image, elapsed, cost = shoot.sample(state, CUE, j, w, h, spp, quality)
                shoot.store_frame(dest, image, fmt)
                print("Frame", j - CUE.offset, round(elapsed, 2), round(cost, 2), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--proxy", action="store_true")
    flags = p.parse_args()
    cv2.setNumThreads(1)
    render(flags.out, flags.proxy)
