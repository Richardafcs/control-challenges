"""Light outside the arcade. A painted HDR harbour panorama and a procedural rain field."""

import cv2
import numpy as np
from math import sin, cos
from .studio import V, rgb
from functools import lru_cache


@lru_cache(2)
def panorama(n=1536):
    # Lat-long in linear light. Original off-screen illuminated windows, rail,
    # storefront tubes and luminous cloud over wet streets, no stock photographs.
    g = np.random.default_rng(4951)
    h = n // 2
    t = np.linspace(0, 1, h, dtype="f")[:, None, None]
    top = np.array([0.021, 0.043, 0.074], "f")
    horizon = np.array([0.058, 0.105, 0.142], "f")
    floor = np.array([0.012, 0.021, 0.032], "f")
    img = np.broadcast_to(
        np.where(
            t < 0.5,
            top + (horizon - top) * np.minimum(t * 2, 1) ** 3,
            floor + (horizon - floor) * np.exp(-15 * np.abs(0.5 - t)),
        ),
        (h, n, 3),
    ).copy()
    for l in range(3):
        p = 0
        while p < n:
            w = g.integers(12, 66)
            y = round(g.uniform(0.07 + l * 0.105, 0.415) * h)
            d = int(0.538 * h)
            base = g.uniform(0.065, 0.64)
            u = g.choice(["feb870", "ff7527", "a6eff1", "5685df", "f39169", "efd49f", "7ed1bf"])
            c = rgb(u)
            img[y:d, p : p + w] *= base
            gap = int(g.integers(5, 15))
            for a in range(p + 1, p + w - 2, gap):
                for b in range(y + 3, d - 1, gap + 2):
                    if g.uniform() < 0.34:
                        img[b : b + max(2, gap // 3), a : a + max(2, gap // 2)] = g.uniform(0.044, 1.98) * c
            if g.uniform() < 0.19:
                img[y:d, p : p + 2] = c * g.uniform(3, 24)
            p += w + 1
    for j in range(100):
        x = g.integers(0, n)
        y = int(g.uniform(0.332, 0.537) * h)
        w = g.integers(7, 130)
        b = g.integers(1, 5)
        c = rgb(g.choice(["fc3323", "52e8ef", "fff0ca", "e45843", "15303a", "10171f", "ea8247"]))
        img[y : y + b, x : x + w] = c * g.uniform(0.6, 16.0)
    # A large indigo skylight and bright rectangular soft reflections.
    for x, y, w, b, c in (
        (0.58, 0.24, 0.065, 0.028, [1.0, 2.54, 2.68]),
        (0.78, 0.31, 0.036, 0.174, [7.6, 3.1, 0.72]),
        (0.22, 0.343, 0.015, 0.19, [0.8, 3.2, 3.9]),
        (0.11, 0.2, 0.112, 0.023, [0.53, 1.2, 1.42]),
    ):
        img[round(y * h) : round((y + b) * h), round(x * n) : round((x + w) * n)] = c
    img[round(0.55 * h) :] = cv2.resize(img[: round(0.55 * h)][::-1], (n, h - round(0.55 * h))) * 0.127
    return np.clip(img, 0, 40)


@lru_cache(2)
def damp(n=1536):
    g = np.random.default_rng(41808)

    def field(m, r=1):
        a = g.standard_normal((m, max(3, int(m / r))), dtype=np.float32)
        return cv2.resize(np.tile(a, (2, 2)), (2 * n, 2 * n), interpolation=cv2.INTER_CUBIC)[
            n // 2 : n + n // 2, n // 2 : n + n // 2
        ]

    grain = field(901) * 0.23 + field(378) * 0.12 + field(166) * 0.08 + field(58, 7) * 0.03
    valley = field(7) * 0.146 + field(17) * 0.084 + field(41) * 0.073 + field(83, 3.3) * 0.04
    rivulet = field(188, 3.4) * 0.03 + field(377, 6.4) * 0.018
    roll = 0.31 * grain + 0.38 * valley + rivulet
    ripple = np.zeros((n, n), np.float32)
    for j in range(370):
        a, b = g.integers(16, n - 16, 2)
        cv2.circle(ripple, (a, b), g.integers(2, 24), g.uniform(-0.1, 0.21), 1)
    roll += cv2.GaussianBlur(ripple, (0, 0), 0.92)
    gx, gy = [np.roll(roll, 1, axis=i) - np.roll(roll, -1, axis=i) for i in (1, 0)]
    return np.clip(np.stack((0.54 + valley + grain * 0.13, gx + 0.5, gy + 0.5, 0.42 + grain), 2), 0, 1)


def sky(s, wet=False):
    s.tex("sky", panorama())
    if wet:
        s.tex("pavement", damp())


def ambient(s, intensity=0.03, reflect=0.06, t=0):
    s.camera.environment(s.surfaces.get("sky", -1), s.surfaces.get("pavement", -1), intensity, reflect, t)


def beam(p, to, c, r, near, far, angle, soft=0.46, fall=2, rate=0.25, shadows=True):
    return np.array(
        [*p, *(V(to) - p), *rgb(c), r, near, far, angle, soft, fall, rate * (1 if shadows else -1)], "f"
    )


def volume(s, img, cam, lights, k=24, step=4, seed=37):
    if not lights:
        return img
    h, w = img.shape[:2]
    c = np.array(cam, np.float32)
    if c.ndim == 2:
        c = c.mean(axis=0)
    a = s.camera.scatter(np.ascontiguousarray(img[:, :, 3]), c, np.stack(lights), k, step, seed)
    layer = cv2.resize(cv2.GaussianBlur(a, (0, 0), 0.76), (w, h), interpolation=cv2.INTER_LINEAR)
    out = img.copy()
    out[:, :, :3] += layer
    return out


def indoor_lights(kind):
    if kind == "work":
        return [
            beam(
                (-0.193, -0.201, 0.582),
                (-0.218, 0.002, 0.121),
                "ffd7a3",
                0.028,
                0.03,
                0.672,
                0.24,
                rate=0.098,
            ),
            beam(
                (0.224, 0.286, 0.631), (0.192, -0.31, 0.059), "c9fef7", 0.054, 0.03, 1.02, 0.31, rate=0.091
            ),
        ]
    elif kind in ("tape", "dark"):
        return [
            beam((-0.424, -0.56, 0.524), (0.097, 0.262, 0.08), "7298e0", 0.036, 0.03, 1.33, 0.16, rate=0.11)
        ]
    return [
        beam((0.405, 0.19, 0.56), (0.047, -0.26, 0.032), "ff9c4c", 0.013, 0.04, 0.871, 0.34, rate=0.145),
        beam((-0.367, 0.288, 0.52), (-0.145, -0.06, 0.086), "45dfa8", 0.018, 0.02, 0.96, 0.38, rate=0.069),
    ]


@lru_cache(8)
def bank(seed, count=64391):
    g = np.random.default_rng(seed)
    d = g.uniform(0.0, 1.0, (count, 10)).astype("f")
    for i, (x, y) in enumerate(((-24.0, 24.0), (-8.17, -1.31), (-1.087, 11.138))):
        d[:, i] = d[:, i] * (y - x) + x
    r = 0.00028 + 0.00094 * d[:, 6] ** 2
    d[:, 6] = r
    d[:, 3] = 0.163 + 0.247 * d[:, 3] + r * 301.0
    d[:, 4] = -0.119 + 0.176 * d[:, 4]
    d[:, 5] = -2.4 - 3.056 * d[:, 5] - 2241.0 * r
    d[:, 7] = 0.552 + 0.485 * d[:, 7]
    d[:, 8] = 0.394 + 3.28 * d[:, 8] ** 4
    return d


def storm(s, pic, cams, t0, t1, intensity=0.46, seed=21332, wind=1.0):
    if intensity < 1.0e-5:
        return pic
    t = 0.5 * (t0 + t1)
    weather = bank(seed)
    p = weather[:, :3]
    vel = weather[:, 3:6].copy()
    windspeed = 1.0 + 0.334 * cos(t * 1.279)
    # Integrate the same wind field at both shutter endpoints, including the
    # periodic fall of each drop. All calculations are in street coordinates.
    vel[:, 0] *= wind
    centre = p + vel * (t)
    drift = 0.334 / 1.279 * sin(t * 1.279)
    centre[:, 0] = (centre[:, 0] + vel[:, 0] * drift + 24) % 48 - 24
    centre[:, 2] = (centre[:, 2] + 1.087) % 12.225 - 1.087
    centre[:, 1] = (centre[:, 1] + 8.17) % 6.86 - 8.17
    vel[:, 0] *= windspeed
    mask = (centre[:, 1] < -1.665) | (centre[:, 2] > 2.562)
    a = np.clip(centre - (t1 - t0) * 0.5 * vel, [-26, -9, -1.087], [27, 0, 12])
    b = np.clip(centre + (t1 - t0) * 0.5 * vel, [-26, -9, -1.087], [27, 0, 12])
    params = np.array(np.column_stack([a[mask], b[mask], weather[mask, 6:]]), dtype="f")
    c = V(cams) if np.ndim(cams) == 2 else np.stack([cams, cams])
    spray = s.camera.rain(
        np.ascontiguousarray(pic[:, :, 3]), np.array(c, np.float32), params, float(intensity)
    )
    pic = pic.copy()
    pic[:, :, :3] += spray
    return pic


@lru_cache(2)
def circles(seed):
    g = np.random.default_rng(seed)
    m = 2634
    return g.uniform(0, 1, (m, 4))


def ripplefield(s, t, active=1, seed=366, n=1024):
    """A succession of damped annuli perturbs the normal at the water surface.
    Independent of the falling mist in front of the lens."""
    if not active:
        s.camera.pools(-1)
        return
    # 3.84 m of wet paving, small shallow-water waves ~0.20 m/s.
    q = circles(seed)
    a = (t + q[:, 2] * 3.317) % 3.317
    valid = a < 0.59
    dt = a[valid]
    g = q[valid]
    radius = (0.006 + dt * (0.193 + 0.042 * g[:, 3])) * n / 3.84
    strength = active * (0.027 + 0.092 * g[:, 3]) * (1.0 - dt / 0.59) ** 2
    extra = 68
    x = np.zeros((n + extra * 2, n + extra * 2), np.float32)
    for j in range(len(dt)):
        centre = (round(extra + n * g[j, 0]), round(extra + n * g[j, 1]))
        r = radius[j]
        v = strength[j]
        cv2.circle(x, centre, round(r), v, 1, cv2.LINE_AA)
        if r > 7:
            cv2.circle(x, centre, round(r - 4), v * 0.47, 1)
    x = cv2.GaussianBlur(x, (0, 0), 1.23 * n / 1024)
    x[extra : 2 * extra, :] += x[n + extra :, :]
    x[n : n + extra, :] += x[:extra, :]
    x[:, extra : 2 * extra] += x[:, n + extra :]
    x[:, n : n + extra] += x[:, :extra]
    x = x[extra : n + extra, extra : n + extra]
    wave = np.zeros((n, n, 4), "f")
    for i, k in enumerate([1, 0]):
        wave[:, :, i] = np.roll(x, 1, axis=k) - np.roll(x, -1, axis=k)
    s.tex("ripples", wave)
    s.camera.pools(s.surfaces["ripples"])
