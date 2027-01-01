"""Night in the old industrial quarter. Set built around the travelling camera."""

from math import cos, sin, tau, pi
from functools import lru_cache
import numpy as np
import cv2
from .studio import I, T, RX, RY, RZ, rgb
from .enamel import bolt, sign
from .neon import neon_palette, arcade, blade, lightbox, drawn_text, lightprint
from . import booth, meter, iris, weather, elevated, things

PAVE = -0.98
ROAD = PAVE - 0.107
EDGE = -1.413
SLATS = -1.057


@lru_cache(2)
def fabric(m=1024):
    g = np.random.default_rng(714919)

    # Vertical chloride staining and salt courses.
    def roll(h, w):
        arr = g.standard_normal((h, w), dtype="f")
        return cv2.resize(np.tile(arr, (2, 2)), (2 * m, 2 * m), interpolation=cv2.INTER_CUBIC)[
            m // 2 : m + m // 2, m // 2 : m + m // 2
        ]

    coarse = roll(7, 17) * 0.106 + roll(18, 38) * 0.071 + roll(41, 39) * 0.05 + roll(96, 121) * 0.064
    run = roll(4, 71) * 0.043 + roll(7, 249) * 0.038 + roll(2, 717) * 0.054
    p = np.clip(0.74 + coarse + run + roll(768, 768) * 0.076, 0.0, 1.23)
    x = np.arange(m, dtype="f")
    stain = 0.5 + 0.067 * roll(5, 16)
    p *= 1.0 - 0.469 * np.exp(-x[:, None] / (0.09 * m)) * stain
    luma = np.stack((p - 0.06 * run, p + 0.12 * run, p + 0.15 * run), axis=-1)
    return np.clip(luma, 0.0, 1.25)


def surface(s):
    s.tex("plaster", fabric())
    for name, c, rough, metal in [
        ("concrete", "777373", 0.64, 0.11),
        ("stucco", "434942", 0.61, 0.09),
        ("coat", "333435", 0.45, 0.35),
        ("porch", "503d37", 0.47, 0.28),
        ("mortar", "302c26", 0.63, 0.04),
        ("skyline", "354550", 0.63, 0.05),
        ("chest", "677877", 0.55, 0.37),
        ("linen", "e1d5ac", 0.65, 0.06),
        ("awning", "7f3126", 0.47, 0.29),
        ("ash", "292830", 0.56, 0.13),
        ("orangePeel", "99401c", 0.39, 0.52),
        ("moss", "325047", 0.45, 0.46),
        ("bulwark", "233136", 0.412, 0.46),
        ("shutterIron", "546061", 0.384, 0.53),
        ("raincap", "8f8a78", 0.316, 0.52),
        ("shutterRust", "5c3c2e", 0.41, 0.52),
        ("pump", "5d6963", 0.343, 0.44),
        ("sandwich", "d49a58", 0.5, 0.14),
    ]:
        s.coat(
            name,
            c,
            rough=rough,
            metal=metal,
            tex="plaster",
            age=1,
            size=1.314,
            bump=0.26,
            kind=3 if rough < 0.54 else 0,
        )
    s.coat("pavement", "423e3b", rough=0.61, metal=0.12, kind=9, age=0.09, size=3.6, reflect=1.0, bump=0.51)
    s.coat("paved", "443d33", rough=0.56, metal=0.13, kind=9, age=0.47, size=5.1, reflect=0.89, bump=0.46)
    s.coat(
        "gutter", "323337", rough=0.615, metal=0.08, kind=9, age=0.64, size=3.81, reflect=0.98, bump=0.329
    )
    s.coat("pool", "1c2327", rough=0.467, metal=0.12, kind=9, age=0.86, size=5.44, reflect=1, bump=0.24)
    s.coat("wetIron", "454342", rough=0.27, metal=0.62, age=0.94, size=0.519, bump=0.192)
    s.coat("sapphire", "111f2b", rough=0.118, metal=0.63, age=0.28, size=2.39)
    s.coat("horizon", "1f2f3c", rough=0.21, metal=0.71, age=0.56, size=1.681)
    s.coat("lampglass", "1b2728", rough=0.143, metal=0.55, age=0.63, size=0.731)
    s.coat("opal", "352024", (0.26, 0.077, 0.062), rough=0.19, metal=0.3, age=0.42, size=0.283)
    s.coat("acid", "dece76", (1.11, 0.879, 0.345), rough=0.42, age=0.53)
    s.coat("town", "69a8c2", (0.13, 0.46, 0.78), rough=0.39, age=0.22)
    s.coat("manganese", "3e3b41", (0.018, 0.091, 0.121), rough=0.34, age=0.63)
    s.coat("halo", "ff6523", (5.31, 0.484, 0.12), rough=0.27, age=0.22)
    s.coat("sodium", "fde7c3", (6.1, 3.79, 0.94), rough=0.28, age=0.57)
    s.coat("fridge", "a4fafc", (1.62, 3.86, 4.51), rough=0.37, age=0.51)
    s.coat("nephrite", "244143", (0.01, 0.148, 0.17), rough=0.23, age=0.66)
    s.coat("travel", "65b5ba", (0.16, 0.35, 0.38), rough=0.49, age=0.51)
    s.coat("cautionStripe", "c98b39", rough=0.41, metal=0.19, age=0.96, kind=3, size=0.7)
    s.coat("nightwall", "26272b", rough=0.45, metal=0.34, age=0.74, size=1.43)
    s.coat("coolant", "1d3942", rough=0.38, metal=0.57, age=0.92, kind=3, size=0.618)
    s.coat("mat", "231819", rough=0.693, age=1, size=0.48)
    s.coat("rattan", "754735", rough=0.54, metal=0.06, age=0.6)
    s.coat("leaves", "315631", rough=0.38, age=0.71, size=0.486)
    for j, col in enumerate(
        ("fad7ab", "9cccd0", "ff9e5d", "e6c4a3", "92a49f", "82bdcf", "c2caca", "ffdbbe")
    ):
        r = rgb(col)
        s.coat(
            "skybox" + str(j),
            r * 0.54,
            r * [0.273, 0.467, 0.1, 0.061, 0.059, 0.116, 0.22, 0.106][j],
            rough=0.28,
            metal=0.18,
            tex="plaster",
        )


def lane(s, g):
    s.box((0, -3.672, ROAD - 0.064), (126.0, 36.0, 0.128), "gutter")
    for side in (-1, 1):
        e = EDGE if side < 0 else -7.91
        # Tile threshold, cracked joints and wet curb.
        s.box((0, e - side * 2.0, PAVE - 0.089), (123.0, 4.0, 0.154), "pavement")
        for i in range(-56, 56):
            x = i * 0.62
            s.box((x, e - 0.065 * side, PAVE - 0.06), (0.615, 0.173, 0.125), "paved", 0.009, k=1)
            if abs(x) < 9:
                for k in range(1, 4):
                    s.box(
                        (x, e - side * (0.39 * k - 0.026), PAVE - 0.037),
                        (0.615, 0.38, 0.071),
                        "pavement",
                        0.003,
                        k=1,
                    )
                for k in range(2):
                    s.box((x + 0.17 * k, e + 0.032 * side, PAVE - 0.034), (0.008, 0.023, 0.093), "wire")
        for i in range(-4, 5):
            x = i * 5.03 + 1.031
            y = e + 0.218 * side
            s.box((x, y, ROAD + 0.001), (0.547, 0.209, 0.009), "wetIron", 0.003)
            for j in range(17):
                s.box((x - 0.245 + j * 0.031, y, ROAD + 0.006), (0.017, 0.169, 0.002), "black")
            for j in (-1, 1):
                for k in (-1, 1):
                    bolt(s, (x + j * 0.249, y + 0.089 * k, ROAD + 0.006), 0.007, "steel", I)
    # Expansion joints, displaced asphalt seams and a worn lane marking.
    for i in np.arange(-22, 23, 1.15):
        s.box((i, -7.16, ROAD + 0.0005), (0.921, 0.086, 0.001), "cautionStripe")
    for i in range(-2, 3):
        x = 6.372 * i - 1.23
        y = -3.467 - 0.527 * (i % 2)
        s.cyl((x, y, ROAD + 0.002), 0.293, 0.007, "wetIron", 0.002, k=84)
        for r in (0.254, 0.267, 0.135):
            s.ring((x, y, ROAD + 0.0043), r, 0.00257, "zinc", k=56, j=6)
        for j in range(23):
            a = tau * j / 23
            s.box(
                (x + 0.194 * cos(a), y + 0.194 * sin(a), ROAD + 0.0059),
                (0.091, 0.012, 0.004),
                "black",
                R=RZ(a),
            )
        for j in range(3):
            s.box((x - 0.081 + j * 0.081, y, ROAD + 0.0059), (0.04, 0.112, 0.003), "black")
    # The drainage trough takes more standing water than the centre.
    for y, width in ((-2.218, 1.02), (-6.27, 1.644)):
        s.box((0, y, ROAD - 0.001), (85.0, width, 0.0024), "pool")


def homes(s, g):
    # Layered windows and occasional projecting service balconies over the rail.
    for tier in range(3):
        x = -65.0
        while x < 65.0:
            w = g.uniform(4.7, 12.4)
            y = g.uniform(6, 10) + tier * 9.711
            height = g.integers(5 + tier * 4, 13 + tier * 5)
            room = g.uniform(2.534, 3.314)
            z = height * room
            cx = x + w * 0.5
            s.box(
                (cx, y + 2.0, z * 0.5),
                (w - 0.06, 4.05, z),
                g.choice(["skyline", "porch", "stucco", "coat", "nightwall", "ash"]),
            )
            s.box((cx, y - 0.096, z), (w + 0.1, 0.581, 0.224), "bulwark")
            n = int(w / 1.989)
            if tier == 0:
                s.rod((x + 0.131, y - 0.162, 0.0), (x + 0.131, y - 0.162, z + 0.53), 0.052, "mill", 8)
                for j in range(2):
                    s.rod(
                        (x + w - 0.227 - j * 0.121, y - 0.155, 0),
                        (x + w - 0.227 - j * 0.121, y - 0.155, z + 0.43),
                        0.053,
                        "zinc",
                        8,
                    )
                s.box((cx, y + 0.951, z + 0.66), (w * 0.51, 2.03, 1.407), "skyline")
                s.rod((cx, y, z + 0.309), (cx, y, z + 4.731), 0.032, "mill", 7)
            daily = g.choice(("horizon", "lampglass", "sapphire"))
            for k in range(1, height):
                top = (k + 0.381) * room
                if tier == 0:
                    s.box((cx, y - 0.13, top - 1.178), (w, 0.345, 0.13), "infra")
                for j in range(n):
                    xx = x + (j + 0.5) * w / n
                    tw = w / n * 0.68
                    lit = g.uniform() < 0.314
                    frame = "skybox" + str(g.integers(8)) if lit else daily
                    s.box((xx, y - 0.039, top), (tw, 0.086, 1.287), frame)
                    if (tier == 0 and abs(xx) < 28) or (tier < 2 and lit):
                        s.box((xx, y - 0.11, top), (0.043, 0.16, 1.33), "girder")
                        s.box((xx, y - 0.103, top + 0.295), (tw, 0.086, 0.064), "girder")
                        if g.uniform() < 0.27:
                            s.box((xx - 0.198, y - 0.32, top - 0.766), (0.701, 0.533, 0.385), "pump")
                            for u in range(3):
                                s.box(
                                    (xx - 0.193, y - 0.601, top - 0.821 + 0.058 * u),
                                    (0.561, 0.045, 0.027),
                                    "mill",
                                )
                        if g.uniform() < 0.218:
                            s.box((xx, y - 0.313, top - 0.634), (tw + 0.089, 0.661, 0.121), "infra")
                            for a in range(5):
                                s.box(
                                    (xx + (a - 2) * tw / 4, y - 0.621, top - 0.28),
                                    (0.033, 0.053, 0.714),
                                    "mill",
                                )
                            s.box((xx, y - 0.62, top + 0.076), (tw + 0.093, 0.064, 0.068), "girder")
            x += w
    # A few lit aerials farther back, with faint lights in the mist.
    for i in range(16):
        x = -37 + 4.72 * i
        y = g.uniform(7.6, 15)
        h = g.uniform(13.0, 31.0)
        s.rod((x, y, 9), (x, y, h), 0.021, "zinc", 6)
        s.cyl((x, y, h), 0.056, 0.113, "halo", k=10)


def outer_shop(s, q, x, width, g, side=-1):
    posts = "shutterRust" if q % 3 == 0 else "bulwark"
    with s.group(xform=T(x, 0.17 if side < 0 else -9.0, 0) @ RZ(0 if side < 0 else pi)):
        s.box((0, 0.307, 0.974), (width, 0.61, 4.14), "stucco")
        s.box((0, -0.183, 0.197), (width - 0.21, 0.313, 2.388), "iron" if q % 3 else "lampglass")
        h = width - 0.228
        if q % 3 != 0:
            for j in range(23):
                z = -0.927 + j * 0.098
                s.box(
                    (0, -0.346, z),
                    (h, 0.038, 0.095),
                    "shutterIron" if q % 2 else "bulwark",
                    0.006,
                    RX(-0.278),
                    1,
                )
                s.box((0, -0.381, z - 0.04), (h, 0.031, 0.015), "girder")
                if j % 6 == 1:
                    s.box((0, -0.381, z - 0.023), (h, 0.015, 0.017), posts)
            for i in (-1, 1):
                s.box((i * (h * 0.5 - 0.037), -0.37, 0.191), (0.062, 0.122, 2.421), "infra", 0.009)
                s.box((i * (h * 0.5 - 0.06), -0.406, 0.17), (0.021, 0.104, 2.365), posts, 0.007)
            s.box((0, -0.393, -0.893), (h, 0.109, 0.102), posts, 0.009)
            s.box((0, -0.457, -0.824), (0.259, 0.073, 0.171), "diesel", 0.014)
        else:
            for i in (-1, 1):
                s.box((i * 0.246 * h, -0.35, 0.371), (0.474 * h, 0.046, 1.536), "horizon")
                for j in range(8):
                    s.box(
                        (i * 0.246 * h, -0.375, 0.98 - 0.18 * j),
                        (0.446 * h, 0.028, 0.039),
                        "travel" if j % 2 else "skybox2",
                    )
                s.box((i * 0.244 * h, -0.368, -0.702), (0.474 * h, 0.073, 0.58), posts)
                s.box((i * 0.431 * h, -0.492, -0.067), (0.144, 0.13, 2.113), "tourmaline")
            s.box((0, -0.396, 0.162), (0.071, 0.071, 2.404), "infra")
            for j in range(5):
                s.box(((j - 2) * 0.48, -0.385, 0), (0.03, 0.092, 2.339), "case")
        s.box((0, -0.385, 1.35), (width, 0.293, 0.172), "girder", 0.019)
        s.box((0, -0.367, 1.89), (width - 0.13, 0.371, 0.877), posts, 0.028)
        s.box((0, -0.345, 2.67), (width, 0.091, 0.622), "concrete")
        for k in (0, 1):
            s.box((0, -0.421, 2.416 + 0.515 * k), (width, 0.192, 0.081), "infra")
        # Small rain guards with sun-faded scalloped edges.
        s.box((0, -0.616, 1.429), (width - 0.03, 0.761, 0.065), posts, 0.016, RX(0.131))
        s.box((0, -0.991, 1.32), (width - 0.089, 0.062, 0.157), "awning" if q % 3 else "moss", 0.007)
        for j in range(int(width / 0.297)):
            s.box(
                (j * 0.297 - width * 0.5 + 0.189, -1.028, 1.32),
                (0.103, 0.017, 0.151),
                "sandwich" if q % 3 else "stucco",
                0.004,
            )
        for i in (-1, 1):
            s.box((i * (width * 0.5 - 0.058), -0.411, 0.4), (0.141, 0.241, 2.887), "concrete", 0.022)
            s.rod(
                (i * (width * 0.5 - 0.093), -0.551, -0.99),
                (i * (width * 0.5 - 0.093), -0.551, 2.811),
                0.039,
                "zinc",
                10,
            )
            for j in range(5):
                s.box(
                    (i * (width * 0.5 - 0.08), -0.533, -0.652 + j * 0.737),
                    (0.128, 0.119, 0.08),
                    posts,
                    0.009,
                )
            s.box((i * (width * 0.5 - 0.13), -0.378, 1.302), (0.187, 0.654, 0.061), "girder", 0.01)
        for k in range(8):
            xx = width * (0.429 - 0.122 * k)
            s.box((xx, -0.441, 2.649), (0.29, 0.077, 0.279), "mill" if q % 2 else "nightwall")
            s.box((xx, -0.469, 2.649), (0.21, 0.066, 0.168), "black" if k % 3 else "nephrite")
    if side == 1 and abs(x) < 5:
        return
    names = [
        "一夜冰室",
        "修表刻印",
        "银星洗衣",
        "花朝照相馆",
        "荣记面家",
        "明丰机件",
        "东海旅社",
        "如意押",
        "专修时钟",
        "南港大戏院",
        "千里快讯",
    ]
    a = names[q % len(names)]
    lightbox(
        s,
        "wall" + str(q),
        (x, -0.459 if side < 0 else -8.33, 1.878),
        a,
        width - 0.393,
        0.625,
        0 if side < 0 else pi,
        g.choice(["f7d492", "e8c974", "f4dbb6", "ee553a"]),
        g.choice(["243133", "451920", "131b23"]),
        float(g.uniform(0.056, 0.58)),
        face="brush" if q % 2 else "ming",
    )


def shops(s, g):
    s.coat("tourmaline", "1d2529", (0.01, 0.029, 0.039), rough=0.33)
    for i in range(-6, 7):
        if i != 0:
            outer_shop(s, i, 3.889 * i, 3.877, g)
        if abs(i) < 6:
            outer_shop(s, 24 + i, 4.1 * i + 1.55, 4.099, g, 1)
    for j, (x, y, z, word, w, h, shade, f) in enumerate(
        [
            (2.196, -1.462, 1.588, "长明灯饰", 0.634, 2.967, "vapor", 3),
            (-2.883, -1.416, 1.304, "南港", 0.721, 1.87, "old", 2),
            (5.83, -1.62, 1.167, "合成电器", 0.634, 2.68, "old", 1),
            (-6.3, -1.54, 1.487, "一夜冰室", 0.711, 2.737, "leafy", 3),
            (8.89, -1.226, 1.253, "钟表", 0.913, 1.95, "york", 1),
            (-9.44, -1.551, 1.692, "有意茶馆", 0.738, 2.88, "rose", 1),
            (13.1, -1.738, 1.454, "当", 1.38, 1.437, "rose", 2),
            (-14.07, -1.262, 1.354, "永生照相", 0.617, 2.77, "vapor", 0),
            (19.23, -1.622, 1.508, "旅馆", 1.034, 2.334, "vapor", 3),
            (3.98, -7.588, 2.879, "大世界", 0.866, 3.268, "rose", 2),
            (-4.829, -7.543, 2.167, "影剧院", 0.986, 3.272, "york", 2),
            (10.58, -7.615, 1.46, "音乐城", 0.739, 2.399, "old", 1),
            (-12.218, -7.432, 1.541, "五金", 0.991, 2.242, "vapor", 1),
            (-7.71, -7.664, 3.2, "有福人家", 0.79, 3.273, "plum", 3),
        ]
    ):
        z = 1.224 + h * 0.50 + 0.19 * (j % 3) + 0.227 * (j % 4) + (0.46 if y < -6 else 0)
        y += -0.35 if y > -6 else 0.3
        angle = (pi / 2 if x < 0 else -pi / 2) + (0.092 * (-1) ** j)
        blade(
            s,
            "hang" + str(j),
            (x, y, z),
            word,
            (w, h),
            angle,
            shade,
            f,
            cap=["old", "blanket", "ivoryGas", None][j % 4],
        )
        for u in (-1, 1):
            ht = z + u * h * 0.391
            v0 = -0.08 if y > -6 else -9.11
            s.rod((x, y, ht), (x, v0, ht), 0.029, "oxide")
            s.rod((x, y, ht), (x, v0, ht + 0.275 * u), 0.02, "infra", 8)
            s.box((x, y, ht), (0.286, 0.129, 0.084), "mill", 0.012)
    s.box((1.0, -9.146, 8.094), (66.917, 1.543, 18.174), "stucco")
    for j in range(5):
        for i in range(-10, 10):
            x = 2.38 * i + 0.49
            s.box(
                (x, -8.317, 4.13 + 2.56 * j), (2.002, 0.18, 1.553), "sapphire" if (i + j) % 5 else "skybox2"
            )
    for i in (-1, 1):
        x = i * 25.981
        s.box((x, -4.417, 8.72), (0.438, 13.746, 19.573), "skyline")
        for j in range(7):
            s.box((x, -4.32, 1.79 * j), (1.233, 9.463, 0.23), "infra")
            for k in range(4):
                s.box(
                    (x, -1.16 - 2.314 * k, 0.91 + j * 1.79),
                    (1.0, 1.647, 1.5),
                    g.choice(["sapphire", "skybox0", "skybox4", "skybox3", "skybox7"]),
                )
                for u in (-1, 1):
                    s.box(
                        (x, -1.16 - 2.314 * k + u * 0.264, 0.91 + j * 1.79), (1.06, 0.075, 1.505), "girder"
                    )
                s.box((x, -1.16 - 2.314 * k, 1.34 + j * 1.79), (1.06, 1.718, 0.054), "mill")


def filaments(s, g):
    for i in range(-3, 3):
        x = i * 7.11 + 1.6
        for r in range(5):
            paths = []
            a = g.uniform(0.42, 1.05)
            for t in np.linspace(0, 1, 24):
                paths.append(
                    (
                        x + t * 7.11,
                        -0.396 - 0.051 * r - 0.159 * sin(t * 6),
                        2.812 - t * (1 - t) * a - 0.035 * r,
                    )
                )
            s.tube(paths, 0.017 if r else 0.034, "black" if r % 3 else "mill", 7)
        for j in range(2):
            line = [
                (
                    x + 0.22 * t + 0.165 * j,
                    -0.062 - t * 8.96,
                    5.189 - 4.153 * t * (1 - t) + 0.43 * t + 0.067 * j,
                )
                for t in np.linspace(0, 1, 24)
            ]
            s.tube(line, 0.016, "black", 7)
        s.rod((x, -0.215, 0.0), (x, -0.215, 5.221), 0.026, "infra", 9)
    for j in range(4):
        path = [
            (-22 + 42 * t, -0.721 - 0.22 * t - 0.061 * j, 3.075 - 0.29 * sin(t * 7 * pi) ** 2 - 0.043 * j)
            for t in np.linspace(0, 1, 212)
        ]
        s.tube(path, 0.0097 if j % 2 else 0.021, "black" if j else "zinc", 7)


def interior(s):
    s.box((0, 1.276, 0.424), (3.88, 0.172, 3.174), "ash")
    s.box((0, 0.252, 1.513), (3.811, 2.467, 0.187), "infra", 0.036)
    s.box((0, 0.182, 2.261), (3.844, 0.795, 1.604), "moss", 0.03)
    for i in (-1, 1):
        s.box((1.761 * i, 0.189, 0.021), (0.239, 2.173, 2.819), "bulwark", 0.026)
        s.box((1.821 * i, -0.641, 0.373), (0.222, 0.492, 2.91), "steel", 0.026)
        s.box((1.914 * i, -0.811, 0.129), (0.067, 0.296, 2.866), "epoxy", 0.014)
        s.box((1.684 * i, -0.839, 0.153), (0.106, 0.267, 2.401), "greenIron", 0.014)
        s.box((1.724 * i, -0.891, 0.168), (0.042, 0.126, 2.332), "hot", 0.012)
        s.rod((i * 1.594, -0.774, -0.977), (i * 1.594, -0.774, 1.586), 0.029, "mill")
        s.rod((1.785 * i, -0.942, -0.923), (1.785 * i, -0.942, 1.368), 0.023, "copper")
        for j in range(6):
            s.box((i * 1.784, -0.944, -0.796 + 0.386 * j), (0.117, 0.083, 0.041), "girder", 0.009)
            bolt(s, (i * 1.813, -0.982, -0.789 + 0.386 * j), 0.009)
        # Foyer tool chests and banks of spare paddle rubber.
        s.box((i * 0.996, 0.616, -0.527), (0.802, 0.846, 0.893), "coat", 0.019)
        s.box((i * 1.143, 0.184, -0.463), (0.786, 0.119, 0.868), "moss", 0.012)
        for j in range(4):
            s.box((i * 1.143, 0.116, -0.153 - j * 0.192), (0.727, 0.055, 0.161), "verdig", 0.011)
            s.box((i * 1.143, 0.049, -0.127 - j * 0.192), (0.226, 0.039, 0.022), "zinc", 0.007)
        s.box((i * 1.131, 0.357, 0.796), (0.73, 0.142, 1.263), "pump", 0.013)
        s.box((i * 1.131, 0.261, 0.796), (0.707, 0.056, 1.187), "nightwall", 0.008)
        for j in range(4):
            z = 0.177 + j * 0.303
            s.box((i * 1.146, 0.132, z), (0.759, 0.352, 0.028), "girder", 0.006)
            for k in range(4):
                x = i * (0.878 + 0.168 * k)
                s.box((x, 0.129, z + 0.109), (0.142, 0.196, 0.178), "moss" if k % 3 else "porch", 0.017)
                s.box(
                    (x, 0.026, z + 0.146),
                    (0.086, 0.007, 0.052),
                    "sandwich" if (j + k) % 4 == 1 else "infra",
                    0.003,
                )
                s.box((x, 0.029, z + 0.073), (0.091, 0.018, 0.025), "zinc", 0.004)
        for j in range(2):
            s.rod(
                (i * 0.677, -0.14 + j * 0.27, -0.979), (i * 0.677, -0.14 + j * 0.27, 1.414), 0.033, "oxide"
            )
            s.rod(
                (i * 0.632, -0.174 + j * 0.27, -0.079),
                (i * 0.632, -0.174 + j * 0.27, 0.896),
                0.012,
                "hot" if j else "lastline",
            )
    s.rod((-1.71, -0.637, 1.324), (1.71, -0.637, 1.324), 0.049, "mill")
    for j in range(2):
        for u in (-1, 1):
            s.rod(
                (u * 0.042, -0.346 + 0.441 * j, 1.315), (u * 1.504, -0.346 + 0.441 * j, 1.315), 0.019, "hot"
            )
    # A cantilever holds the common reader. Its rear cooling jacket is what the
    # customer can see from the footpath.
    for side in (-1, 1):
        s.box((side * 0.144, -0.597, 0.732), (0.037, 0.073, 0.372), "zinc", 0.009, RX(0.617))
        s.box((side * 0.147, -0.468, 0.824), (0.077, 0.369, 0.068), "girder", 0.009)
        s.rod((side * 0.139, -0.494, 0.769), (side * 0.447, -0.417, 0.693), 0.014, "mill")
    s.box((0, -0.28, 0.811), (0.928, 0.534, 0.103), "infra", 0.012)
    s.box((0, -0.297, 0.923), (1.096, 0.243, 0.261), "metalcrate", 0.027)
    s.box((0, -0.433, 0.942), (0.997, 0.057, 0.148), "epoxy", 0.019)
    sign(
        s,
        "makers",
        lightprint(drawn_text("双 燕 球 社", face="ming", w=1251, h=151), "fada98", "412222"),
        radiance=0.42,
    )
    s.panel((0, -0.464, 0.942), (0.924, 0.128), "makers")
    for i in (-1, 1):
        s.cyl((i * 0.473, -0.325, 1.101), 0.055, 0.103, "hot", 0.021)
    # Stained mat and visible upper rain hood.
    s.box((0, -0.764, -0.967), (1.21, 0.396, 0.027), "mat", 0.009)
    for i in range(17):
        s.box((-0.527 + 0.066 * i, -0.761, -0.951), (0.006, 0.357, 0.004), "black")
    s.box((0, -0.665, 1.669), (3.84, 1.751, 0.107), "greenIron", 0.016, RX(0.096))
    s.box((0, -1.373, 1.34), (3.804, 0.344, 0.096), "bulwark", 0.017)
    s.box((0, -1.548, 1.312), (3.826, 0.049, 0.14), "zinc", 0.009)
    s.rod((-1.75, -1.523, 1.282), (1.75, -1.523, 1.282), 0.019, "hot")
    for j in range(10):
        s.box((-1.697 + j * 0.377, -1.43, 1.364), (0.039, 0.475, 0.094), "oxide", 0.004)
    # Hide the coil in the enclosed header when the grille is wound up.
    s.box((0, -1.074, 1.452), (3.832, 0.451, 0.344), "bulwark", 0.018)
    s.box((0, -1.013, 2.704), (3.858, 0.162, 0.378), "infra", 0.031)
    for j in range(22):
        s.box((-1.83 + j * 0.175, -1.117, 2.708), (0.086, 0.049, 0.286), "girder", 0.006)


def closure(s):
    for k in (-1, 1):
        s.box((1.823 * k, SLATS, 0.123), (0.082, 0.119, 2.337), "girder", 0.012)
        s.box((1.78 * k, SLATS - 0.03, 0.143), (0.032, 0.094, 2.338), "steel", 0.008)
    # Individual sections have their own transform, so they are out of sight
    # in the header once wound up, including in reflections and shadow rays.
    with s.group("toe"):
        s.box((0, SLATS, 0), (3.62, 0.071, 0.095), "girder", 0.011)
        s.box((0, SLATS, -0.047), (3.631, 0.081, 0.023), "boot", 0.008)
        s.box((0, SLATS - 0.044, 0.01), (0.451, 0.055, 0.057), "iron", 0.01)
        for j in (-1, 1):
            s.box((j * 0.171, SLATS - 0.091, -0.007), (0.053, 0.011, 0.106), "raincap", 0.003)
            bolt(s, (j * 0.171, SLATS - 0.096, -0.029), 0.009, "zinc")
    for j in range(21):
        with s.group("bar" + str(j)):
            # A line of punched, hinged lattice folds. Five-centimetre sight slots.
            s.box((0, SLATS, 0), (3.596, 0.032, 0.029), "wetIron", 0.003)
            s.rod((-1.786, SLATS - 0.021, -0.009), (1.786, SLATS - 0.021, -0.009), 0.0064, "shutterIron", 8)
            for i in range(18):
                x = -1.751 + i * 0.198 + (j % 2) * 0.062
                s.box(
                    (x, SLATS, 0.055),
                    (0.018, 0.022, 0.098),
                    "iron" if j % 2 else "girder",
                    0.002,
                    RY(0.37 if j % 2 else -0.37),
                    1,
                )
                if i % 3 == 0:
                    s.box(
                        (x, SLATS - 0.024, 0.029),
                        (0.026, 0.018, 0.066),
                        "shutterIron",
                        0.002,
                        RY(0.28 if j % 2 else -0.28),
                        1,
                    )


def curtains(s, k, l):
    def height(u):
        return 1.261 - u * 2.179

    def lift(x):
        return T(z=x if x < 1.516 else -9)

    s.place("toe", lift(height(k)), lift(height(l)))
    for i in range(21):
        a = height(k) + 0.066 + 0.108 * i
        b = height(l) + 0.066 + 0.108 * i
        if min(a, b) > 1.52:
            a = b = -9
        s.place("bar" + str(i), T(z=a), T(z=b))


def port(s):
    s.coat("hot", "e0eade", (1.786, 3.1, 2.917), rough=0.33)
    s.coat("lastline", "feb358", (3.56, 0.81, 0.26), rough=0.36)
    s.coat("ruby", "da6531", (4.12, 0.51, 0.127), rough=0.29, age=0.37)
    interior(s)
    closure(s)
    arcade(s, (0, -1.431, 2.054))


def distance(s, full=True):
    weather.sky(s, wet=True)
    surface(s)
    neon_palette(s)
    g = np.random.default_rng(21690)
    elevated.locomotive(s)
    lane(s, g)
    filaments(s, g)
    shops(s, g)
    homes(s, g)


def rig(s):
    s.air("17283e", "131e29", "16111a", "295370", 0.013, 0.62, 1.05)
    # Real practicals are paired with local luminous sources. The street spill
    # for the last train is separately animated relative to the track.
    s.light(
        "signHue",
        (-1.414, -1.65, 2.008),
        "fc2818",
        1.14,
        (1.482, -1.654, 2.016),
        0.235,
        reach=4.98,
        shadow=0.6,
    )
    s.light(
        "shopTint",
        (-0.973, -1.696, 1.374),
        "40f0cd",
        0.332,
        (0.973, -1.696, 1.347),
        0.15,
        reach=3.71,
        shadow=0.46,
    )
    # Glancing reflections from the surviving edge lights catch the drops
    # on the little enamel sign. They fade before reaching the booth.
    s.light(
        "signBack",
        (-1.439, -0.608, 0.509),
        "77f6ff",
        0.094,
        (-1.117, -0.608, 0.509),
        0.024,
        reach=0.387,
        shadow=0.46,
    )
    s.light(
        "signSide",
        (-1.562, -0.698, 0.35),
        "ff923d",
        0.036,
        (-1.473, -0.708, 0.439),
        0.016,
        reach=0.41,
        shadow=0.39,
    )
    s.light(
        "shopMercury",
        (-1.33, -0.883, 1.098),
        "d9f7ed",
        0.98,
        (1.36, -0.883, 1.098),
        0.181,
        reach=3.15,
        shadow=0.68,
    )
    s.light(
        "balcony",
        (-2.107, -1.621, 2.821),
        "e75f31",
        0.832,
        (-2.571, -1.47, 0.677),
        0.109,
        reach=5.14,
        shadow=0.67,
    )
    s.light(
        "across",
        (-2.73, -5.511, 2.02),
        "2876aa",
        2.4,
        (2.109, -5.544, 4.012),
        0.349,
        reach=9.78,
        shadow=0.5,
    )
    s.light(
        "tubeL",
        (2.199, -1.754, 0.353),
        "3babe3",
        1.239,
        (2.123, -1.776, 2.883),
        0.191,
        shadow=0.72,
        reach=5.182,
    )
    s.light(
        "railsup",
        (-5.24, -1.71, 3.912),
        "395ba0",
        6.834,
        (6.79, -1.54, 4.289),
        0.467,
        shadow=0.7,
        reach=11.191,
    )
    s.light(
        "yellow",
        (-4.71, -0.214, 2.183),
        "ed9337",
        1.693,
        (-3.63, -0.217, 2.199),
        0.224,
        shadow=0.61,
        reach=5.552,
    )
    s.light(
        "sundog",
        (5.198, -2.013, 1.398),
        "ff6a2f",
        1.117,
        (6.084, -1.931, 1.512),
        0.31,
        shadow=0.35,
        reach=4.103,
    )
    s.light(
        "spillGreen",
        (-7.236, -1.799, 1.832),
        "32e8b3",
        2.911,
        (-6.143, -1.467, 1.112),
        0.157,
        shadow=0.45,
        reach=5.109,
    )
    s.light(
        "skyfill",
        (-14.035, -4.73, 9.999),
        "597b9e",
        12.31,
        (17.98, -3.777, 11.012),
        1.713,
        reach=26.2,
        shadow=0.51,
    )
    s.light(
        "kanji",
        (10.634, -2.362, 2.881),
        "1db9ce",
        3.74,
        (13.326, -2.314, 1.665),
        0.533,
        reach=7.83,
        shadow=0.37,
    )
    s.light(
        "row",
        (-25.791, -3.173, 3.655),
        "a47667",
        3.37,
        (-10.46, -4.638, 1.779),
        0.906,
        reach=10.214,
        shadow=0.44,
    )
    s.light(
        "row2",
        (-16.71, -6.18, 2.325),
        "7769cf",
        2.38,
        (20.39, -6.236, 2.713),
        0.776,
        reach=9.063,
        shadow=0.51,
    )
    s.light(
        "canopy",
        (-1.711, -2.21, 3.612),
        "a4e5e9",
        0.796,
        (1.322, -2.169, 3.716),
        0.169,
        reach=4.2,
        shadow=0.65,
    )


def hour(s, t=0, lit=1, ad=1, closing=0):
    s.air("121e2e", "101922", "130e16", "19344b", 0.022, 0.676, 1.06)
    weather.ambient(s, 0.091, 0.57, t)
    for n, v in [
        ("dragon", ad),
        ("vermilionGas", ad),
        ("ivoryGas", ad),
        ("jadeite", ad),
        ("hot", lit),
        ("makers", lit),
        ("lastline", 0.17 + 0.47 * lit),
        ("chalk", ad),
        ("halo", 0.58),
        ("vapor", 0.82),
        ("rose", 0.83),
    ]:
        s.lit(n, v)
    s.power("signHue", ad)
    s.power("shopTint", ad)
    s.power("shopMercury", lit)
    s.power("canopy", 0.43)
    s.power("rush", 0.57)
    s.power("warn", 0.81)
    s.power("tubeL", 0.61)


def build(s, reader=True):
    booth.body(s)
    meter.counter(s)
    if reader:
        iris.folio(s)
    distance(s)
    port(s)
    things.pocket(s)
    things.cities(s, np.random.default_rng(17042))
    booth.install(s)
    rig(s)


def preview(s, track, t, t1, simulation=0.183, level=1, closed=0, reader=True, game=None):
    s.reset()
    mode = game if game is not None else ("work" if level else "dark")
    track.place(s, simulation, simulation, ball=mode != "dark")
    booth.relight(s, mode)
    if reader:
        iris.opening(s, level, on=level > 0.5, company=level > 0.5)
    meter.cue(s, printing=1.0 - level, off=1.0 - level, fare=0.235)
    hour(s, t, level, level, closed)
    curtains(s, closed, closed)
    elevated.train(s, t, t1)


def lights(shop=1.0):
    return [
        weather.beam(
            (-4.08, -0.431, 2.862),
            (-5.171, -2.711, -1.21),
            "ffaf61",
            0.29,
            0.03,
            5.393,
            0.256,
            fall=0.23,
            rate=0.034,
        ),
        weather.beam(
            (0.583, -1.429, 1.244),
            (-0.303, -3.61, -1.192),
            "6beabb",
            0.336,
            0.166,
            3.961,
            0.344,
            fall=0.24,
            rate=0.023 * shop,
        ),
        weather.beam(
            (4.616, -0.89, 4.479),
            (2.691, -3.139, -1.166),
            "61abdd",
            0.243,
            0.236,
            7.776,
            0.191,
            fall=0.16,
            rate=0.046,
        ),
    ]


def foyer(s):
    """Keep the near shop, with a low-detail reverse angle on the far street."""
    s.coat("metalcrate", "283436", rough=0.37, metal=0.46, age=0.91, bump=0.212, kind=3)
    meter.manufacture(s)
    surface(s)
    neon_palette(s)
    elevated.alloy(s)
    for k, c, l in [
        ("hot", "e0eade", (1.786, 3.1, 2.917)),
        ("lastline", "feb358", (3.56, 0.81, 0.26)),
        ("ruby", "da6531", (4.12, 0.51, 0.127)),
    ]:
        s.coat(k, c, l, rough=0.33)
    with s.group("shoproom", mask=5):
        interior(s)
        things.pocket(s)
        # the facing row from the opposite side of the street
        s.box((0, -3.43, -1.041), (20.0, 8.0, 0.12), "wetIron")
        s.box((0, -7.35, 1.0), (20.0, 0.3, 10.0), "steel")
        g = np.random.default_rng(146)
        for i in range(-27, 28):
            for j in range(8):
                if g.random() > 0.76:
                    continue
                s.box(
                    (i * 0.367, -7.18, -0.784 + 0.593 * j),
                    (0.263, 0.082, 0.078),
                    "skybox" + str(g.integers(0, 8)),
                )
        for i in range(-18, 19):
            if g.random() < 0.71:
                continue
            s.rod(
                (0.51 * i, -6.79, -0.3),
                (0.51 * i, -6.79, 2.2),
                0.041,
                g.choice(["nephrite", "town", "fridge", "halo"]),
            )
        s.box((0, -4.0, 3.0), (20.0, 24.0, 0.223), "steel")
        for side in (-1, 1):
            s.box((side * 2, 0, 0.31), (0.13, 6.0, 4.0), "steel")
