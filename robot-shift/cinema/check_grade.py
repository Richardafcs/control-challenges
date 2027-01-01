"""Look for graded pixels within the possible ball image on lossless frames.

This is a sampled cross-check, separate from optical.swept_region. At each
sampled time, test rays through pixels which actually changed. Expand the
ball by an upper bound on defocus and the radius of a pixel at that depth.
The bound is intentionally loose. A hit warrants inspection. It does not
by itself imply a visible change in the ball.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np

from . import optical
from .edit import CUT
from .optics import take
from .shoot import picture_path, roll, shutter_intervals


def basis(sh, j, w, h, camera, steps):
    q = roll(sh.action)
    fraction = np.linspace(0.0, 1.0, steps)[:, None]
    for a, b, _ in shutter_intervals(sh, j):
        t0, t1 = sh.at(a), sh.at(b)
        p = q.ball(t0) * (1 - fraction) + q.ball(t1) * fraction
        ca, cb = camera(sh, a), camera(sh, b)
        cam = (1 - fraction) * ca + fraction * cb
        # Columns map the interpolated camera's local components to world.
        M = cam[:, 3:12].reshape(-1, 3, 3).transpose(0, 2, 1)
        points = np.linalg.solve(M, (p - cam[:, :3])[..., None])[..., 0]
        limit = 0.016 / np.linalg.svd(M, compute_uv=False)[:, -1]
        for c, (u, v, d), r in zip(cam, points, limit):
            if d < -r:
                continue
            if d < r:
                raise ValueError((j, d, r))
            z = 2 * c[12] / w
            # Thin-lens rays intersect each other at focus. At other
            # depths their lateral spread is bounded linearly in depth.
            pupil = max(1.0, abs(ca[15])) * c[14]
            aperture = pupil * (abs(1 - d / c[13]) + r / c[13])
            footprint = z * np.sqrt(0.5) * (d + r)
            yield u, v, d, z, (w * 0.5 * (1.0 - ca[16]), h * 0.5 * (1.0 + ca[17])), r + aperture + footprint


def bound(a, z, d, r):
    """Extremes in one image-plane coordinate for a sphere at (a,d)."""
    a1 = a * d
    h = r * np.sqrt(a * a + d * d - r * r)
    den = (d * d - r * r) * z
    return ((a1 - h) / den, (a1 + h) / den)


def audit(raw, dest, sh, j, cam=take, steps=25):
    h, w = raw.shape[:2]
    if raw.shape != dest.shape:
        raise ValueError(j)
    error = cv2.absdiff(raw, dest).max(2)
    modified = np.zeros((h, w), dtype=bool)
    for x, y, d, z, (cx, cy), r in basis(sh, j, w, h, cam, steps):
        xl, xr = bound(x, z, d, r)
        yl, yr = bound(-y, z, d, r)
        x0, y0 = np.maximum(0, np.floor([cx + xl, cy + yl]).astype(int))
        x1, y1 = np.minimum([w, h], np.ceil([cx + xr, cy + yr]).astype(int))
        if x1 <= x0 or y1 <= y0:
            continue
        py, px = np.nonzero(error[y0:y1, x0:x1])
        if not len(px):
            continue
        py += y0
        px += x0
        u = (px + 0.5 - cx) * z
        v = (cy - py - 0.5) * z
        # Distance squared between the ball centre and the centre ray.
        dist = x * x + y * y + d * d - (d + x * u + y * v) ** 2 / (1.0 + u * u + v * v)
        hit = dist <= r * r
        modified[py[hit], px[hit]] = True
    return int(modified.sum()), int(error[modified].max(initial=0))


def read(directory, sh, j):
    file = picture_path(directory, sh, j, "png")
    image = cv2.imread(str(file)) if file.is_file() else None
    if image is None:
        raise FileNotFoundError(file)
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("negatives", type=Path, help="Folder of camera PNGs from cinema.shoot")
    p.add_argument("--range", type=int, nargs=2, metavar=("FIRST", "END"), help="Half-open frame interval")
    p.add_argument(
        "--compare",
        type=Path,
        help="Read matching, processed PNGs instead of developing the camera images again",
    )
    p.add_argument("--steps", type=int, default=25, help="Times per exposure segment, including both limits")
    p.add_argument("--arena", action="store_true", help="Check the short's establishing shot instead")
    args = p.parse_args()
    if args.steps < 2:
        p.error("Need both exposure limits")
    if args.arena:
        from breakdown.arena import CUE, entry

        camera = entry
        shots = [CUE]
    else:
        shots = CUT
        camera = take
    a, b = args.range or (0, shots[-1].stop)
    if not 0 <= a < b <= shots[-1].stop:
        p.error("Invalid frame interval")
    count = flagged = 0
    for sh in shots:
        if sh.name not in optical.WIDE + optical.CLOSE:
            continue
        for j in range(max(a, sh.offset), min(b, sh.stop)):
            raw = read(args.negatives, sh, j)
            if args.compare:
                after = read(args.compare, sh, j)
            else:
                after = optical.process(raw, sh, j, camera)
            n, peak = audit(raw, after, sh, j, camera, args.steps)
            count += 1
            if n:
                print(f"{sh.name} {j} | inspect {n} pixels, peak channel change {peak}")
                flagged += 1
    if not count:
        p.error("No shots with optical processing in this interval")
    print(f"{count} frames checked at {args.steps} times per segment, {flagged} flagged")
    if flagged:
        raise SystemExit(1)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    main()
