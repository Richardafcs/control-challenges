"""The viaduct and the last local train past the arch."""

from math import pi
import numpy as np
from PIL import Image, ImageDraw
from .studio import T, RX, RY, rgb
from .enamel import fit, sign

LENGTH = 12.26
RUN = 9.72
HEADING = 1
NCARS = 5
DECK = 3.641
RAIL = DECK + 0.559
LEVEL = RAIL + 0.697
AXLE = 2.696


def alloy(s):
    for key, col, r, m in [
        ("girder", "35484c", 0.34, 0.68),
        ("mill", "273335", 0.45, 0.42),
        ("infra", "242c32", 0.37, 0.57),
        ("ballast", "363434", 0.77, 0.23),
        ("oxide", "54372a", 0.57, 0.36),
        ("diesel", "18191b", 0.61, 0.31),
        ("steelBlue", "33576e", 0.264, 0.54),
        ("metro", "bac7ba", 0.26, 0.55),
        ("metrostripe", "177e7b", 0.244, 0.46),
        ("terra", "333031", 0.61, 0.23),
        ("porthole", "1b373d", 0.154, 0.46),
    ]:
        s.coat(
            key,
            col,
            rough=r,
            metal=m,
            age=0.94 if key != "porthole" else 0.37,
            kind=3 if r < 0.45 else 0,
            size=2.46,
            bump=0.161,
        )
    s.coat("railLight", "e8ebdf", (3.52, 4.64, 5.29), rough=0.34, metal=0.18)
    s.coat("tailLight", "cc3016", (6.0, 0.18, 0.01), rough=0.23)
    s.coat("stepLight", "f79644", (1.28, 0.346, 0.043), rough=0.31)
    s.coat("bluehouse", "3ca5b5", (0.06, 0.52, 0.72), rough=0.24)
    s.coat("spectrum", "e5c984", (1.42, 0.54, 0.125), rough=0.31)
    for i, col in enumerate(("fff0ae", "b3ede5", "a3d8df", "7bc2d3", "77c2dd")):
        s.coat(
            "inside" + str(i), rgb(col) * 0.53, rgb(col) * (1.23 if i < 3 else 0.72), rough=0.24, metal=0.15
        )
    w, h = 544, 159
    im = Image.new("RGB", (w, h), "#161519")
    d = ImageDraw.Draw(im)
    fit(d, (12, 12, 143, 137), "末班", "han", "#ff8040", space=3)
    fit(d, (168, 9, 364, 93), "南港环线", "han", "#ffd291")
    fit(d, (166, 112, 357, 32), "NANKONG    LOOP", "mono", "#ffd495", space=2)
    sign(s, "trainlast", im, back="635851", radiance=1.91)


def i_bar(s, p, w, z=0.84):
    x, y, h = p
    for side in (-1, 1):
        s.box((x, y, h + side * (z / 2 - 0.034)), (w, 0.46, 0.074), "infra", 0.009)
        s.box((x, y - 0.15, h + side * (z / 2 - 0.082)), (w, 0.092, 0.032), "girder", 0.006)
    s.box((x, y + 0.028, h), (w, 0.111, z - 0.046), "mill", 0.011)
    for i in np.arange(-w * 0.5 + 0.038, w * 0.5, 0.718):
        s.box((x + i, y - 0.081, h), (0.056, 0.13, z - 0.11), "girder", 0.006)
        if abs(i + x) < 13:
            for j in (-1, 1):
                for k in (-1, 1):
                    s.cyl(
                        (x + i + k * 0.059, y - 0.035, h + j * (z * 0.5 - 0.163)),
                        0.018,
                        0.037,
                        "zinc",
                        0.005,
                        RX(pi / 2),
                        10,
                    )


def overpass(s):
    z = DECK
    s.box((0, 2.23, z - 0.226), (106, 3.875, 0.5), "mill", 0.062)
    s.box((0, 2.71, z + 0.054), (106, 3.24, 0.29), "ballast", 0.018)
    # I-beams and transverse braces, with the wet service sidewalk.
    i_bar(s, (0, 0.291, z - 0.171), 106, 0.896)
    i_bar(s, (0, 3.99, z - 0.186), 106, 0.94)
    for j in np.arange(-39, 39, 1.4):
        s.box((j, 2.29, z - 0.54), (0.16, 3.77, 0.164), "oxide", 0.017)
        s.box((j, 2.29, z - 0.644), (0.336, 3.77, 0.054), "girder", 0.004)
    for i in range(-6, 6):
        x = -4.18 + 8.7 * i
        for y in (1.056, 3.817):
            s.box((x, y, 0.992), (0.639, 0.702, 4.048), "concrete", 0.039)
            s.box((x, y, z - 0.829), (1.313, 0.956, 0.44), "girder", 0.021)
            s.box((x, y, z - 0.669), (1.624, 1.071, 0.204), "infra", 0.026)
            for j in (-1, 1):
                s.box((x + 0.653 * j, y, 2.326), (0.209, 0.433, 1.627), "mill", 0.031, RY(j * 0.686))
            s.box((x, y, 1.978), (0.801, 0.789, 0.162), "oxide", 0.009)
        # Sodium service lamp held just below the flange.
        s.box((x + 0.461, 0.324, z - 0.728), (1.438, 0.271, 0.147), "zinc", 0.028)
        s.rod((x - 0.201, 0.225, z - 0.779), (x + 1.117, 0.225, z - 0.779), 0.037, "spectrum")
    for j in (-1, 1):
        y = AXLE + 0.725 * j
        s.box((0, y, z + 0.455), (105, 0.084, 0.217), "steel", 0.013)
        for u in (-1, 1):
            s.box((0, y, z + 0.45 + u * 0.096), (105, 0.153, 0.045), "nickel", 0.009)
    for i in np.arange(-44, 44, 0.53):
        s.box((i, AXLE, z + 0.269), (0.211, 2.33, 0.144), "terra", 0.012)
    s.box((0, 0.779, z + 0.225), (98, 1.244, 0.118), "girder", 0.013)
    # Low open rails. Two interrupted strips of amber light.
    for k in range(3):
        s.rod((-48, 0.254, z + 0.393 + 0.253 * k), (48, 0.254, z + 0.393 + 0.253 * k), 0.022, "girder", 10)
    for i in np.arange(-38, 38, 1.6):
        s.rod((i, 0.25, z + 0.285), (i, 0.25, z + 0.88), 0.026, "mill", 9)
        if i % 6 < 1.6:
            s.box((i, 0.229, z + 0.673), (0.072, 0.054, 0.113), "stepLight", 0.012)
    # Cantilevers and supply cables.
    for i in range(-4, 5):
        x = i * 12.9 - 2.936
        s.box((x, 0.669, z + 2.81), (0.144, 0.228, 5.29), "mill", 0.013)
        s.box((x, 0.669, z + 1.269), (0.247, 0.276, 1.867), "infra", 0.013)
        s.rod((x, 0.668, z + 4.79), (x, 3.416, z + 4.79), 0.071, "girder")
        s.rod((x, 0.68, z + 3.916), (x, 1.831, z + 4.828), 0.044, "infra")
        for k in range(5):
            s.cyl((x, 2.379, z + 4.75 - 0.095 * k), 0.106, 0.038, "porcelain", 0.009, k=12)
        s.rod((x, 2.376, z + 4.742), (x, 2.376, z + 4.183), 0.023, "black")
        if abs(x) < 27:
            for j in range(3):
                path = [
                    (x + 12.9 * t, 0.326 + j * 0.13, z + 5.02 - 0.131 * j - 0.62 * t * (1 - t))
                    for t in np.linspace(0, 1, 19)
                ]
                s.tube(path, 0.011, "diesel", 6)
    for j in range(2):
        s.rod((-47, 2.347 + j * 0.393, z + 4.198), (47, 2.347 + j * 0.393, z + 4.198), 0.016, "oxide")
    # Trunking under the bridge.
    for k in range(6):
        s.rod(
            (-49, 0.045 - k * 0.036, z - 0.244 + (k % 3) * 0.115),
            (49, 0.045 - k * 0.036, z - 0.244 + (k % 3) * 0.115),
            0.044 if k % 3 else 0.062,
            "mill" if k % 2 else "diesel",
        )
    for j in np.arange(-48, 48, 1.319):
        s.box((j, 0.018, z - 0.125), (0.1, 0.47, 0.558), "infra", 0.022)
        s.box((j, -0.217, z - 0.123), (0.051, 0.112, 0.534), "oxide", 0.009)


def carriage(s, index, g):
    # All cars in the consist move as one on the tangent track.
    w = LENGTH - 0.261
    s.box((0, 0, 1.183), (w, 2.369, 2.376), "steelBlue", 0.124, k=4)
    s.box((0, 0, 1.207), (w - 0.042, 2.41, 2.118), "metro", 0.132)
    s.box((0, 0, 1.386), (w - 0.088, 2.431, 1.156), "porthole", 0.086)
    s.box((0, 0, 0.527), (w - 0.037, 2.436, 0.371), "metrostripe", 0.023)
    s.box((0, 0, 0.463), (w - 0.013, 2.445, 0.084), "oxide", 0.014)
    s.box((0, 0, 0.681), (w - 0.047, 2.445, 0.028), "metro", 0.003)
    s.box((0, 0, 2.376), (w - 0.179, 2.127, 0.246), "infra", 0.107)
    s.box((0, 0, -0.075), (w - 0.212, 2.287, 0.235), "diesel", 0.039)
    for u in (-1, 1):
        s.box((3.41 * u, 0, 2.516), (2.08, 1.679, 0.319), "zinc", 0.047)
        s.box((3.41 * u, -0.824, 2.526), (1.773, 0.076, 0.158), "diesel", 0.011)
        s.box((3.41 * u, 0.0, -0.3), (2.615, 1.847, 0.342), "diesel", 0.072)
        for j in (-1, 1):
            x = u * 3.41 + j * 0.742
            s.cyl((x, 0, -0.308), 0.061, 1.86, "steel", 0.017, RX(pi / 2), 20)
            for k in (-1, 1):
                s.cyl((x, k * 0.723, -0.331), 0.362, 0.187, "steel", 0.019, RX(pi / 2), 34)
                s.cyl((x, k * 0.809, -0.331), 0.247, 0.102, "diesel", 0.015, RX(pi / 2), 24)
            s.cyl((x, -0.922, -0.325), 0.079, 0.26, "oxide", 0.011, RX(pi / 2), 15)
        s.box((u * 5.949, 0, 1.163), (0.24, 2.081, 2.14), "infra", 0.083)
    for i in range(9):
        x = (i - 4) * 1.27
        if i in (1, 7):
            for j in (-1, 1):
                s.box((x + j * 0.314, -1.229, 1.104), (0.618, 0.067, 1.99), "girder", 0.017)
                s.box((x + j * 0.314, -1.257, 1.138), (0.562, 0.045, 1.939), "metalTrain", 0.012)
                s.box(
                    (x + j * 0.314, -1.29, 1.448), (0.442, 0.031, 0.866), "inside" + str(2 + i % 3), 0.025
                )
                s.box((x + j * 0.314, -1.29, 0.696), (0.547, 0.021, 0.258), "metrostripe", 0.003)
                s.box((x + j * 0.314, -1.29, 0.361), (0.546, 0.011, 0.123), "steelBlue", 0.008)
                s.box((x + j * 0.311, -1.29, 0.901), (0.497, 0.009, 0.066), "spectrum", 0.01)
        else:
            s.box((x, -1.197, 1.398), (1.151, 0.084, 0.982), "diesel", 0.041)
            c = "inside" + str(g.integers(5))
            s.box((x, -1.242, 1.408), (1.048, 0.036, 0.853), c, 0.018)
            # Reflected upper fluorescents and chair backs, visible through the glazing.
            s.box((x, -1.264, 1.746), (0.952, 0.021, 0.028), "railLight", 0.008)
            s.box((x, -1.267, 1.567), (1.049, 0.028, 0.023), "girder", 0.009)
            if i % 2:
                s.box((x - 0.12, -1.269, 1.373), (0.022, 0.032, 0.821), "mill", 0.006)
            for k in range(2):
                dx = x - 0.245 + k * 0.49
                s.box((dx, -1.27, 1.036), (0.38, 0.027, g.uniform(0.15, 0.341)), "greenIron", 0.012)
            s.box((x - 0.604, -1.199, 1.391), (0.072, 0.084, 1.146), "steelBlue", 0.017)
    for k in range(9):
        s.box((0.099 * k - 0.436, -1.238, 0.244), (0.068, 0.023, 0.1), "bluehouse", 0.007)
    for x in (-5.41, 3.47):
        s.box((x, -1.235, 2.11), (0.925, 0.059, 0.266), "diesel", 0.021)
        s.panel((x, -1.268, 2.11), (0.864, 0.212), "trainlast")
    for j in (-1, 1):
        s.box((j * 5.582, 0, 0.028), (0.172, 2.517, 0.14), "metalTrain", 0.024)
        s.box(
            (j * 5.84, -1.168, 0.743), (0.104, 0.129, 0.206), "railLight" if j > 0 else "tailLight", 0.037
        )
    if index in (0, NCARS - 1):
        side = 1 if not index else -1
        s.box((6.052 * side, 0, 1.116), (0.311, 2.31, 2.21), "steelBlue", 0.105)
        for j in (-1, 1):
            s.box((6.206 * side, 0.516 * j, 1.458), (0.058, 0.952, 1.063), "porthole", 0.026)
            s.cyl((6.23 * side, 0.747 * j, 0.68), 0.139, 0.139, "black", 0.025, RY(pi / 2))
            s.cyl(
                (6.28 * side, 0.747 * j, 0.68),
                0.11,
                0.143,
                "railLight" if side > 0 else "tailLight",
                0.044,
                RY(pi / 2),
            )
        s.box((6.262 * side, 0, 2.058), (0.078, 1.382, 0.195), "stepLight", 0.023)
    else:
        s.box((6.147, 0, 1.107), (0.364, 2.061, 2.181), "diesel", 0.046)
        for k in range(4):
            s.box((6.024 + 0.079 * k, 0, 1.057), (0.049, 2.246, 2.055), "infra", 0.009)


def locomotive(s):
    alloy(s)
    s.coat("metalTrain", "a2adad", rough=0.24, age=0.77, metal=0.7, size=1.519)
    overpass(s)
    g = np.random.default_rng(775)
    with s.group("train"):
        for j in range(NCARS):
            with s.group(xform=T(-LENGTH * (j + 0.5), AXLE, LEVEL)):
                carriage(s, j, g)
    s.light("rush", (1.0, -2.0, 5.151), "caf9ed", 3.04, (5.0, -2.0, 5.151), r=0.49, reach=8.19, shadow=0.75)
    s.light(
        "warn",
        (-NCARS * LENGTH - 3.0, -1.5, 5.08),
        "ff2d21",
        2.84,
        (-NCARS * LENGTH - 1.0, -1.5, 5.08),
        r=0.45,
        reach=7.66,
        shadow=0.65,
    )


def train(s, t0, t1):
    def pos(t):
        return T(t * RUN)

    s.place("train", pos(t0), pos(t1))
    dx = 0.5 * (t0 + t1) * RUN
    for k in ("rush", "warn"):
        lane = s.lamps[s.practicals[k]]
        lane[0] += dx
        lane[3] += dx
        s.power(k, float(abs((lane[0] + lane[3]) * 0.5) < 32))
