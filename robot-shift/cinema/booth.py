"""Twin Swallow • a hand-built electro-mechanical tennis cabinet under the railway."""

import numpy as np
from PIL import Image, ImageDraw
from .studio import T, RX, RY, RZ, I, pi, tau, sin, cos
from .players import Track as Track, palette, players
from .enamel import serial, badge, caution, fit, sign, nameplate, bolt, deck


def arcade_material(s):
    paint = lambda name, color, **kw: s.coat(name, color, kind=3, age=0.92, size=0.32, **kw)
    paint("peacock", "204348", rough=0.29, metal=0.47)
    paint("panel", "1e292e", rough=0.34, metal=0.57)
    paint("green", "175854", rough=0.26, metal=0.44)
    paint("cabinet", "683129", rough=0.32, metal=0.37)
    paint("brick", "96341e", rough=0.28, metal=0.43)
    paint("wine", "542020", rough=0.38, metal=0.18)
    paint("wheat", "c79354", rough=0.29, metal=0.59)
    paint("lightgray", "988267", rough=0.37, metal=0.41)
    s.coat("greenLED", "79c480", (0.58, 2.8, 0.54), age=0.4, rough=0.33)
    s.coat("day", "fafaf4", (2.12, 5.0, 5.32), rough=0.3, age=0.63, size=0.19)
    s.coat("dream", "ffeed9", (5.6, 2.5, 0.79), rough=0.39, age=0.43, size=0.23)
    s.coat("cold", "ace9ff", (0.33, 2.3, 4.6), age=0.28)
    s.coat("juice", "e26136", (4.0, 0.382, 0.031), rough=0.25, age=0.48, size=0.14)
    s.coat("fix", "21394d", rough=0.47, metal=0.16, age=0.7, size=0.18)
    s.coat("steel", "494e50", metal=0.75, rough=0.245, age=0.89, size=0.28, bump=0.21)
    s.coat("sash", "958559", rough=0.6, age=0.92, size=0.13, bump=0.21)
    s.coat("fan", "111719", rough=0.35, metal=0.63, age=0.5)
    s.coat("lacquer", "311915", rough=0.24, metal=0.17, age=0.84)
    s.coat("knife", "312e25", rough=0.2, metal=0.58, age=0.61)
    s.coat("furoshiki", "2e6170", rough=0.73, age=0.71)
    s.coat("brow", "13151a", rough=0.48, metal=0.18, age=0.75)
    s.coat("smoke", "201c2a", rough=0.11, metal=0.46, age=0.47, size=0.25)
    s.coat("woven", "493c32", rough=0.78, metal=0.07, age=0.64)
    s.coat("brassrim", "a27a39", rough=0.34, metal=0.79, age=0.73)
    s.coat("aux", "d2b581", rough=0.63, metal=0.04, age=0.45)
    s.coat("vermillion", "ff330d", (4.0, 0.16, 0.025), spec=0.75)
    for i in range(2):
        key = "LR"[i]
        sign(
            s,
            "maker" + key,
            serial(568, 220, "07" if i == 0 else "08", key),
            radiance=(0.012, 0.008, 0.005),
            metal=0.25,
            wear=0.53,
        )
        sign(
            s,
            "stamp" + key,
            badge(384, c="#f1d79c", bg="#11302d" if i == 0 else "#65170e", line="#d49d51", twin=False),
            metal=0.39,
            wear=0.34,
        )
        s.coat(
            "strike" + key,
            "ffc997" if i == 0 else "f6ba8f",
            (0.14, 0.75, 0.81) if i == 0 else (0.95, 0.21, 0.055),
            rough=0.26,
            metal=0.3,
            age=0.42,
        )
        s.coat(
            "touch" + key,
            "d4ba92" if i == 0 else "e6ad60",
            rough=0.29,
            age=0.56,
            metal=0.73,
            size=0.045,
            kind=3,
        )
        plate = Image.new("RGB", (460, 240), "#123633" if i == 0 else "#551e19")
        d = ImageDraw.Draw(plate)
        d.rounded_rectangle((5, 6, 454, 233), radius=18, outline="#cbab66", width=6)
        fit(d, (28, 26, 404, 128), "青 燕" if i == 0 else "赤 燕", "brush", "#f4ce97")
        fit(
            d,
            (22, 170, 416, 36),
            "NO. 07   /   QING" if i == 0 else "NO. 08   /   CHI",
            "num",
            "#efa96c",
            space=4,
        )
        sign(s, "name" + key, plate, radiance=(0.124, 0.076, 0.035), metal=0.4, wear=0.77)
    sign(s, "deck", deck(), back=(0.68, 0.62, 0.53), rough=0.26, metal=0.58, wear=0)
    sign(s, "danger", caution(640, 150, "小心夹手", "MOVING PARTS"), wear=0.93)
    sign(s, "warning2", caution(560, 176, "禁止触摸", "KEEP CLEAR  /  03", tone="#d8c492"), wear=0.85)
    sign(s, "crest", badge(544), metal=0.46, wear=0.7, radiance=0.04)


def foot(s):
    # Laminated playfield and banded bar-top. None of its graphics are legibility aids in the policy.
    s.box((0, 0.036, -0.06), (1.024, 0.878, 0.119), "peacock", 0.02)
    s.box((0, 0.04, -0.121), (1.034, 0.915, 0.044), "wine", 0.008)
    s.box((0, 0.04, -0.121), (1.036, 0.916, 0.005), "brassrim", 0.002)
    s.box((0, 0.003, -0.017), (0.906, 0.726, 0.032), "iron", 0.004)
    s.panel((0, -0.091, -0.00021), (0.896, 0.44), "deck", I)
    for side in (-1, 1):
        for x, w in ((0.45, 0.021), (0.434, 0.004)):
            s.box(
                (side * x, -0.034, 0.0001),
                (w, 0.614, 0.012 if x > 0.445 else 0.004),
                "nickel" if x > 0.445 else "brassrim",
                0.0015,
            )
        s.box((side * 0.474, -0.05, 0.003), (0.019, 0.63, 0.023), "cabinet", 0.004)
        for j in range(8):
            s.cyl((side * 0.447, j * 0.08 - 0.298, 0.006), 0.0035, 0.003, "iron", 0.00033, k=6)
        for i in range(2):
            s.box(
                (side * 0.361, 0.192, 0.004 + i * 0.001),
                (0.107, 0.21, 0.014 - i * 0.003),
                "panel" if i == 0 else "iron",
                0.004,
            )
        for i in range(15):
            s.box((side * 0.363, 0.117 + i * 0.0113, 0.0114), (0.07, 0.004, 0.001), "black")
            s.box((side * 0.363, 0.116 + i * 0.0113, 0.012), (0.07, 0.00055, 0.001), "nickel")
        for x in (0.109, 0.258):
            s.rod((side * x, 0.22, 0.017), (side * x, 0.389, 0.017), 0.006, "wire")
        for i in range(3):
            s.box((side * 0.099, 0.164 + i * 0.014, 0.00036), (0.02, 0.008, 0.002), "nickel", 0.00055)
        s.box((side * 0.182, 0.125, 0.005), (0.187, 0.041, 0.009), "panel", 0.004)
        for j in range(22):
            s.box((side * (0.111 + 0.0065 * j), 0.122, 0.00964), (0.004, 0.014, 0.002), "steel", 0.0006)
        s.cyl((side * 0.182, 0.221, 0.00028), 0.078, 0.0033, "steel", 0.001, k=64)
        for i in range(6):
            a = tau * (i + 0.25) / 6
            s.cyl(
                (side * 0.182 + 0.073 * cos(a), 0.221 + 0.073 * sin(a), 0.0028),
                0.0045,
                0.005,
                "nickel",
                0.00054,
                k=6,
            )
    # Brass striker bridge. Plungers glide just inside enamel ferrules.
    s.box((0, -0.349, -0.017), (0.911, 0.072, 0.038), "case", 0.01)
    s.box((0, -0.378, -0.008), (0.923, 0.024, 0.018), "nickel", 0.004)
    for i in range(7):
        s.box((-0.45 + 0.15 * i, -0.306, 0.00042), (0.032, 0.003, 0.0016), "wheat", 0.0005)
    for side, key in zip((-1, 1), "LR"):
        x = side * 0.182
        s.box((x, -0.276, 0.009), (0.081, 0.101, 0.018), "panel", 0.007)
        s.box((x, -0.269, 0.017), (0.049, 0.073, 0.003), "nickel", 0.001)
        for a in (-1, 1):
            for b in (-1, 1):
                bolt(s, (x + 0.032 * a, -0.278 + 0.038 * b, 0.0183), 0.0033, R=I)
        s.cyl((x, -0.242, 0.026), 0.019, 0.018, "boot", 0.002)
        s.cyl((x, -0.242, 0.035), 0.015, 0.006, "strike" + key, 0.0013)
        s.cyl((x, -0.242, 0.040), 0.013, 0.007, "brassrim", 0.00084)
        s.cyl((x, -0.242, 0.048), 0.01, 0.015, "iron", 0.001)
        for j in range(3):
            s.ring((x, -0.242, 0.044 + 0.004 * j), 0.00987, 0.00061, "nickel", k=28)
        s.cyl((x, -0.242, 0.056), 0.00963, 0.006, "touch" + key, 0.00054, k=36)
        with s.group("key" + key):
            s.cyl((x, -0.242, 0.061), 0.00386, 0.033, "chrome", 0.0011, k=28)
            s.cyl((x, -0.242, 0.075), 0.00686, 0.006, "touch" + key, 0.0015, k=36)
            s.cyl((x, -0.242, 0.076), 0.00717, 0.0019, "strike" + key, 0.00057, k=36)
            s.ball((x, -0.242, 0.078), 0.006, "touch" + key, k=36)
        nameplate(
            s,
            "name" + key,
            (x, -0.353, 0.006),
            0.061,
            0.03,
            bezel="copper",
            R=RX(-pi / 2),
            b=0.002,
            rivets=False,
        )
        for j in range(12):
            s.box(
                (x - 0.057 + 0.01 * j, -0.311, 0.0022),
                (0.0041, 0.008, 0.003),
                "strike" + key if j == 6 else "brassrim",
                0.0007,
            )
        for j in range(2):
            s.box((side * (0.331 + 0.04 * j), -0.343, 0.005), (0.027, 0.052, 0.014), "iron", 0.003)
            for k in range(3):
                s.box(
                    (side * (0.331 + 0.04 * j), -0.329 - k * 0.014, 0.012),
                    (0.016, 0.004, 0.0018),
                    "alum" if k else "amber",
                    0.0006,
                )
    for j in range(2):
        s.box((0, -0.347 + j * 0.014, 0.0015), (0.204, 0.004, 0.003), "brass", 0.001)
    s.box((0, 0.368, 0.033), (0.873, 0.046, 0.056), "panel", 0.006)
    for side in (-1, 1):
        for j in range(15):
            s.box((side * (0.136 + 0.018 * j), 0.343, 0.032), (0.01, 0.02, 0.03), "boot", 0.0015)
            s.box((side * (0.136 + 0.018 * j), 0.33, 0.043), (0.006, 0.012, 0.003), "alum", 0.00045)


def express(s):
    # No eyes are added to the arms. A little pressed-leaf pin and an
    # identification plate catch speculars at different points in each bow.
    for i, key in enumerate("LR"):
        side = 1 - 2 * i
        with s.group(key + "link6"):
            with s.group(xform=T(0, side * 0.067, 0.051) @ RX(-pi / 2 * side) @ RZ(0 if i == 0 else pi)):
                s.box((0, 0.001, 0.002), (0.036, 0.020, 0.010), "boot", 0.004)
                s.box((0, 0.001, 0.006), (0.034, 0.018, 0.006), "copper", 0.002)
                s.box((0, 0.001, 0.008), (0.032, 0.016, 0.004), "iron", 0.001)
                s.panel((0, 0.001, 0.01023), (0.029, 0.0124), "maker" + key, I)
                s.box((0, 0.010, 0.006), (0.019, 0.0012, 0.0016), key + "pilot", 0.0004)

        with s.group(key + "link5"):
            s.cyl((0, 0.056, 0.00142), 0.02884, 0.0082, "iron", 0.00098, R=RX(-pi / 2), k=64)
            for j in (-1, 1):
                s.cyl(
                    (0, 0.056 + j * 0.0037, 0.00142),
                    0.02899,
                    0.0009,
                    "brassrim",
                    0.00032,
                    R=RX(-pi / 2),
                    k=64,
                )
            s.cyl((0, 0.056, 0.00142), 0.0292, 0.0019, key + "pilot", 0.0004, R=RX(-pi / 2), k=64)
        with s.group(key + "link2"):
            for side in (-1, 1):
                p = (0.285, 0.0287, side * 0.047)
                r = RY(side * pi / 2)
                s.cyl(p, 0.031, 0.003, "iron", 0.00062, r, k=64)
                s.cyl((0.285, 0.0287, side * 0.049), 0.027, 0.0022, "brassrim", 0.00065, r, k=64)
                s.cyl(
                    (0.285, 0.0287, side * 0.05024),
                    0.024,
                    0.00048,
                    "stamp" + key,
                    0.00012,
                    r @ RZ(pi / 2 + side * pi / 2),
                    k=64,
                )
                s.ring((0.285, 0.0287, side * 0.0503), 0.024, 0.001, "copper", R=r)
                for j in range(6):
                    th = j * pi / 3
                    s.cyl(
                        (0.285 + 0.029 * cos(th), 0.0287 + 0.029 * sin(th), side * 0.0486),
                        0.00186,
                        0.0015,
                        "nickel",
                        0.0002,
                        r,
                        k=6,
                    )


def vents(s, p, w, h, mat="black", R=I, slots=8):
    with s.group(xform=T(p) @ R):
        s.box((0, 0, 0), (w, 0.0051, h), mat, 0.0017)
        for i in range(slots):
            z = (i + 0.5 - slots / 2) * h / slots
            s.box((0, -0.004, z), (0.951 * w, 0.006, 0.21 * h / slots), "steel", 0.00038, RX(0.42))


def arriere(s):
    # Blackened panels surrounding the older perforated loudspeaker.
    s.box((0, 0.477, 0.34), (1.10, 0.056, 0.81), "panel", 0.016)
    s.box((0, 0.442, 0.323), (0.672, 0.032, 0.589), "wire", 0.011)
    s.box((0, 0.422, 0.331), (0.562, 0.019, 0.548), "fan", 0.012)
    for side in (-1, 1):
        for i in range(18):
            s.box(
                (side * 0.142, 0.409, 0.105 + i * 0.026), (0.275, 0.019, 0.0105), "panel", 0.0014, RX(0.22)
            )
            s.box((side * 0.142, 0.399, 0.099 + i * 0.026), (0.275, 0.001, 0.001), "black")
        s.box((side * 0.287, 0.413, 0.319), (0.023, 0.041, 0.60), "steel", 0.003)
        s.box((side * 0.287, 0.388, 0.29), (0.006, 0.011, 0.53), "boot", 0.002)
        for i in range(6):
            bolt(s, (side * 0.287, 0.38, 0.068 + i * 0.092), 0.005)
        for i in range(3):
            s.rod(
                (side * (0.35 + i * 0.015), 0.362, 0.017),
                (side * (0.35 + i * 0.015), 0.362, 0.611),
                0.005 + i * 0.00046,
                "wire",
            )
            s.cyl((side * (0.35 + i * 0.015), 0.362, 0.135), 0.0072, 0.06, "iron", 0.00052)
            s.cyl((side * (0.35 + i * 0.015), 0.362, 0.162), 0.0075, 0.005, "warning", 0.00091)
        s.box((side * 0.382, 0.402, 0.344), (0.126, 0.08, 0.543), "case", 0.007)
        for i in range(3):
            s.box(
                (side * 0.375, 0.352, 0.195 + i * 0.143),
                (0.105, 0.042, 0.13),
                "steel" if i % 2 else "iron",
                0.004,
            )
            for j in range(3):
                s.box(
                    (side * (0.348 + 0.027 * j), 0.323, 0.16 + i * 0.143),
                    (0.022, 0.037, 0.034),
                    "boot",
                    0.002,
                )
                s.box(
                    (side * (0.348 + 0.027 * j), 0.303, 0.165 + i * 0.143),
                    (0.011, 0.006, 0.012),
                    "greenLED" if not (i + j) % 3 else "wire",
                    0.001,
                )
            vents(s, (side * 0.374, 0.331, 0.207 + i * 0.143), 0.086, 0.043, slots=5)
            if i % 2:
                nameplate(
                    s,
                    "danger" if side == 1 else "warning2",
                    (side * 0.374, 0.318, 0.383),
                    0.069,
                    0.018,
                    b=0.001,
                    rivets=False,
                )
        s.box((side * 0.444, 0.355, 0.323), (0.045, 0.043, 0.62), "iron", 0.003)
        s.box((side * 0.443, 0.328, 0.314), (0.008, 0.014, 0.481), "cold" if side < 0 else "juice", 0.003)
        s.box((side * 0.311, 0.347, 0.313), (0.016, 0.032, 0.59), "case", 0.003)
        s.rod((side * 0.312, 0.328, 0.048), (side * 0.312, 0.328, 0.589), 0.003, "day")
        for z in (0.04, 0.589):
            s.rod((side * 0.312, 0.328, z - 0.014), (side * 0.312, 0.328, z + 0.014), 0.009, "nickel")
        for i in range(12):
            s.box((side * 0.432, 0.323, 0.12 + i * 0.032), (0.038, 0.005, 0.004), "wire", 0.001)
    # Woven bundle at rear crossed by hand-clipped wire tags.
    for side in (-1, 1):
        for i in range(8):
            p = []
            for t in np.linspace(0, 1, 32):
                p.append(
                    (
                        side * (0.47 - 0.28 * t + 0.014 * cos(t * 4 + i)),
                        0.312 + 0.045 * sin(t * 4.0) + 0.007 * i,
                        0.40 + 0.21 * (1 - (t - 1) ** 2) + 0.03 * sin(t * 5 + i * 0.27) + 0.005 * i,
                    )
                )
            s.tube(
                p,
                0.004 + (0.002 if i % 4 == 0 else 0),
                ["wire", "wire", "boot", "iron", "wire", "red", "wire", "nickel"][i],
                8,
            )
    s.rod((-0.456, 0.372, 0.627), (0.456, 0.372, 0.627), 0.018, "boot")
    s.rod((-0.435, 0.347, 0.612), (0.436, 0.347, 0.612), 0.006, "copper")
    for j in range(13):
        s.box((-0.42 + 0.07 * j, 0.346, 0.628), (0.012, 0.021, 0.048), "iron", 0.002)
        bolt(s, (-0.42 + 0.07 * j, 0.332, 0.619), 0.003)
    s.box((0, 0.348, 0.661), (0.884, 0.064, 0.032), "case", 0.006)
    s.box((0, 0.353, 0.65), (0.712, 0.068, 0.008), "day", 0.003)
    # Tiny disconnected light fittings remain off down the centreline near the ball.
    for i in range(15):
        s.box((0, 0.397, 0.105 + i * 0.031), (0.035, 0.014, 0.01), "iron", 0.001)
    nameplate(s, "warning2", (0, 0.392, 0.069), 0.122, 0.042, b=0.002)


def hood(s):
    # Twelve borrowed seconds. Each mirrored pair follows the time in the
    # simulation, even under high-speed photography.
    for k in range(12):
        s.coat(
            "rent" + str(k),
            "4a362f",
            glow=(2.67, 0.924, 0.195),
            rough=0.274,
            metal=0.32,
            age=0.25,
            size=0.176,
        )
    for side in (-1, 1):
        s.box((side * 0.521, 0.025, 0.288), (0.039, 0.865, 0.869), "cabinet", 0.012)
        s.box((side * 0.496, 0.032, 0.32), (0.021, 0.793, 0.762), "peacock", 0.008)
        s.box((side * 0.483, 0.015, 0.35), (0.024, 0.687, 0.468), "case", 0.003)
        for i in range(19):
            z = 0.142 + 0.022 * i
            s.box((side * 0.47, 0.061, z), (0.011, 0.50, 0.009), "iron", 0.0018, RY(-side * 0.57))
        for j in range(12):
            z = 0.155 + 0.022 * j
            for y in (-0.174, 0.222):
                s.box((side * 0.461, y, z), (0.017, 0.019, 0.017), "nickel", 0.0021)
                s.ring((side * 0.46, y, z), 0.0064, 0.0012, "brassrim", R=RX(pi / 2), k=24, j=6)
            s.rod((side * 0.463, -0.172, z), (side * 0.463, 0.221, z), 0.006, "black", k=16)
            s.rod((side * 0.458, -0.168, z), (side * 0.458, 0.215, z), 0.0042, "rent" + str(j), k=16)
            for y in (-0.137, 0.142):
                s.box((side * 0.457, y, z), (0.009, 0.0036, 0.022), "iron", 0.0006)
        for j in (-1, 1):
            s.box((side * 0.46, j * 0.299, 0.33), (0.034, 0.048, 0.68), "panel", 0.0045)
            s.rod(
                (side * 0.446, j * 0.287, 0.067),
                (side * 0.446, j * 0.287, 0.576),
                0.0059,
                "juice" if side > 0 else "cold",
            )
            for k in range(6):
                s.box((side * 0.465, j * 0.299, 0.097 + 0.092 * k), (0.04, 0.057, 0.014), "steel", 0.002)
                bolt(s, (side * 0.446, j * 0.294, 0.097 + 0.092 * k), 0.004, R=RY(-side * pi / 2))
        with s.group(xform=T(side * 0.452, -0.257, 0.31) @ RZ(-side * pi / 2)):
            # Their side reflexes are lines of different lengths, not RGB wall washes.
            s.box((0, 0, 0), (0.043, 0.014, 0.482), "iron", 0.003)
            for i in range(2):
                s.rod(
                    (-0.009 + 0.018 * i, -0.012, -0.203),
                    (-0.009 + 0.018 * i, -0.012, 0.222 - 0.044 * i),
                    0.0042,
                    "day" if i == 0 else "dream",
                    k=18,
                )
            for i in range(10):
                s.box((0, -0.012, -0.19 + i * 0.045), (0.04, 0.014, 0.0034), "boot", 0.0013)
        for k in range(3):
            s.rod(
                (side * (0.44 + 0.016 * k), -0.394, 0.63),
                (side * (0.44 + 0.016 * k), 0.311, 0.63),
                0.007,
                "steel",
            )
            for j in range(7):
                s.box(
                    (side * (0.44 + 0.016 * k), -0.33 + j * 0.1, 0.63),
                    (0.017, 0.012, 0.022),
                    "nickel",
                    0.002,
                )
        xf = RZ(-side * pi / 2)
        for i in range(2):
            s.box((side * 0.464, -0.079 + 0.267 * i, 0.588), (0.065, 0.257, 0.15), "panel", 0.004)
            vents(s, (side * 0.432, -0.079 + 0.267 * i, 0.574), 0.211, 0.071, R=xf, slots=6)
            nameplate(
                s,
                "danger" if not i else "warning2",
                (side * 0.43, -0.156 + 0.331 * i, 0.64),
                0.075,
                0.02,
                b=0.0014,
                R=xf,
            )
        s.rod((side * 0.475, -0.322, 0.089), (side * 0.475, 0.346, 0.089), 0.021, "fan", 16)
        s.rod((side * 0.475, -0.322, 0.056), (side * 0.475, 0.346, 0.056), 0.012, "iron")
        s.box((side * 0.491, -0.371, 0.32), (0.078, 0.08, 0.81), "case", 0.011)
        s.box((side * 0.469, -0.381, 0.312), (0.019, 0.074, 0.792), "copper", 0.003)
        s.box((side * 0.451, -0.383, 0.313), (0.015, 0.075, 0.79), "panel", 0.003)
        s.box((side * 0.445, -0.346, 0.316), (0.008, 0.012, 0.647), "dream", 0.0015)
        for j in range(8):
            s.box((side * 0.472, -0.369, 0.027 + 0.081 * j), (0.079, 0.049, 0.008), "iron", 0.0012)
            s.box((side * 0.472, -0.418, 0.027 + 0.081 * j), (0.053, 0.012, 0.009), "steel", 0.002)
            bolt(s, (side * 0.49, -0.425, 0.027 + 0.081 * j), 0.0034)
        s.box((side * 0.477, -0.425, 0.321), (0.018, 0.005, 0.491), "brick", 0.002)
        s.box((side * 0.477, -0.429, 0.321), (0.003, 0.004, 0.447), "juice", 0.0011)
    s.box((0, 0.04, 0.732), (1.122, 0.958, 0.076), "case", 0.013)
    for i in range(10):
        s.box((0, -0.283 + 0.067 * i, 0.688), (0.979, 0.032, 0.012), "iron", 0.002)
    s.box((0, -0.236, 0.658), (0.713, 0.095, 0.044), "panel", 0.006)
    for j in range(2):
        s.rod((-0.344, -0.245 + 0.043 * j, 0.636), (0.344, -0.245 + 0.043 * j, 0.636), 0.012, "day")
    for j in (-1, 1):
        s.box((0.346 * j, -0.222, 0.651), (0.018, 0.109, 0.056), "wire", 0.003)
    s.box((0, -0.384, 0.676), (0.918, 0.081, 0.089), "panel", 0.008)
    s.box((0, -0.421, 0.677), (0.897, 0.021, 0.062), "steel", 0.004)
    s.box((0, -0.43, 0.677), (0.878, 0.017, 0.042), "black", 0.003)
    for j in range(-44, 45):
        x = 0.0095 * j
        s.box((x, -0.436, 0.677), (0.006, 0.018, 0.031), "iron" if j % 5 else "brassrim", 0.0012, RZ(0.27))


def body(s):
    from . import air

    palette(s)
    arcade_material(s)
    players(s)
    express(s)
    air.install(s)
    foot(s)
    arriere(s)
    hood(s)


def install(s):
    s.air("27262e", "131b23", "130e13", "26354a", 0.057, 0.57)
    s.light("key", (-0.282, -0.235, 0.584), "ffe2ba", 0.134, (0.282, -0.235, 0.584), 0.05, shadow=0.79)
    s.light("blue", (-0.435, -0.18, 0.27), "42cfeb", 0.114, (-0.411, 0.213, 0.4), 0.045, shadow=0.53)
    s.light("vermillion", (0.425, -0.19, 0.275), "ff4b29", 0.137, (0.43, 0.225, 0.42), 0.041, shadow=0.54)
    s.light("rim1", (-0.252, 0.349, 0.561), "3de2ec", 0.098, (-0.01, 0.324, 0.572), 0.047, shadow=0.71)
    s.light("rim2", (0.251, 0.338, 0.56), "ffa26a", 0.088, (0.015, 0.33, 0.589), 0.041, shadow=0.67)
    s.light("fill", (-0.4, -0.74, 0.26), "91baff", 0.061, (0.29, -0.875, 0.36), 0.15, shadow=0.48)
    s.light("topfill", (-0.164, -0.06, 0.594), "acebf3", 0.064, (0.173, -0.06, 0.594), 0.027, shadow=0.37)
    s.light(
        "feet",
        (-0.305, -0.286, 0.026),
        "ef864b",
        0.013,
        (0.306, -0.286, 0.021),
        0.027,
        reach=0.37,
        target=(0, 0.2, 0.14),
        cone=(76, 49),
        shadow=0.3,
    )
    s.light(
        "alley",
        (-0.35, -0.69, 0.573),
        "ffa56a",
        0.175,
        (0.265, -0.68, 0.598),
        0.115,
        reach=1.47,
        shadow=0.58,
    )
    s.light(
        "rail",
        (-0.485, -0.8, 0.555),
        "7da5ff",
        0.14,
        (-0.413, -0.74, 0.736),
        0.065,
        reach=1.71,
        shadow=0.42,
    )
    s.light("atball", (0, 0, 0), "ff9c48", 0.00049, r=0.023, reach=0.13, shadow=0.0, primary=2)


def grade(s, mode, amount=1.0):
    for k in range(12):
        s.lit("rent" + str(k), 0.0)
    for name in ["port", "starboard"]:
        s.lit(name, 0.003)
    # Settings for three different hours in the arcade.
    corp = 1.0 if mode == "work" else 0.0
    money = 1.0 if mode in ("play", "silver") else 0.0
    low = 1.0 if mode == "dark" else 0.0
    scale = dict(
        day=corp + 0.02 * money,
        juice=0.47 * corp + 0.25 * money,
        cold=0.5 * corp + 0.37 * money,
        dream=0.15 * corp + 1.1 * money,
        greenLED=0.45 * corp + 0.045 * money,
        amber=0.11,
        gatetube=0.43 * corp + 0.65 * money + 0.33 * (mode == "tape") + 0.07 * low,
        gateflank=0.055,
        ball=0.94,
        vermillion=money,
    )
    for k in "LR":
        scale[k + "pilot"] = 0.32 * corp + 0.52 * money + 0.037
        scale[k + "rim"] = 0.51 * corp + 0.74 * money + 0.18 * (mode == "tape") + 0.013
        scale["strike" + k] = 0.33 * corp + 0.37 * money + 0.059
    for k, f in scale.items():
        s.lit(k, f)
    power = {
        "key": 0.9 * corp + 0.14 * money,
        "blue": 0.7 * corp + 0.66 * money + 0.22 * (mode == "tape") + 0.04,
        "vermillion": 0.49 * corp + 0.55 * money + 0.16 * (mode == "tape") + 0.035,
        "rim1": 0.85 * corp + 0.57 * money + 0.088,
        "rim2": 0.68 * corp + 1.4 * money + 0.06,
        "fill": 1.0 * corp + 0.32 * money + 0.21,
        "topfill": corp,
        "feet": 0.31 * corp + 0.96 * money + 0.08,
        "alley": 0.18 + 0.26 * money,
        "rail": 0.71 + 0.5 * (mode == "tape"),
    }
    for k, f in power.items():
        s.power(k, f * amount)
    s.power("atball", 0)


def ball_light(s, track, t):
    s.power("atball", 1.0)
    p = track.ball(t)
    lamp = s.lamps[s.practicals["atball"]]
    lamp[0:3] = lamp[3:6] = p


def relight(s, mode):
    grade(s, mode)
    s.air("142027", "0c181e", "0c181a", "364943", 0.04, 0.72)
    if mode == "work":
        # Overheated commercial fluorescence. The only riches the company pays for are in the highlights.
        s.air("142027", "0c181e", "0c181a", "364943", 0.04, 0.72)
        for k, c, watts in [
            ("key", "defffe", 0.169),
            ("blue", "8ab6a5", 0.024),
            ("vermillion", "f77844", 0.038),
            ("rim1", "68ffd6", 0.131),
            ("rim2", "f5e3aa", 0.075),
            ("fill", "98cfcc", 0.029),
            ("topfill", "fff4da", 0.061),
            ("feet", "ff6025", 0.008),
            ("alley", "ff8c35", 0.034),
            ("rail", "c4e9ee", 0.36),
        ]:
            s.power(k, watts, c)
        s.lit("day", 1, "adffef")
        s.lit("juice", 0.2)
        s.lit("gatetube", 0.47)
        s.lit("dream", 0.006)
        s.lit("greenLED", 0.25)
        s.lit("ball", 1.0)
    elif mode == "play":
        s.air("1d1c27", "19121c", "1d0f15", "372e30", 0.042, 0.64)
        for k, c, watts in [
            ("key", "ffb770", 0.04),
            ("blue", "3686bb", 0.046),
            ("vermillion", "ff342a", 0.038),
            ("rim1", "9cddb7", 0.16),
            ("rim2", "ffa26d", 0.237),
            ("fill", "92a9b6", 0.021),
            ("topfill", "ffd6ba", 0.002),
            ("feet", "ff9646", 0.021),
            ("alley", "ff8a3e", 0.057),
            ("rail", "6765ee", 0.12),
        ]:
            s.power(k, watts, c)
        s.lit("gatetube", 0.53)
        s.lit("dream", 0.716)
        s.lit("cold", 0.124)
        s.lit("juice", 0.187)
        s.lit("ball", 1.06)
    else:
        s.power("rim1", 0.068, "4a9897")
        s.power("vermillion", 0.012, "ff3b24")
        s.power("rim2", 0.062, "de3941")
        s.power("rail", 0.26, "4f76b9")
        s.power("alley", 0.04, "e45834")
