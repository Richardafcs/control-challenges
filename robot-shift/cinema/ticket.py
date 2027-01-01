"""Print shop. Carbon copy, engraved rental glass, transport legend."""

from PIL import Image, ImageDraw
import numpy as np
from math import cos, sin
from .enamel import disk, eye, fit, swallow, caution, polygon, sign


def paystub():
    # Two lines of carbon copy on a remnant of perforated timecard.
    w, h = 1440, 694
    im = Image.new("RGBA", (w, h), "#f4d795")
    d = ImageDraw.Draw(im)
    ink = "#291e21"
    red = "#972c18"
    green = "#1c5554"
    d.rectangle((69, 0, w - 70, h), fill="#ffe6b2")
    for j in (0, 1):
        x = 33 + j * (w - 66)
        for y in range(22, h, 64):
            disk(d, (x, y), 14, (0, 0, 0, 0))
        x = 94 + j * (w - 188)
        d.line((x, 0, x, h), fill=red, width=4)
        d.line((x + 8, 0, x + 8, h), fill=red, width=2)
    for y, b in ((125, 5), (133, 2), (365, 3), (585, 4), (592, 2)):
        d.line((96, y, w - 96, y), fill=red if y != 365 else ink, width=b)
    d.line((556, 134, 556, 587), fill=red, width=3)
    # The small two-colour birds carry through from the enamel.
    swallow(d, 192, 66, 52, green, 1, 0.03)
    swallow(d, 300, 66, 52, red, -1, 0.03)
    disk(d, (246, 63), 9, red)
    fit(d, (369, 21, 561, 80), "双燕球社 ・ 交班单", "ming", ink, space=6)
    fit(d, (980, 18, 329, 83), "07 + 08", "mono", red)
    for y, k, num, unit, txt in [
        (153, "工 时", "12", "小时", "HOURS"),
        (379, "工 资", "1", "枚", "TOTAL PAY"),
    ]:
        fit(d, (148, y + 2, 370, 117), k, "ming", ink)
        fit(d, (148, y + 143, 370, 38), txt, "press", red, space=10)
        fit(d, (556, y + 4, 323, 165), num, "num", ink, align=0.82)
        fit(d, (884, y + 24, 408, 138), unit, "ming", ink)
        if len(unit) == 1:
            disk(d, (1246, y + 96), 65, None, red, 6)
            disk(d, (1246, y + 96), 54, None, red, 2)
            eye(d, 1246, y + 96, 80, red, "#ffe6b2")
    fit(
        d,
        (135, 614, 1157, 47),
        "TWIN  SWALLOW     /     SHIFT  PAY     /     No.   00365",
        "heavy",
        ink,
        space=2,
    )
    for j in range(w // 11 + 1):
        polygon(d, [(j * 11, 0), (j * 11 + 5, 5 + (j % 5)), (j * 11 + 11, 0)], (0, 0, 0, 0))
    g = np.random.default_rng(829)
    u = np.asarray(im).astype("f")
    y, x = np.mgrid[:h, :w].astype("f")
    strength = (
        1.0 + g.standard_normal((h, w), dtype="f") * 0.051 + np.minimum(0.07, g.normal(size=(h, 1)) * 0.028)
    )
    strength += np.where((y % 5 < 1), 0.115, 0)
    strength += 0.103 * np.exp(-(((x - 870 - y * 0.08) / 7.0) ** 2)) - 0.092 * np.exp(
        -(((x - 881 - y * 0.08) / 8.0) ** 2)
    )
    strength *= (
        1.0 - 0.123 * np.exp(-(((x - 140) / 52.0) ** 2)) - 0.166 * np.exp(-(((x - w + 118) / 60.0) ** 2))
    )
    u[:, :, :3] *= strength[:, :, None]
    return np.clip(u, 0, 255).astype("B")


def eyeprice(w=1300, h=618):
    im = Image.new("RGB", (w, h), "#131b22")
    d = ImageDraw.Draw(im)
    g = "#96e4d0"
    y = "#ffdc92"
    c = "#141b22"
    d.rounded_rectangle((16, 16, w - 17, h - 17), 43, outline="#c99c69", width=5)
    d.rounded_rectangle((27, 27, w - 28, h - 28), 35, outline="#655d58", width=3)
    eye(d, 304, 211, 402, g, c)
    for k in (-1, 1):
        for a in [-0.53, 0, 0.53]:
            d.line(
                (304 + 129 * sin(a), 211 + 136 * cos(a) * k, 304 + 159 * sin(a), 211 + 164 * cos(a) * k),
                fill=g,
                width=7,
            )
    fit(d, (562, 65, 595, 213), "开 眼", "ming", y, space=3)
    fit(d, (557, 309, 606, 53), "SIGHT   FOR   RENT", "press", y, space=12)
    d.rounded_rectangle((49, 404, w - 50, h - 54), 18, fill="#cd4927")
    fit(d, (88, 419, 134, 124), "1", "num", "#fff4be")
    fit(d, (235, 432, 134, 104), "枚", "han", "#fff4be")
    d.line((481, 483, 621, 483), fill=y, width=8)
    polygon(d, [(643, 483), (600, 456), (600, 510)], y)
    fit(d, (671, 418, 235, 127), "12", "num", "#fff4be")
    fit(d, (921, 429, 122, 109), "秒", "han", "#fff4be")
    fit(d, (1065, 473, 139, 51), "SEC", "press", "#ffe0af", space=6)
    return im


def mylar():
    w, h = 1420, 325
    im = Image.new("RGB", (w, h), "#362921")
    d = ImageDraw.Draw(im)
    ink = "#ffcf75"
    d.rounded_rectangle((16, 16, w - 16, h - 16), radius=27, outline="#cc9352", width=7)
    for i in range(2):
        x = 196 - i * 59
        polygon(d, [(x, 92), (x, 228), (x - 90, 160)], ink)
    fit(d, (249, 39, 1061, 146), "免费重放动作", "han", "#f5d197", space=22)
    fit(d, (202, 222, 1082, 60), "REPEAT   LAST   MOVES      /      FREE", "press", "#d69247", space=8)
    return im


def arrow_label(t, sub, hue):
    w, h = 768, 206
    im = Image.new("RGB", (w, h), "#141e20")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 11, w - 10, h - 11), radius=24, outline=hue, width=4)
    fit(d, (26, 21, 716, 102), t, "han", hue, space=12)
    fit(d, (28, 136, 712, 41), sub, "press", hue, space=4)
    return im


def manufacture(s):
    for key, col, em in [
        ("ticker", "efda9c", (1.55, 0.57, 0.155)),
        ("sensor", "e94124", (1.0, 0.18, 0.082)),
        ("look", "7edde4", (0.33, 2.68, 2.94)),
        ("reelight", "93aa8d", (0.342, 1.15, 0.974)),
    ]:
        s.coat(key, col, glow=em, rough=0.29, metal=0.23)
    for key, col, r, m in [
        ("audit", "343324", 0.45, 0.44),
        ("verdig", "48544d", 0.38, 0.47),
        ("ear", "ad2a1b", 0.27, 0.45),
        ("lever", "b7b095", 0.26, 0.83),
        ("darkglass", "111413", 0.226, 0.24),
        ("oxblood", "49191a", 0.45, 0.16),
        ("store", "622d26", 0.31, 0.48),
        ("banknote", "f4e0c3", 0.91, 0),
        ("tapedust", "21161a", 0.54, 0.18),
        ("counter", "171411", 0.59, 0.23),
    ]:
        s.coat(
            key,
            col,
            rough=r,
            metal=m,
            age=0.87,
            size=0.168,
            kind=3 if key in ("store", "verdig", "ear") else 0,
        )
    sign(
        s,
        "price",
        eyeprice(),
        back=(0.29, 0.37, 0.52),
        radiance=(1.37, 1.29, 1.19),
        metal=0.17,
        rough=0.31,
        wear=0.46,
        spec=0.47,
    )
    sign(
        s,
        "rebate",
        paystub(),
        back=(0.81, 0.89, 0.94),
        radiance=(0.137, 0.148, 0.112),
        metal=0.032,
        rough=0.78,
        spec=0.27,
    )
    sign(s, "memory", mylar(), back=(0.34, 0.33, 0.29), radiance=(1.5, 1.38, 1.26), wear=0.44, spec=0.59)
    sign(s, "cash", arrow_label("下 班", "SHIFT ENDED", "#ff7b43"), radiance=(1.63, 1.26, 1.21), wear=0.41)
    sign(s, "insert", arrow_label("投 币", "INSERT TOKEN", "#f4cc83"), radiance=0.76, wear=0.53)
    sign(s, "vcode", caution(736, 212, "严禁改装", "NO MODIFICATIONS", tone="#da7f47"), wear=0.97)
