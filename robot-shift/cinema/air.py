"""Art direction for the logged 16 ms bursts.

The measured impulse is applied at the ball in rally.plant. A small bank of
valves and condensation make its lateral sign legible on film. The vapour
is a visualization, not a calculation of air flow or a policy observation.
"""

from functools import lru_cache
import numpy as np
from .studio import RX, v, V, pi

BRACKET = 0.0737
LONG = 0.029
HEIGHT = 0.0055
LED = ("port", "starboard")


def install(s):
    for mat in LED:
        s.coat(mat, "92f6ff", (1.6, 6.0, 6.2), rough=0.25, age=0.16)
    with s.group("gate"):
        for side, mat in zip((-1, 1), LED):
            z = HEIGHT
            s.box((0, BRACKET * side, z), (0.061, 0.005, 0.008), "iron", 0.0014)
            s.box((0, 0.069 * side, z), (0.017, 0.008, 0.011), "gatebody", 0.0016)
            s.box((0, 0.065 * side, z), (0.009, 0.005, 0.009), mat, 0.0008)
            for u in (-1, 1):
                x = LONG * u
                s.rod(
                    (0, side * (BRACKET + 0.002), z + 0.001),
                    (x, side * (BRACKET + 0.002), z + 0.001),
                    0.00165,
                    "copper",
                    k=12,
                )
                s.rod(
                    (0, side * (BRACKET + 0.002), z - 0.0022),
                    (x, side * (BRACKET + 0.002), z - 0.0022),
                    0.00096,
                    "chrome",
                    k=10,
                )
                s.box((u * 0.014, side * (BRACKET - 0.0029), z), (0.021, 0.00123, 0.0024), mat, 0.00026)
                s.box(
                    (u * 0.013, side * (BRACKET + 0.0031), z), (0.0043, 0.0024, 0.0081), "chrome", 0.00046
                )
                r = RX(0.5 * pi)
                for y, b, h, paint in [
                    (0.077, 0.0058, 0.007, "iron"),
                    (0.0798, 0.0046, 0.002, "brass"),
                    (0.074, 0.0061, 0.003, mat),
                    (0.071, 0.0056, 0.004, "copper"),
                    (0.067, 0.0049, 0.004, "nickel"),
                    (0.0647, 0.0049, 0.0014, mat),
                    (0.0632, 0.0047, 0.002, "brass"),
                    (0.06223, 0.0039, 0.00035, "black"),
                ]:
                    s.cyl((x, side * y, z), b, h, paint, 0.00041, r, k=24 if paint != "copper" else 6)
                s.ring((x, side * 0.0622, z), 0.00288, 0.00029, "copper", r, k=32, j=6)
                # Tiny amber-tinted switchcase at the same side of both lips
                s.cyl((x + u * 0.0054, side * 0.077, z), 0.0021, 0.002, "nickel", 0.00031, RX(pi / 2), k=8)
                s.box((u * 0.00433, side * 0.0622, z), (0.0012, 0.0035, 0.024), mat, 0.00034)
                for j in (-1, 1):
                    s.box(
                        (u * 0.00404, side * 0.0623, z + j * 0.016),
                        (0.0007, 0.003, 0.0019),
                        "brass",
                        0.00024,
                    )


def active(q, start, end):
    if q is not None:
        for j, (time, dv) in enumerate(q.gusts):
            if time - 0.13 <= end and start < time + 0.17:
                yield j, time, dv


def illuminate(s, q, start=0.0, end=0.0):
    voltage = [0.005, 0.005]
    for _, time, dv in active(q, start, end):
        dt = (start + end) * 0.5 - time
        if dt < -0.00001 and end < time:
            continue
        voltage[int(dv[1] < 0)] += 0.97 * np.exp(-max(dt - 0.016, 0.0) * 44)
    for name, power in zip(LED, voltage):
        s.lit(name, power)


@lru_cache(32)
def random(seed):
    g = np.random.default_rng(seed)
    n = 1245
    t = g.uniform(0, 0.016, n)
    width = g.uniform(0.4, 1.5, n)
    grain = g.random(n)
    a = g.normal(size=(n, 2))
    r = g.uniform(0.00016, 0.00081, n)
    r = np.where(grain > 0.8, r * 0.23, r * 1.6)
    rate = g.uniform(0.613, 1.279, n)
    light = np.clip(g.normal(0.5, 0.23, n), 0.14, 0.816)
    return t, width, grain, a, r, rate, light


def vapour(s, img, cam, q, start, end, strength=1.0):
    """A small jet of luminous condensate at the exit, lit by the valve."""
    if q is None:
        return img
    for index, time, dv in active(q, start, end):
        if end <= time or start > time + 0.107:
            continue
        j = round(time * 500)
        up = -np.sign(dv[1])
        side = np.sign(q.pose[j, -1, 0])
        g = q.gate[j]
        org = v(side * LONG, g[0] + 0.062 * up, g[1] + HEIGHT)
        births, width, grain, diam, r, rate, light = random(661 + index)

        def paths(t):
            age = np.maximum(0, t - time - births)
            # Fast leading edge with a turbulent, evaporating tail.
            drift = (1.0 - np.exp(-age * 68)) * rate
            y = org[1] - up * drift * 0.093
            spread = 0.0018 + (0.011 * drift + age * 0.117) * width
            x = org[0] + diam[:, 0] * spread + side * drift * 0.004
            z = org[2] + diam[:, 1] * spread * 0.79 + age**2 * 2.8 - drift * 0.009
            return np.column_stack((x, y, z))

        a = paths(start)
        b = paths(end)
        t = (start + end) * 0.5
        age = np.maximum(0, t - time - births)
        live = np.clip((end - time - births) / max(0.000001, end - start), 0, 1)
        k = live * np.clip(1 - age / 0.089, 0, 1) ** 2.13
        # A few larger airborne flecks glint in the core.
        rad = r * (1 + age * 16.7)
        vel = np.where(grain > 0.8, 1.46, 0.088) * k * width
        keep = vel > 0.0001
        if np.any(keep):
            data = np.column_stack([a, b, rad, vel, light, -np.ones_like(light)])[keep]
            c = V(cam) if np.ndim(cam) == 2 else np.stack([cam, cam])
            tx = s.camera.rain(
                np.ascontiguousarray(img[:, :, 3]),
                np.array(c, np.float32),
                np.array(data, dtype="f"),
                float(strength),
            )
            img = img.copy()
            img[:, :, :3] += tx
    return img
