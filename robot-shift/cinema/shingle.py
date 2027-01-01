"""The reverse of a hand-lettered OPEN sign under the projecting hood."""

from functools import lru_cache
from math import pi, cos, sin
import numpy as np
from PIL import Image, ImageDraw
from .studio import T, RX, RY, RZ, point, v, Z
from .enamel import fit, nameplate, sign

CENTER = v(-1.172, -0.654, 0.288)
HOOK = v(-1.172, -0.654, 0.612)
R = RY(-0.126)
FACE = T(CENTER) @ R
RINGS = (-0.145, 0.151)
# Two drops in the last bit of rain drumming under the disused awning.
PINGS = (0.67, 0.973)


def plate(s):
    im = Image.new("RGB", (780, 300), "#7b2018")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((11, 11, 768, 288), radius=16, outline="#efe8b3", width=7)
    fit(d, (36, 27, 707, 191), "营业中", "pen", "#f7deab")
    fit(d, (135, 232, 510, 33), "O P E N", "press", "#efca95", space=11)
    sign(s, "openNow", im, metal=0.21, wear=0.71, rough=0.43)
    s.coat(
        "tears",
        "4592a9",
        (0.0007, 0.0027, 0.0058),
        rough=0.106,
        metal=0.05,
        opacity=1.0,
        kind=12,
        spec=1.47,
    )
    s.coat(
        "leak", "6da2ba", (0.033, 0.116, 0.153), rough=0.072, metal=0.06, opacity=1.0, kind=12, spec=1.76
    )
    s.box(HOOK + v(-0.044, 0.045, 0.014), (0.127, 0.035, 0.075), "oxide", 0.004)
    s.rod(HOOK + v(0.0, 0.038, 0.0), HOOK + v(0.0, -0.011, 0.0), 0.0065, "brass", k=20)
    s.cyl(HOOK + v(0.0, -0.012, 0.0), 0.014, 0.006, "iron", 0.001, RX(pi / 2), k=12)
    with s.group("notice"):
        # Opposite sides of one thin steel sign.
        nameplate(s, "openTom", CENTER, 0.462, 0.161, b=0.009, R=R)
        s.panel(CENTER + v(0, 0.0021, 0), (0.462, 0.161), "openNow", R @ RZ(pi) @ RX(pi / 2))
        for i, x in enumerate(RINGS):
            ring = point(FACE, (x, 0.0, 0.094))
            s.ring(ring, 0.0081, 0.00152, "brass", RX(pi / 2), k=33, j=6)
            s.cyl(point(FACE, (x, 0.0, 0.087)), 0.00238, 0.012, "iron", 0.0005, R, k=12)
            s.rod(ring + Z * 0.004, HOOK, 0.00317, "rope", k=9)
            s.cyl(ring + Z * 0.006, 0.004, 0.004, "nickel", 0.00054, k=9)
        # Small enamel blisters with a meniscus on the lower lip.
        g = np.random.default_rng(1793)
        with s.group(xform=FACE):
            for j in range(118):
                x = g.uniform(-0.234, 0.234)
                u = g.integers(0, 7)
                if u < 2:
                    y, z = -0.001, g.normal(-0.0891, 0.00028)
                elif u < 6:
                    y, z = -0.00272, g.uniform(0.064, 0.085)
                else:
                    y, z = -0.00274, g.uniform(-0.074, 0.063)
                r = 0.00037 + g.random() ** 2 * 0.00151
                s.ball((x, y, z), r, "tears", k=11, stretch=(0.91, 0.613, 1.24 if u < 2 else 1.0))
    # These separate instances make short, swept specular streaks.
    for index, x in enumerate(RINGS):
        with s.group("leak" + str(index)):
            s.ball((0.0, 0.0, 0.0), 0.00234, "leak", 32, stretch=(0.84, 0.91, 1.37))
    for j, (r, vel) in enumerate(spray()):
        with s.group("scatter" + str(j)):
            s.ball((0.0, 0.0, 0.0), r, "leak", 12, stretch=(0.93, 0.93, 1.16))


@lru_cache(1)
def spray():
    g = np.random.default_rng(630)
    return [
        (
            g.uniform(0.00031, 0.00114),
            v(g.normal(-0.082, 0.17), -g.uniform(0.04, 0.29), g.uniform(0.287, 0.713)),
        )
        for _ in range(19)
    ]


def swing(t, closed):
    # Very small pendular motion in the draft through the grille.
    k = t if closed else t - 16.0
    dx = 0.017 * cos(4.64 * k + 0.39) + 0.003 * sin(k * 5.3)
    yaw = 0.023 * cos(3.78 * k) if closed else 0.019 * cos(3.78 * k) + pi
    lean = 0.012 * sin(4.51 * k + 0.33)
    return T(HOOK) @ RZ(yaw) @ RX(lean) @ RY(dx) @ T(-HOOK)


def rain(s, ta, tb, closed, shower):
    a, b = swing(ta, closed), swing(tb, closed)
    s.place("notice", a, b)
    s.lit("openNow", 0.029 if closed else 0.28)
    hidden = T(0, 0, -8)
    if not shower:
        for i in range(2):
            s.place("leak" + str(i), hidden)
        for j in range(len(spray())):
            s.place("scatter" + str(j), hidden)
        return
    g = 9.81
    for index, t in enumerate(PINGS):
        p = point(swing(t, True) @ FACE, (-0.132 + 0.005 * index, -0.0015, 0.0896))

        def fall(u):
            age = min(0.0, u - t)
            return T(p - Z * (1.54 * age + 0.5 * g * age * age))

        if t - 0.118 <= 0.5 * (ta + tb) < t:
            s.place("leak" + str(index), fall(ta), fall(tb))
        else:
            s.place("leak" + str(index), hidden)
        for j, (r, vel) in enumerate(spray()):
            if j % 2 != index:
                continue
            if not t <= 0.5 * (ta + tb) < t + 1.84 * vel[2] / g:
                s.place("scatter" + str(j), hidden)
                continue

            def flight(u):
                age = max(0.0, u - t)
                return T(p + age * vel - Z * (0.5 * g * age * age))

            s.place("scatter" + str(j), flight(ta), flight(tb))
