"""What the last customers left at the club, and the street the doors open onto."""

from PIL import Image, ImageDraw
import numpy as np
from math import pi, tau, cos, sin
from .studio import v, Z, Y, T, RX, RY, RZ, normal, faces
from .enamel import disk, fit, swallow, sign, nameplate, polygon

FLOOR = -0.981


def printshop(s):
    for i in range(3):
        w, h = 680, 895
        paper = ("#e8b869", "#92b98d", "#c34b38")[i]
        ink = ("#183834", "#284847", "#a73123")[i]
        red = ("#962c1a", "#8f2d15", "#2a3c37")[i]
        im = Image.new("RGB", (w, h), paper)
        d = ImageDraw.Draw(im)
        if i != 2:
            d.rectangle((17, 17, w - 17, h - 17), outline=ink, width=7)
            d.rectangle((29, 29, w - 29, 168), fill=ink)
            fit(d, (52, 47, w - 104, 99), ("夏季夜赛", "南港杯")[i], "brush", paper, space=16)
            # Roller-printed graphic. A return has left an ink trail.
            for j in range(10):
                x, y, r = 288 + j * 21, 511 - j * 21, 96 + 3 * j
                disk(d, (x, y), r, None, red, 5)
            disk(d, (498, 301), 111, red)
            polygon(d, [(46, 716), (269, 311), (590, 680), (292, 442)], ink)
            swallow(d, 291, 472, 186, paper, 1, -0.376)
            disk(d, (128, 278), 83, ink)
            fit(d, (67, 214, 123, 122), "夜" if not i else "赛", "ming", paper)
            for j in range(6):
                d.line((44, 573 + 16 * j, 223 - j * 13, 573 + 16 * j), fill=red, width=5)
            fit(d, (33, 699, w - 66, 88), "双 燕 球 社", "han", red, space=18)
            fit(d, (33, 803, w - 66, 47), "NAN KONG   /   TWIN SWALLOW", "press", ink, space=7)
        else:
            d.rectangle((16, 18, w - 16, h - 19), outline="#ffd58d", width=7)
            fit(d, (41, 55, w - 82, 212), "招  工", "ming", "#f8d897")
            fit(d, (38, 305, w - 76, 124), "机械手优先", "han", "#ffc893")
            fit(d, (60, 500, w - 120, 78), "包 电 ・ 轮 班", "ming", ink)
            for j in range(5):
                d.line((33, 614 + j * 42, w - 44, 614 + 42 * j), fill=ink, width=6)
            for j in range(26):
                d.line((49 + j * 24, 755, 49 + j * 24, 877), fill=ink, width=4)
        sign(s, "flyer" + str(i), im, wear=0.91, metal=0.031, rough=0.83, spec=0.49)
    # Speech-sized cards. A few small iron warnings and an apartment number.
    for k, text, back, c in [
        ("nr", "68", "245054", "dff5dc"),
        ("mendo", "小修", "e4bd8d", "561d1b"),
        ("openTom", "明早见", "133335", "fcda89"),
        ("rt", "收旧电器", "ae4628", "ffeeaa"),
        ("lane", "银 沙 里", "255c4e", "e7ce94"),
        ("late", "夜宵", "8d2617", "f5b382"),
        ("share", "对 抗 赛", "ca833e", "3a2c22"),
    ]:
        h = 300
        w = 93 + len(text) * 199
        im = Image.new("RGB", (w, h), "#" + back)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((10, 10, w - 11, h - 11), radius=23, outline="#" + c, width=7)
        if k == "openTom":
            fit(d, (25, 24, w - 50, h - 89), text, "pen", "#" + c)
            fit(d, (75, 241, w - 150, 26), "SEE YOU IN THE MORNING", "press", "#e5c398", space=7)
        else:
            fit(d, (25, 22, w - 50, h - 44), text, "han", "#" + c)
        sign(s, k, im, metal=0.19, wear=0.82, rough=0.47)
    # Hand-cut strokes are unevenly spaced. They face out from the dark stall.
    im = Image.new("RGB", (900, 283), "#244941")
    d = ImageDraw.Draw(im)
    fit(d, (30, 17, 827, 198), "双燕球社", "brush", "#efc98b", space=17)
    fit(d, (20, 227, 860, 31), "TWIN SWALLOW • RALLY ROOM", "press", "#da985c", space=6)
    sign(s, "hand", im, metal=0.16, wear=0.85, rough=0.54)


def scatter_palette(s):
    for name, co, rr, mm in [
        ("redPVC", "ad3221", 0.31, 0.111),
        ("jadePVC", "206467", 0.29, 0.13),
        ("bamboo", "926135", 0.47, 0.16),
        ("latte", "a78b62", 0.529, 0.096),
        ("pages", "afaa91", 0.622, 0.052),
        ("straw", "503620", 0.7, 0.18),
        ("rope", "ab9565", 0.69, 0.23),
        ("redrope", "8b3820", 0.56, 0.15),
        ("okra", "456631", 0.39, 0.2),
        ("leaf", "153d2a", 0.419, 0.124),
        ("stem", "374724", 0.475, 0.036),
        ("smart", "362f30", 0.42, 0.14),
        ("garbage", "1c2328", 0.37, 0.079),
        ("silk", "362434", 0.62, 0.09),
        ("canopyred", "933228", 0.27, 0.145),
        ("bluecheck", "1f4054", 0.27, 0.28),
        ("feltblue", "173045", 0.63, 0.1),
        ("mocca", "422b22", 0.54, 0.28),
    ]:
        s.coat(name, co, rough=rr, metal=mm, age=0.9, size=0.339, bump=0.212, kind=3 if mm > 0.103 else 0)
    s.coat("oilskin", "526067", rough=0.28, metal=0.13, age=1, size=0.348, opacity=0.61)
    s.coat("lantern", "d65b2b", (1.711, 0.214, 0.053), rough=0.56, metal=0.012, age=0.79, size=0.558)
    s.coat("bulb", "fff0b3", (7.08, 4.48, 1.226), rough=0.25, age=0.3)
    s.coat("carrot", "ffaf5c", (0.147, 0.062, 0.021), rough=0.48, age=0.66, size=0.383)
    printshop(s)


def stool(s, x, y, z, colour, yaw, full=True):
    with s.group(xform=T(x, y, z) @ RZ(yaw)):
        # Stackable ring stools.
        s.cyl((0, 0, 0.423), 0.142, 0.032, colour, 0.012, k=44)
        s.ring((0, 0, 0.435), 0.134, 0.0064, colour, k=44)
        s.ring((0, 0, 0.422), 0.143, 0.0027, "pump", k=48)
        s.box((0, 0, 0.439), (0.079, 0.019, 0.001), "black", 0.002)
        for j in range(4):
            a = (j + 0.5) * pi / 2
            p = v(cos(a), sin(a), 0)
            s.box(p * 0.122 + Z * 0.214, (0.033, 0.049, 0.413), colour, 0.007, RZ(a) @ RY(-0.145))
            s.box(p * 0.151 + Z * 0.013, (0.044, 0.054, 0.027), "wire", 0.006, RZ(a))
            if full:
                s.box(p * 0.137 + Z * 0.217, (0.003, 0.011, 0.402), colour, 0.0014, RZ(a) @ RY(-0.145))
                s.box(p * 0.117 + Z * 0.366, (0.033, 0.078, 0.098), colour, 0.006, RZ(a) @ RY(-0.192))
        s.ring((0, 0, 0.113), 0.136, 0.014, colour, k=36, j=7)


def posters(s):
    for i, x in enumerate((-0.758, -1.034, -1.33, 1.277)):
        with s.group(xform=T(x, -0.079, 0.121 - 0.044 * cos(i * 2)) @ RY(0.179 * cos(i * 4))):
            s.box((0, 0, 0), (0.339, 0.017, 0.43), "pages", 0.005)
            s.panel((0, -0.01, 0), (0.338, 0.429), "flyer" + str(i % 2))
            for j in (-1, 1):
                s.box((j * 0.135, -0.012, 0.179), (0.041, 0.0016, 0.094), "sash", 0.00046, RY(-0.406 * j))
    for j in range(-5, 6):
        if j == 0:
            continue
        x = 3.889 * j + (1 if j % 2 else -1) * 0.921
        for i in range({-1: 2, 1: 0, -2: 0, 2: 1}.get(j, 1 + (j % 2))):
            z = 0.199 + 0.075 * sin(j * 0.9 + i * 1.7)
            a = 0.161 * cos(j * 2.41 + i)
            s.panel(
                (x + 0.264 * i * (-1 if j % 2 else 1), -0.231 - 0.014 * i, z),
                (0.413, 0.534),
                "flyer" + str((j + i) % 3),
                RY(a) @ RX(pi / 2),
            )
            if i % 2:
                s.panel((x + 0.132 * i, -0.264, z - 0.302), (0.296, 0.112), "rt", RY(-a) @ RX(pi / 2))


def cabinet(s, x, y, z, w, h):
    with s.group(xform=T(x, y, z)):
        s.box((0, 0, 0), (w, 0.171, h), "pump", 0.025)
        s.box((0, -0.084, 0.021), (w - 0.039, 0.024, h - 0.061), "chest", 0.012)
        for i in range(2):
            x0 = (i - 0.5) * w * 0.414
            s.box((x0, -0.102, h * 0.179), (w * 0.31, 0.043, h * 0.264), "nightwall", 0.011)
            s.cyl((x0, -0.128, h * 0.185), w * 0.101, 0.056, "verdig", 0.006, RX(pi / 2))
            s.cyl((x0, -0.159, h * 0.185), w * 0.079, 0.013, "porcelain", 0.003, RX(pi / 2))
            s.box((x0, -0.17, h * 0.204), (w * 0.094, 0.011, 0.018), "iron", 0.002)
            s.box((x0, -0.167, h * 0.153), (0.013, 0.008, 0.006), "reelight", 0.003)
        for j in range(6):
            s.box((0, -0.096, -0.059 - j * 0.018), (w * 0.69, 0.028, 0.009), "black", 0.001)
        for j in range(5):
            t = (j - 2) * w * 0.144
            s.rod((t, 0, -0.5 * h), (t, 0, -h * 0.5 - 0.091), 0.014, "zinc", 9)
            s.tube(
                [
                    (t, 0, -h * 0.5 - 0.062),
                    (t, 0.024, -h * 0.5 - 0.171),
                    (t, 0.062, -h * 0.5 - 0.215),
                    (t, 0.252, -h * 0.5 - 0.273),
                ],
                0.009,
                "wire",
                7,
            )


def crate(s, x, y, z, r, style="bamboo", bottle=False):
    with s.group(xform=T(x, y, z) @ RZ(r)):
        s.box((0, 0, 0.02), (0.491, 0.324, 0.043), style, 0.01)
        for k in (-1, 1):
            for i in (-1, 1):
                s.box((k * 0.229, i * 0.147, 0.157), (0.037, 0.037, 0.297), style, 0.005)
            for i in range(7):
                s.box((k * 0.231, (i - 3) * 0.044, 0.157), (0.011, 0.012, 0.294), style, 0.002)
            for i in range(10):
                s.box(((i - 4.5) * 0.05, k * 0.15, 0.157), (0.019, 0.009, 0.297), style, 0.002)
            for j in range(5):
                s.box((k * 0.228, 0, 0.061 + 0.059 * j), (0.026, 0.312, 0.024), style, 0.005)
                s.box((0, k * 0.15, 0.061 + 0.059 * j), (0.481, 0.024, 0.024), style, 0.004)
            s.box((0, k * 0.161, 0.139), (0.292, 0.008, 0.089), "moss", 0.004)
            s.panel((0, k * 0.167, 0.14), (0.271, 0.072), "hand", RZ(0 if k == -1 else pi) @ RX(pi / 2))
        if bottle:
            for j in range(5):
                for u in range(3):
                    if (u + j) % 6:
                        x = -0.167 + j * 0.083
                        y = -0.084 + u * 0.084
                        s.spin(
                            (x, y, 0.04),
                            [
                                (0.03, 0),
                                (0.034, 0.004),
                                (0.034, 0.168),
                                (0.033, 0.206),
                                (0.015, 0.24),
                                (0.015, 0.294),
                                (0.018, 0.302),
                            ],
                            "lampglass",
                            k=16,
                        )
                        s.cyl((x, y, 0.152), 0.0345, 0.093, "porcelain", 0.002, k=14)
                        s.cyl((x, y, 0.336), 0.017, 0.012, "ear", 0.002, k=16)


def grass(s, x, y, z, h, style="mocca", j=4):
    g = np.random.default_rng(4116 + j)
    with s.group(xform=T(x, y, z)):
        s.spin(
            (0, 0, 0),
            [
                (0.111 * h, 0),
                (0.115 * h, 0.019 * h),
                (0.143 * h, 0.243 * h),
                (0.161 * h, 0.246 * h),
                (0.159 * h, 0.269 * h),
                (0.127 * h, 0.27 * h),
            ],
            style,
            k=32,
        )
        s.cyl((0, 0, h * 0.268), h * 0.137, h * 0.043, "straw", 0.009, k=28)
        for i in range(33):
            a = j + i * 2.39996
            span = h * (g.uniform(0.039, 0.45))
            radius = h * g.uniform(0.017, 0.052)
            length = (1.0 - span / h) * h * g.uniform(0.62, 0.96)
            p = v(cos(a), sin(a), 0)
            t = v(-sin(a), cos(a), 0)
            blade = []
            axis = []
            orient = g.uniform(-0.7, 0.7)
            for u in np.linspace(0.01, 0.999, 12):
                q = (
                    0.266 * h + length * (u + 0.22 * sin(u * pi) - 0.571 * span / h * u * u)
                ) * Z + p * span * (u**1.6 + 0.113)
                n = normal(p * (1 - u) - Z * u * 0.66 + t * orient)
                r = radius * (0.092 + sin(u * pi) ** 1.2)
                blade.extend([q - t * r - n * r * 0.23, q, q + t * r - n * r * 0.31])
                axis.extend([n + t * 0.336, n, n - t * 0.27])
            s.raw(blade, faces(12, 3), normal(axis), ("okra", "leaf", "stem")[g.integers(3)])
            if i % 2:
                s.tube(np.array(blade).reshape(-1, 3, 3)[:8, 1], 0.0029 * h, "stem", 5)


def umbrella(s, p, a, col):
    with s.group(xform=T(p) @ RY(a)):
        s.cyl((0, 0, 0.423), 0.008, 0.846, "zinc", 0.002, k=16)
        s.tube(
            [(0.051 * (1 - cos(q)), 0, 0.854 + 0.051 * sin(q)) for q in np.linspace(0, pi * 1.28, 33)],
            0.012,
            "bamboo",
            10,
        )
        s.cyl((0, 0, 0.856), 0.014, 0.064, "mocca", 0.004)
        a, b = np.meshgrid(np.linspace(0, tau, 89), np.linspace(0, 1, 27))
        ang = a + 0.24 * b + 0.22 * np.sin(b * pi)
        z = 0.078 + b * 0.64 - 0.031 * b**3 * np.sin(a * 8)
        r = 0.009 + 0.059 * b + 0.015 * np.cos(8 * a) * b - 0.034 * np.exp(-(((b - 0.77) / 0.05) ** 2))
        v0 = np.dstack((r * np.cos(ang), r * np.sin(ang), z))
        n = normal(np.cross(np.gradient(v0, axis=1), np.gradient(v0, axis=0)))
        s.raw(v0, faces(*a.shape), n, col)
        for i in range(8):
            s.tube(v0[:, 11 * i], 0.0024, "mill", 6)
        s.cyl((0, 0, 0.575), 0.041, 0.025, "leather", 0.004, k=20)


def broom(s, x, y, z):
    with s.group(xform=T(x, y, z) @ RY(-0.31) @ RX(-0.1)):
        s.cyl((0, 0, 0.689), 0.018, 1.31, "bamboo", 0.005, k=16)
        for i in range(8):
            s.cyl((0, 0, 0.261 + i * 0.118), 0.019, 0.017, "rattan", 0.003, k=18)
        for j in range(38):
            s.rod(
                (0.026 * cos(j * 1.61), 0.013 * sin(j), 0.274),
                (0.14 * cos(j * 1.61), 0.049 * sin(2 * j), 0.003),
                0.008,
                "straw" if j % 2 else "latte",
                7,
            )
        s.cyl((0, 0, 0.241), 0.052, 0.053, "redrope", 0.004, k=20)


def pocket(s):
    scatter_palette(s)
    posters(s)
    # For the last seat, a red and a green stool have been stacked together.
    for j in range(3):
        stool(s, -0.778, -0.577, FLOOR + j * 0.08, ["jadePVC", "redPVC", "jadePVC"][j], 0.164 + 0.011 * j)
    stool(s, -1.182, -0.684, FLOOR, "redPVC", -0.413)
    s.cyl((-1.182, -0.684, -0.48), 0.057, 0.122, "porcelain", 0.009)
    s.ring((-1.182, -0.684, -0.421), 0.056, 0.004, "greenIron")
    s.ring((-1.251, -0.689, -0.48), 0.036, 0.007, "porcelain", RX(pi / 2), k=23)
    s.cyl((-1.182, -0.684, -0.42), 0.052, 0.001, "leather")
    cabinet(s, -1.374, -0.493, 0.654, 0.395, 0.52)
    s.box((-1.379, -0.301, 0.717), (0.465, 0.315, 0.789), "bulwark", 0.026)
    from . import shingle

    shingle.plate(s)
    grass(s, -1.43, -0.409, FLOOR, 0.967)
    crate(s, 0.861, -0.428, FLOOR, -0.064, "redPVC", False)
    crate(s, 0.855, -0.429, FLOOR + 0.311, 0.028, "jadePVC", True)
    grass(s, 1.31, -0.276, FLOOR, 1.397, "bamboo", 18)
    s.spin(
        (1.259, -0.737, FLOOR),
        [(0.115, 0), (0.147, 0.412), (0.139, 0.429), (0.123, 0.444), (0.117, 0.142)],
        "greenIron",
        k=34,
        cap=False,
    )
    s.ring((1.259, -0.737, FLOOR + 0.439), 0.133, 0.009, "nickel")
    for i in range(3):
        umbrella(
            s,
            (1.242 + i * 0.016, -0.719 + cos(i * 3.5) * 0.045, FLOOR + 0.063 + i * 0.061),
            [0.156, -0.061, -0.147][i],
            ["canopyred", "silk", "bluecheck"][i],
        )
    nameplate(s, "nr", (-1.789, -1.087, 0.715), 0.167, 0.105, b=0.006)
    nameplate(s, "lane", (-1.613, -1.131, 1.233), 0.54, 0.15, b=0.007)
    # Covered water pipe, old repair notices, an extension cable at ground level.
    for i in range(1):
        s.rod((1.557, -0.183, -0.984), (1.557, -0.183, 1.411), 0.037, "zinc")
        s.box((1.553, -0.406, 0.976), (0.182, 0.456, 0.292), "infra", 0.019)
        s.cyl((1.551, -0.628, 0.966), 0.068, 0.081, "zinc", 0.008, RX(pi / 2), k=24)
        s.cyl((1.549, -0.667, 0.963), 0.057, 0.043, "moss", 0.008, RX(pi / 2), k=24)
        s.box((1.524 - i * 0.228, -0.634, 0.937), (0.082, 0.027, 0.019), "cautionStripe", 0.004, RY(0.22))
    for side in (-1, 1):
        for i in range(3):
            p = [
                (
                    side * (0.501 + 1.124 * t),
                    -0.33 - 0.193 * sin(6 * t + i * 0.23),
                    FLOOR + 0.013 + 0.006 * i,
                )
                for t in np.linspace(0, 1, 52)
            ]
            s.tube(p, 0.01, "wire", 7)


def bicycle(s, p, angle, c="greenIron"):
    with s.group(xform=T(p) @ RZ(angle)):
        with s.group(xform=T(0, 0, -0.023) @ RX(-0.181)):
            for i in (-1, 1):
                x = i * 0.509
                s.ring((x, 0, 0.342), 0.325, 0.019, "boot", RX(pi / 2), k=70)
                s.ring((x, 0, 0.342), 0.298, 0.011, "nickel", RX(pi / 2))
                s.cyl((x, 0, 0.342), 0.032, 0.156, "oxide", 0.007, RX(pi / 2), k=18)
                for j in range(27):
                    a = j * tau / 27
                    s.rod(
                        (
                            x + 0.027 * cos(a + 0.79),
                            0.043 * (-1 if j % 2 else 1),
                            0.342 + 0.027 * sin(a + 0.79),
                        ),
                        (x + 0.295 * cos(a), 0, 0.342 + 0.295 * sin(a)),
                        0.002,
                        "raincap",
                        5,
                    )
                s.tube(
                    [(x + 0.361 * cos(t), 0, 0.34 + 0.361 * sin(t)) for t in np.linspace(0.249, 2.61, 27)],
                    0.018,
                    "zinc",
                    7,
                )
                s.rod((-0.506, 0.061 * i, 0.341), (-0.167, 0.066 * i, 0.779), 0.01, c, 8)
                s.rod((-0.508, 0.063 * i, 0.339), (0, 0.048 * i, 0.328), 0.012, c, 8)
                s.rod((0.51, 0.068 * i, 0.342), (0.374, 0.044 * i, 0.803), 0.013, c, 8)
            hub = v(-0.028, 0, 0.309)
            seat = v(-0.213, 0, 0.889)
            head = v(0.381, 0, 0.793)
            for a, b in (
                (hub, seat),
                (hub, head),
                ((-0.184, 0, 0.79), head),
                ((0.384, 0, 0.671), (0.319, 0, 1.02)),
            ):
                s.rod(a, b, 0.022, c, 10)
            s.box(seat, (0.237, 0.139, 0.068), "leather", 0.027, RY(-0.084))
            s.cyl(hub - Y * 0.053, 0.093, 0.026, "mill", 0.009, RX(pi / 2))
            s.ring(hub - Y * 0.066, 0.084, 0.008, "copper", RX(pi / 2))
            s.box(hub - Y * 0.073, (0.273, 0.037, 0.021), "zinc", 0.007, RY(0.52))
            s.box(hub - Y * 0.114 + v(0.118, 0, -0.066), (0.059, 0.143, 0.019), "wire", 0.004)
            s.tube(
                [
                    (0.249 + 0.105 * cos(t), 0.332 * sin(t), 1.11 - 0.119 * cos(t))
                    for t in np.linspace(-1.86, 1.86, 18)
                ],
                0.016,
                "zinc",
                7,
            )
            s.box((0.381, 0, 0.929), (0.114, 0.137, 0.116), "lampglass", 0.043)
            s.cyl((0.436, 0, 0.928), 0.052, 0.064, "porcelain", 0.009, RY(pi / 2))
            s.box((-0.538, 0, 0.732), (0.384, 0.169, 0.043), "iron", 0.011)
            s.box((-0.62, -0.018, 0.832), (0.233, 0.179, 0.176), "leather", 0.041)
            for j in (-1, 1):
                s.box((-0.619 + j * 0.066, -0.019, 0.925), (0.041, 0.188, 0.018), "rope", 0.003)
                s.rod((-0.483, 0.042 * j, 0.339), (-0.674, 0.07 * j, 0.726), 0.008, "zinc", 6)
                s.rod((0.517, 0.048 * j, 0.618), (0.552, 0.124 * j, 0.943), 0.011, "oxide", 6)
                for k in range(9):
                    s.rod(
                        (0.446 + 0.024 * k, 0.124 * j, 0.889),
                        (0.436 + 0.027 * k, 0.157 * j, 1.087),
                        0.004,
                        "zinc",
                        5,
                    )
            for i in range(4):
                a = 1 + i * 0.042
                s.tube(
                    [(0.536 + 0.123 * cos(t), 0.147 * sin(t), a - 0.104) for t in np.linspace(0, tau, 24)],
                    0.005,
                    "oxide",
                    6,
                )


def burner(s, x, y, angle):
    with s.group(xform=T(x, y, FLOOR) @ RZ(angle)):
        s.box((0, 0, 0.528), (1.36, 0.623, 0.631), "chest", 0.014)
        s.box((0, -0.316, 0.536), (1.265, 0.049, 0.534), "mocca", 0.019)
        s.box((0, -0.357, 0.48), (1.072, 0.051, 0.316), "ear", 0.017)
        nameplate(s, "late", (0, -0.399, 0.498), 0.569, 0.257, b=0.014)
        for i in (-1, 1):
            s.cyl((0.537 * i, 0, 0.151), 0.145, 0.741, "boot", 0.014, RX(pi / 2))
            s.cyl((0.537 * i, -0.341, 0.151), 0.117, 0.106, "zinc", 0.012, RX(pi / 2))
            s.box((0.631 * i, 0.258, 1.171), (0.037, 0.049, 1.661), "bamboo", 0.005)
            s.box((0.631 * i, -0.281, 1.247), (0.042, 0.039, 1.577), "bamboo", 0.005)
            s.box((0.631 * i, 0.061, 1.974), (0.052, 1.166, 0.072), "straw", 0.01)
        s.box((0, 0, 0.852), (1.539, 0.76, 0.056), "zinc", 0.008)
        for j in range(3):
            x = 0.344 * j - 0.32
            s.cyl((x, 0, 1.01), 0.151, 0.284, "raincap", 0.021)
            s.ring((x, 0, 1.146), 0.146, 0.008, "chrome")
            if j != 1:
                s.cyl((x, 0, 1.168), 0.169, 0.044, "zinc", 0.011)
                s.cyl((x, 0, 1.217), 0.036, 0.069, "black", 0.011)
        s.box((0, -0.064, 2.016), (1.721, 1.212, 0.083), "awning", 0.022, RX(0.084))
        s.box((0, -0.631, 1.851), (1.707, 0.066, 0.21), "sash", 0.014)
        s.rod((-0.644, -0.367, 1.776), (0.644, -0.367, 1.776), 0.031, "bulb")
        for j in range(2):
            x = -0.837 + j * 1.671
            s.rod((x, -0.315, 1.559), (x, -0.315, 1.996), 0.011, "iron")
            s.ball((x, -0.315, 1.447), 0.111, "lantern", 36, stretch=(1, 1, 1.622))
            for i in range(9):
                a = (i - 4) * pi / 11
                s.ring((x, -0.315, 1.447 + 0.18 * sin(a)), 0.112 * cos(a), 0.005, "mocca", k=24, j=5)
            for i in (-1, 1):
                s.cyl((x, -0.315, 1.448 + 0.164 * i), 0.046, 0.046, "mill", 0.009, k=18)
        for k in range(9):
            s.box((-0.77 + 0.191 * k, -0.677, 1.849), (0.021, 0.041, 0.211), "mocca")


def cities(s, g):
    # Paired lamps and another dry spot in the far end of the lane.
    burner(s, -5.873, -0.755, 0.056)
    s.light(
        "noodles",
        (-6.46, -1.15, 0.53),
        "ff8f33",
        1.33,
        (-5.223, -1.15, 0.612),
        0.139,
        reach=3.134,
        shadow=0.64,
    )
    for j in range(3):
        stool(s, -4.923 - 0.393 * j, -1.204, FLOOR, "redPVC" if j % 2 else "jadePVC", j * 0.724, False)
    crate(s, -6.811, -0.527, FLOOR, 0.25, "bluecheck", True)
    bicycle(s, (-2.951, -0.816, FLOOR + 0.025), -0.24)
    bicycle(s, (5.576, -0.926, FLOOR + 0.025), -0.02, "epoxy")
    bicycle(s, (2.338, -8.093, FLOOR + 0.025), pi, "zinc")
    for j in (-4, -3, -1, 1, 2, 3):
        x = j * 3.889
        if j in (-3, 2, -1):
            cabinet(s, x - 0.693, -0.393, 0.124, 0.437, 0.418)
        if j != 1:
            crate(
                s,
                x + (0.987 if j == -1 else 0.776),
                -0.95,
                FLOOR,
                j * 0.21,
                "redPVC" if j % 3 else "jadePVC",
            )
        grass(
            s, x + 1.627, -0.641, FLOOR, g.uniform(0.821, 1.337), "mocca" if j % 2 else "greenIron", j + 29
        )
        for u in range(2):
            w = 0.681 - 0.13 * u
            xx = x + 0.82 + u * 0.74
            s.box((xx, -0.563, 2.438), (w, 0.477, 0.473), "chest", 0.044)
            s.box((xx, -0.831, 2.438), (w - 0.069, 0.071, 0.401), "infra", 0.011)
            s.cyl((xx - 0.039, -0.892, 2.439), 0.174, 0.076, "mill", 0.009, RX(pi / 2), k=31)
            for k in range(7):
                s.ring(
                    (xx - 0.039, -0.943, 2.439),
                    0.031 + 0.0198 * k,
                    0.0052,
                    "raincap",
                    RX(pi / 2),
                    k=36,
                    j=4,
                )
            for k in range(7):
                s.box((xx + 0.194, -0.872, 2.307 + k * 0.045), (0.055, 0.044, 0.019), "zinc")
            s.tube(
                [
                    (xx - 0.15, -0.85, 2.244),
                    (xx - 0.19, -0.876, 2.147),
                    (xx - 0.512, -0.695, 2.104),
                    (xx - 0.668, -0.628, 2.437),
                ],
                0.014,
                "wire",
                7,
            )
    for x in (-9.664, 1.991, 9.72):
        y = -0.843
        s.rod((x, y, -0.986), (x, y, 4.61), 0.071, "mill", 12)
        for j in range(11):
            s.cyl((x, y, -0.816 + j * 0.441), 0.079, 0.094, "zinc", 0.004, k=12)
        for j in range(3):
            s.cyl((x, y, -0.793 + j * 0.294), 0.085, 0.143, "cautionStripe", 0.009, k=18)
        s.box((x, y, 0.94), (0.261, 0.251, 0.223), "iron", 0.018)
        s.rod((x, y, 3.691), (x - 0.189, -2.241, 3.826), 0.034, "zinc")
        s.box((x - 0.19, -2.219, 3.761), (0.317, 0.627, 0.146), "chest", 0.042)
        s.box((x - 0.19, -2.22, 3.681), (0.221, 0.566, 0.061), "acid", 0.023)
        s.rod((x - 0.136, -1.777, 3.761), (x, y, 3.292), 0.023, "oxblood")
    # Folded rain covers. A laminated paper strip ties each sack.
    for j in range(14):
        x = g.choice([2.655, 3.124, -4.912, -7.0, 7.59, -10.445]) + g.uniform(-0.21, 0.18)
        y = g.uniform(-1.246, -0.613)
        h = g.uniform(0.211, 0.39)
        s.ball((x, y, FLOOR + h * 0.512), h * 0.5, "garbage", k=20, stretch=(1.21, 1, 1.31))
        s.cyl((x, y, FLOOR + h * 1.13), 0.042, 0.082, "garbage", 0.007, k=8)
        s.cyl((x, y, FLOOR + h * 1.117), 0.047, 0.019, "rope", 0.003, k=11)
    # A few pallet stacks shaded by a fixed wire shelf.
    for j in range(3):
        crate(s, 3.964, -0.896, FLOOR + 0.292 * j, 0.051 * j, ("redPVC", "bluecheck", "bamboo")[j], j == 2)
    broom(s, 4.615, -0.578, FLOOR)
    for j in (-2, 1, 2):
        x = 3.889 * j
        for i in range(4):
            r = x + 0.336 * i - 0.657
            s.box((r, -0.856, FLOOR + 0.236), (0.312, 0.367, 0.477), "pump" if j < 2 else "oxide", 0.017)
            s.box((r, -1.043, FLOOR + 0.26), (0.263, 0.036, 0.29), "zinc", 0.008)
            for k in range(5):
                s.box((r, -1.065, FLOOR + 0.299 - 0.021 * k), (0.193, 0.022, 0.014), "diesel", 0.003)
    # Cable loops, suspended water lines, and a string of rice paper lanterns.
    for i in range(5):
        x = 6.05 + 0.569 * i
        s.rod((x, -1.461, 2.063), (x, -1.461, 1.261), 0.006, "wire")
        s.ball((x, -1.46, 1.286), 0.146, "lantern", k=21, stretch=(1, 1, 1.333))
        for k in range(9):
            a = (k - 4) * pi / 11
            s.ring((x, -1.461, 1.286 + 0.197 * sin(a)), 0.147 * cos(a), 0.006, "mocca", k=24, j=4)
        s.cyl((x, -1.46, 1.083), 0.055, 0.052, "zinc", 0.005, k=8)
    s.rod((5.681, -1.464, 2.069), (8.493, -1.464, 2.069), 0.031, "zinc")
    for i in (-1, 1):
        s.rod((7.086 + 1.401 * i, -1.457, 2.061), (7.086 + 1.401 * i, -0.271, 2.059), 0.027, "oxide")
