"""Two swallowtails tied to the sides of the wind manifold.

These are film props. Each response begins at a logged wind impulse on
the corresponding side. The bending is choreographed. Neither airflow
nor cloth is being solved here. They never appear in the policy images.
"""

import numpy as np
from .studio import X, RX, RZ, v
from .edit import edge

ROOT = (0.012, 0.0535, 0.0225)
LENGTH = 0.0208
HALF = 0.00355
N = 6
# Five full stripes followed by one with two forked ends.
FACES = [(2 * j, 2 * j + 1, 2 * j + 2) for j in range(N - 1)]
FACES += [(2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(N - 1)]
FACES += [(10, 11, 14), (10, 14, 12), (11, 13, 14)]
RED = [True, True, False, True, False] * 2 + [True] * 3


def install(s):
    s.coat("silkWhite", "ffebbd", (0.31, 0.228, 0.12), rough=0.57, age=0.38, size=0.021, bump=0.196)
    s.coat("silkRed", "e83315", (0.394, 0.021, 0.004), rough=0.55, age=0.42, size=0.023, bump=0.172)
    for side in (-1, 1):
        x, y, z = ROOT
        y *= side
        with s.group("gate"):
            s.cyl((x, 0.073 * side, 0.015), 0.00107, 0.022, "nickel", 0.00039, k=16)
            s.rod((x, 0.073 * side, 0.023), (x, y, z), 0.00069, "brass", k=14)
            s.rod((x, y - 0.0037, z), (x, y + 0.0037, z), 0.00063, "nickel", k=14)
            s.ball((x, y, z), 0.00109, "brass", k=16)
            for j in (-1, 1):
                s.ball((x, y + j * 0.0034, z), 0.00078, "copper", k=14)
        # Transform instances about the shared endpoints, so no gaps
        # open in the silk as it twists near the free end.
        for k, red in enumerate(RED):
            with s.group(f"wisp{side}_{k}"):
                s.raw(
                    [(0, 0, 0), (0, 0.006, 0), (0, 0, 0.004)],
                    [(0, 1, 2)],
                    X,
                    "silkRed" if red else "silkWhite",
                )


def stream(side, time, gusts):
    last = max((t for t, dv in gusts if t <= time and side * dv[1] < 0), default=-3.0)
    age = time - last
    base = v(ROOT[0], side * ROOT[1], ROOT[2])
    points = []
    for i in range(N + 1):
        u = i / N
        # Free ends lift first, oscillate a little, then fold back down.
        z = age - 0.004 * (1 - u)
        k = edge(z, 0.0, 0.019 - 0.009 * u) * np.exp(-max(z - 0.021, 0.0) * 17.1)
        swing = 0.82 * np.cos(max(0.0, z - 0.018) * 29.0) + 0.18
        a = -side * (0.044 + k * (1.397 * swing + u * 0.24 * np.sin(u * 4 - age * 445)))
        a += 0.041 * np.sin(time * 49 + side * 2.2 + u * 1.2)
        twist = 0.427 * k * np.sin(age * 380 + u * 4.8) + 0.068 * np.cos(u * 10.4 + side)
        rot = (RX(a) @ RZ(twist))[:3, :3]
        span = rot[:, 1] * HALF * (0.78 + 0.22 * u)
        points.extend([base - span, base + span])
        if i < N:
            base = base - rot[:, 2] * (LENGTH / N)
        else:
            # A shallow swallowtail cut.
            points.append(base + rot[:, 2] * 0.00233)
    return np.array(points)


def transforms(side, t, gusts, shift):
    a, b, c = np.moveaxis((stream(side, t, gusts) + shift)[FACES], 1, 0)
    y = (b - a) / 0.006
    z = (c - a) / 0.004
    x = np.cross(y, z)
    x /= np.maximum(1e-12, np.linalg.norm(x, axis=1, keepdims=True))
    affine = np.zeros((len(a), 4, 4))
    affine[:, :3, :] = np.stack([x, y, z, a], axis=-1)
    affine[:, 3, 3] = 1.0
    return affine


def animate(s, q, t0, t1):
    if "silkWhite" not in s.coats:
        return
    gate0, gate1 = s.motion["gate"]
    gusts = q.gusts if q is not None else ()
    for side in (-1, 1):
        a = transforms(side, t0, gusts, gate0[:3, 3])
        b = a if t0 == t1 else transforms(side, t1, gusts, gate1[:3, 3])
        for k in range(len(RED)):
            s.place(f"wisp{side}_{k}", a[k], b[k])
