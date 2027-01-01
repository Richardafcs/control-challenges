"""Photograph the actual first pair from the new test, from the far side."""

from pathlib import Path
from functools import lru_cache
from unittest.mock import patch
import argparse
import numpy as np
import cv2

from cinema.edit import edge
from . import prism

KEYS = ("a_first", "b_first")
PILOT = prism.WORK / "pilot"
W, H = 500, 378
N = 70


@lru_cache(1)
def plates():
    # Access these two rolls explicitly, without reusing the hero take.
    with patch.object(prism, "WORK", PILOT):
        return {k: prism.Take(k) for k in KEYS}


def sample(name, n):
    q = plates()[name]
    t = min(q.stop, 0.698 + 0.164 * np.clip(n / N, 0.0, 1.0))
    u = np.clip((t - 0.698) / 0.164, 0.0, 1.0)
    cam = prism.pane(
        t,
        angle=-52.0 + 62.0 * u,
        y=-0.098 - 0.014 * (1.0 - u),
        z=0.337 + 0.049 * (1.0 - (1.0 - u) ** 1.74),
        width=0.316 - 0.09 * edge(u, 0.03, 0.95),
        focal=56,
        elev=0.106 * (1.0 - u),
    )
    return t, cam


def choice(name, j):
    q = plates()[name]
    n = max(0, min(j, N))
    while n > 0 and sample(name, n - 1)[0] >= q.stop - 1.0e-8:
        n -= 1
    return int(n)


def loc(folder, name, n):
    return folder / f"lamp-{name}-{choice(name, n):03d}.png"


def check():
    for key, expected in zip(KEYS, (0.860, 0.862)):
        q = plates()[key]
        if abs(q.stop - expected) > 1.0e-7 or not q.pass_ok:
            raise RuntimeError("First example changed")
        closest = np.inf
        for n in np.arange(0, N + 0.05, 0.125):
            t, c = sample(key, n)
            p = q.at(t)[0]
            xy = prism.project(c, p, W, H)
            z = (p - c[:3]) @ c[9:12]
            distance = float(np.min(np.r_[xy, [W, H] - xy]) - 0.016 * W / 2 / (z * c[12]))
            closest = min(distance, closest)
        print(key, round(closest, 1), "pixels min. frame margin at", W, choice(key, N))
        if closest < 0:
            raise ValueError("Reframe the ball")


def render(folder, proxy):
    check()
    if not folder:
        return
    cv2.setNumThreads(1)
    folder.mkdir(exist_ok=True, parents=True)
    w, h, spp, quality = (312, 236, 1, 1) if proxy else (W, H, 8, 3)
    with patch.object(prism, "take", plates().__getitem__):
        for j in range(N + 1):
            for name in KEYS:
                dest = loc(folder, name, j)
                if dest.exists():
                    continue
                q = plates()[name]
                t, c = sample(name, j)
                length = 0.0 if t >= q.stop - 1.0e-8 or not j else 0.24
                a, ca = sample(name, j - length)
                b, cb = sample(name, j + length)
                img, _ = prism.frame(
                    name,
                    np.stack((ca, cb)),
                    a,
                    b,
                    w=w,
                    h=h,
                    spp=spp,
                    quality=quality,
                    threads=1,
                    seed=3110 + j,
                )
                temp = dest.with_suffix(".part.png")
                if not cv2.imwrite(str(temp), img[:, :, ::-1]):
                    raise IOError(dest)
                temp.replace(dest)
            if j % 10 == 0:
                print(j, N)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--proxy", action="store_true")
    args = p.parse_args()
    render(args.out, args.proxy)
