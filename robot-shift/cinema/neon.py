"""Metal sign boxes, hand-lettered backs and real tubular outlines."""

import cv2
import numpy as np
from PIL import Image, ImageDraw
from math import pi, sin, cos
from .enamel import fit, sign, roughened, SWALLOW, bolt
from .studio import v, I, RX, RY, RZ, T, rgb, normal


def neon_palette(s):
    for k, c, w in [
        ("vermilionGas", "ff3417", 7.9),
        ("dragon", "ff4d23", 10.6),
        ("jadeite", "12ffcd", 5.18),
        ("chalk", "ffdfae", 4.4),
        ("ivoryGas", "ffad55", 5.2),
        ("vapor", "49bcf2", 7.4),
        ("rose", "fe3c32", 6.1),
        ("york", "ffce5d", 3.41),
        ("leafy", "7be887", 3.1),
        ("old", "ec5d30", 2.81),
        ("blanket", "3178f2", 2.4),
        ("plum", "ff447e", 4.25),
    ]:
        s.coat(k, rgb(c) * 0.62 + 0.019, rgb(c) * w, rough=0.22, metal=0.13, spec=0.83, age=0.17, size=0.85)
    s.coat("tubeseat", "181920", rough=0.49, metal=0.31, age=0.88, size=0.55)
    s.coat("oled", "524741", rough=0.37, metal=0.25, age=0.91, bump=0.22, size=0.63)
    s.coat("zinc", "4a4841", rough=0.54, metal=0.62, age=0.88, size=0.95)
    s.coat("greenIron", "235044", rough=0.51, metal=0.49, age=0.9, kind=3, size=0.9)
    s.coat("epoxy", "71201d", rough=0.26, metal=0.37, kind=3, age=0.95, size=0.84)
    s.coat("felt", "101324", rough=0.48, metal=0.14, age=0.8, size=0.44)


def tuples(p):
    return [tuple(float(e) for e in q) for q in p]


def drawn_text(words, face, w=1824, h=432, space=7, vertical=False, m=0.09):
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    if not vertical:
        fit(d, (m * 0.59 * h, h * m, w - m * h * 1.18, h * (1 - 2 * m)), words, face, 255, space=space)
    else:
        hh = (h - m * w) / len(words)
        for i, ch in enumerate(words):
            fit(d, (m * w, hh * i + m * w * 0.5 + 0.05 * hh, w * (1 - 2 * m), hh * 0.9), ch, face, 255)
    return np.asarray(im)


def tube_paths(alpha, w, h, tolerance=0.9, tmin=3, smooth=1):
    height, width = alpha.shape
    contours, _ = cv2.findContours((alpha > 127).astype("B"), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for outline in contours:
        if cv2.arcLength(outline, True) < tmin:
            continue
        p = cv2.approxPolyDP(outline, tolerance, True).reshape(-1, 2)
        if len(p) < 3:
            continue
        p = (p / v(width, height) - 0.5) * v(w, -h)
        if smooth:
            u = np.roll(p, -1, axis=0)
            z = normal(u - p) * np.minimum(
                np.linalg.norm(u - p, axis=1, keepdims=True) * 0.31, 0.0054 * min(w, h)
            )
            p = np.stack((p + z, u - z), axis=1).reshape(-1, 2)
        yield np.vstack([p, p[0]])


def lightprint(alpha, paint, base="18282b", rim="#e49f76", grain=0.79, key=25):
    h, w = alpha.shape
    edge = alpha.astype(np.float32)[:, :, None] / 255.0
    offset = np.roll(np.roll(edge, max(1, w // 290), axis=1), max(1, h // 180), axis=0)

    def bw(c):
        if c[0] == "#":
            c = c[1:]
        return np.array([int(c[i : i + 2], 16) for i in [0, 2, 4]], "f")

    late = offset * (1 - edge)
    body = bw(base) * (1 - edge) + bw(paint) * edge + bw(rim) * late * 0.64
    im = Image.fromarray(np.uint8(body.clip(0, 255)))
    return roughened(im, grain, key)


def strokes(s, alpha, w, h, ch, r, z=0.0, tol=1.27, smooth=True, support=True):
    points = tube_paths(alpha, w, h, tol, 9, smooth)
    for i, curve in enumerate(points):
        s.tube(np.c_[curve, np.full(len(curve), z)], r, ch, 7)
        if support and len(curve) > 9:
            for p in curve[:: max(15, len(curve) // 3)]:
                s.rod((*p, z - 0.037), (*p, z - 0.0014), r * 0.76, "tubeseat", 6)


def rect(s, w, h, r, z, thickness, mat, k=9):
    path = []
    for a in range(4):
        p = pi * a / 2
        for t in np.linspace(p, p + pi / 2, k):
            path.append(
                (
                    (w / 2 - r) * (1 if a in (0, 3) else -1) + r * cos(t),
                    (h / 2 - r) * (1 if a < 2 else -1) + r * sin(t),
                    z,
                )
            )
    s.tube(path + [path[0]], thickness, mat, k=7)


def corona(s, x, y, w, c, r, z=0.05, repeat=0):
    pts = v(x, y) + SWALLOW * w
    right = np.c_[pts, np.full(len(pts), z)]
    s.tube(right, r, c, k=8)


def arcade(s, p, turn=0):
    # A sign that remains legible in raking light after the tubes go out.
    face = "brush"
    w, h = 3.34, 0.942
    nt = 1820
    mask = drawn_text("双燕球社", face, nt, 412, 25)
    sign(
        s,
        "inning",
        lightprint(mask, "deac5b", "611719", rim="e44829", grain=0.966),
        metal=0.48,
        rough=0.4,
        back="d1b9b8",
    )
    sign(
        s,
        "electric",
        lightprint(mask, "fc8d3f", "080303", rim="e1361a", grain=0.31),
        radiance=(0.75, 0.58, 0.35),
        rough=0.56,
    )
    with s.group(xform=T(p) @ RZ(turn) @ RX(pi / 2)):
        s.box((0, 0, -0.16), (w + 0.092, h + 0.036, 0.246), "panel", 0.044)
        s.box((0, 0, -0.057), (w + 0.044, h, 0.099), "zinc", 0.023)
        s.box((0, 0, -0.014), (w - 0.029, h - 0.038, 0.033), "epoxy", 0.016)
        s.box((0, 0, 0.006), (w - 0.08, h - 0.085, 0.024), "wine", 0.01)
        for i in range(10):
            x = -w / 2 + 0.14 + (w - 0.28) * i / 9
            s.box((x, -h / 2 - 0.058, -0.092), (0.052, 0.076, 0.167), "zinc", 0.006)
            bolt(s, (x, 0.426, 0.003), 0.009, "steel", I)
        # Signletter display in the middle with its original, darker painted back.
        s.panel((0, 0.093, 0.021), (2.871, 0.65), "inning", I)
        with s.group(xform=T(0, 0.093, 0)):
            strokes(s, mask, 2.871, 0.65, "dragon", 0.0072, 0.068, 1.14)
        # Brass seam stitches on mismatched old and new panels.
        for a in (-1, 1):
            s.box((a * 1.516, 0.022, 0.036), (0.012, 0.72, 0.012), "brassrim", 0.004)
            for j in range(12):
                s.cyl(
                    (a * 1.548, -0.304 + j * 0.06, 0.041),
                    0.0103,
                    0.024,
                    "jadeite" if (j + 1) % 6 else "chalk",
                    0.004,
                    k=13,
                )
        rect(s, 3.255, 0.884, 0.074, 0.022, 0.013, "vermilionGas")
        rect(s, 3.176, 0.806, 0.074, 0.048, 0.0064, "ivoryGas")
        # Wings converge on a split, gas-filled ball.
        s.box((0, -0.302, 0.014), (2.943, 0.16, 0.012), "greenIron", 0.004)
        for side in (-1, 1):
            for j in range(3):
                s.rod(
                    (0.851 * side, -0.302 + 0.034 * (j - 1), 0.068),
                    ((1.45 - 0.08 * abs(j - 1)) * side, -0.302 + 0.034 * (j - 1), 0.068),
                    0.0075,
                    "jadeite",
                )
            with s.group(xform=T(side * 1.113, -0.306, 0.101) @ RY(pi if side == 1 else 0)):
                bird = SWALLOW * v(0.173, 0.116)
                s.tube(np.c_[bird, np.zeros(len(bird))], 0.0083, "chalk", 7)
        face2 = drawn_text("TWIN  SWALLOW", "press", 1250, 116, 15, m=0.036)
        with s.group(xform=T(0, -0.3, 0)):
            strokes(s, face2, 1.57, 0.146, "jadeite", 0.00483, 0.056, 1.02, True, False)
        for x in (-1.64, 1.64):
            for y in (-0.316, 0.316):
                s.box((x, y, 0.028), (0.021, 0.068, 0.047), "zinc", 0.005)
    # Grounded cantilever. Short oil drips in the folded plate.
    for side in (-1, 1):
        s.rod(
            (p[0] + 1.319 * side, p[1] + 0.169, p[2] + 0.202),
            (p[0] + 1.329 * side, 0.81, p[2] + 0.42),
            0.044,
            "iron",
        )
        s.rod(
            (p[0] + 1.319 * side, p[1] + 0.189, p[2] - 0.205),
            (p[0] + 1.329 * side, 0.81, p[2] + 0.42),
            0.024,
            "zinc",
        )


def blade(s, key, p, words, sz, angle, c, style=0, double=True, back=None, cap=None, face=None):
    # Two faces of a parasitic projecting sign, sharing the folding seam.
    w, h = sz
    vlong = h > w
    fac = face or ("cell", "han", "ming", "brush", "han")[style % 5]
    n = round(318 * w / min(w, h))
    m = round(318 * h / min(w, h))
    mask = drawn_text(words, fac, n, m, space=10, vertical=vlong, m=0.093)
    color = ["eab774", "e59062", "ffd983", "eec3aa", "ff9b88"][style % 5]
    backing = back or ["193634", "511b1b", "28354a", "192524", "7e2725"][style % 5]
    im = lightprint(mask, color, backing, grain=0.934, key=sum(map(ord, key)))
    light = 0.28 if style % 3 else 0.129
    sign(s, key, im, metal=0.41, rough=0.4, radiance=light, back="c9aec0")
    extra = min(w, h)
    stroke = extra * 0.014
    with s.group(xform=T(p) @ RZ(angle)):
        s.box((0, 0, 0), (w + 0.063, 0.187, h + 0.063), "zinc", 0.032)
        s.box((0, 0, 0), (w + 0.021, 0.203, h + 0.027), "tubeseat", 0.026)
        for side in (-1, 1):
            if side == 1 and not double:
                continue
            with s.group(xform=T(0, 0.104 * side, 0) @ RZ(pi if side == 1 else 0) @ RX(pi / 2)):
                s.panel((0, 0, 0.004), (w, h), key, I)
                rect(s, w + 0.024, h + 0.024, 0.036, 0.032, stroke * 0.77, cap or c, k=5)
                if style % 3 == 0:
                    rect(s, w - 0.019, h - 0.019, 0.036, 0.02, stroke * 0.39, "old", k=5)
                strokes(s, mask, w, h, c, stroke * 0.715, 0.048, 2.6, False, False)
                if vlong:
                    for y in (-0.29 * h, 0, 0.29 * h):
                        s.box((-0.491 * w, y, 0.019), (0.04, 0.074, 0.034), "zinc", 0.004)
                        bolt(s, (w * 0.467, y, 0.016), 0.007, "zinc", I)


def lightbox(s, key, p, words, w, h, angle, ink, back, lit, face="han", rev=False):
    vert = h > w
    mask = drawn_text(
        words, face, int(127 * w / min(w, h)), int(127 * h / min(w, h)), space=7, vertical=vert, m=0.12
    )
    im = lightprint(mask, ink, back, grain=0.83, key=sum(map(ord, key)))
    sign(s, key, im, radiance=lit, rough=0.36, metal=0.08)
    with s.group(xform=T(p) @ RZ(angle)):
        s.box((0, 0, 0), (w + 0.078, 0.161, h + 0.078), "panel", 0.022)
        s.box((0, -0.052, 0), (w + 0.025, 0.093, h + 0.025), "zinc", 0.009)
        s.panel((0, -0.099, 0), (w, h), key)
        if rev:
            s.panel((0, 0.082, 0), (w, h), key, RZ(pi) @ RX(pi / 2))
