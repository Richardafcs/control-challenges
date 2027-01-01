"""Expose the comparison views. Build a new directory for different settings."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import time

import cv2
import numpy as np
from . import path, prism

WORK = prism.WORK
W, H = 864, 652


def dest(folder, key, name, j):
    a, b, k = path.sample_key(key, name, j)
    return folder / f"{a}-{b}-{k:03d}.png"


def photograph(folder, key, name, j, w, h, spp, quality, threads):
    output = dest(folder, key, name, j)
    if output.exists():
        return False
    q = prism.take(name)
    a, b, cam = path.exposure(key, name, j)
    # Give both lenses the same sampling pattern.
    seed = 1900 + list(path.GROUPS).index(key) * 300 + j
    if a == b and quality == 3:
        spp = max(8, spp)
    if not (0.0 <= a <= b <= q.stop + 1.0e-9):
        raise ValueError("Outside recording")
    img, _ = prism.frame(
        name,
        cam,
        a,
        b,
        w=w,
        h=h,
        quality=quality,
        spp=spp,
        threads=threads,
        seed=seed,
        with_gate=key in ("rise", "both"),
    )
    tmp = output.with_suffix(".tmp.png")
    if not cv2.imwrite(str(tmp), img[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1]):
        raise OSError(tmp)
    tmp.replace(output)
    return True


def check_path():
    from .prism import project

    for key, (pair, n) in path.GROUPS.items():
        previous = None
        for j in range(n + 1):
            values = []
            for name in pair:
                a, b, cam = path.exposure(key, name, j)
                t, lens = path.shot(key, name, j)
                q = prism.take(name)
                if not (0.0 <= a <= t + 1.0e-9 and t - 1.0e-9 <= b <= q.stop + 1.0e-9):
                    raise ValueError((key, j, a, t, b))
                if a < q.contact - 1.0e-9 and b > q.contact + 1.0e-9:
                    raise ValueError("Shutter spans an impulse")
                p, _, _ = q.at(t)
                u, v = project(lens, p, W, H)
                rad = 0.016 * (W * 0.5) / (((p - lens[:3]) @ lens[9:12]) * lens[12])
                if min(u, W - u, v, H - v) < 1.02 * rad:
                    raise ValueError((key, name, j, rad, u, v))
                values.append((t, lens, p))
            if np.ptp([t for t, _, _ in values]) < 1.0e-8:
                if not np.array_equal(values[0][1], values[1][1]):
                    raise ValueError("Different lenses")
            if key in ("drop", "turn"):
                if not np.array_equal(values[0][2], values[1][2]):
                    raise ValueError("Different incoming ball")
            if previous and any(a[0] < b[0] - 1.0e-9 for a, b in zip(values, previous)):
                raise ValueError("Clock runs backwards")
            previous = values
        for name, (t, lens, p) in zip(pair, values):
            if key in ("both", "rise") and abs(t - prism.take(name).stop) > 1.0e-9:
                raise ValueError("Missing last sample")
    for name in path.FIRST:
        for a, b in (("drop", "turn"), ("turn", "rise")):
            ta, ca = path.shot(a, name, path.GROUPS[a][1])
            tb, cb = path.shot(b, name, 0)
            if abs(ta - tb) > 1.0e-8 or not np.allclose(ca, cb, atol=1.0e-10):
                raise ValueError("Pose at join")
    print("Camera and clock checks passed")


def make(folder, w, h, spp, quality, threads, limit=None):
    check_path()
    if folder is None:
        return
    folder.mkdir(exist_ok=True, parents=True)
    stamp = (
        json.dumps(
            dict(
                width=w,
                height=h,
                spp=spp,
                quality=quality,
                inputs={
                    f.name: sha256(f.read_bytes()).hexdigest()
                    for f in (WORK / "shots.json", Path(path.__file__), Path(prism.__file__))
                },
            ),
            indent=2,
        )
        + "\n"
    )
    index = folder / "format.json"
    if not index.exists():
        index.write_text(stamp)
    if index.read_text() != stamp:
        raise ValueError("Use a fresh directory")
    all_samples = path.samples()
    # Static poses first.
    order = sorted(all_samples, key=lambda x: x[2] not in (0, path.GROUPS[x[0]][1]))
    done = 0
    tic = time.perf_counter()
    print("Exposures", len(all_samples), flush=True)
    for key, name, j in order[:limit]:
        if photograph(folder, key, name, j, w, h, spp, quality, threads):
            done += 1
            if done == 1 or done % 24 == 0:
                print(done, key, j, name, round(time.perf_counter() - tic, 1), flush=True)
    print("New pictures", done, round(time.perf_counter() - tic, 1))


if __name__ == "__main__":
    cv2.setNumThreads(1)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--spp", type=int, default=8)
    p.add_argument("--proxy", action="store_true")
    p.add_argument("--limit", type=int)
    a = p.parse_args()
    if a.proxy:
        make(a.out, W // 2, H // 2, 1, 1, a.threads, a.limit)
    else:
        make(a.out, W, H, a.spp, 3, a.threads, a.limit)
