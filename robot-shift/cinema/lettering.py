"""Original title treatment and the distinction between score and story."""

from functools import lru_cache
import numpy as np
import cv2
from PIL import Image, ImageDraw
from .studio import glow_gauss
from .enamel import fit, disk, swallow
from .edit import SHOTS, at, edge

W, H = 1920, 804


@lru_cache(12)
def words(style="brush", weight=1):
    image = Image.new("RGB", (W, H), "black")
    g = ImageDraw.Draw(image)
    cream = "#ffe0a1"
    v = "#ff5137"
    if style in ("brush", "pen", "sweep", "ming", "cell"):
        fit(g, (472, 166, 338, 338), "借", style, cream)
        fit(g, (762, 203, 332, 343), "光", style, cream)
        fit(g, (512, 573, 554, 52), "ROBOT SHIFT", "press", "#fbddb5", space=18)
        g.rounded_rectangle((1056, 228, 1122, 322), radius=10, outline=v, width=4)
        fit(g, (1064, 232, 50, 39), "双", "ming", v)
        fit(g, (1064, 274, 50, 39), "燕", "ming", v)
    elif style == "credit":
        left, right = "#95d2bc", "#ef8362"
        for text, serial, x, ink in [("青燕", "07   QING", 664, left), ("赤燕", "08   CHI", 1256, right)]:
            fit(g, (x - 185, 189, 370, 141), text, "brush", ink, space=8)
            fit(g, (x - 185, 364, 370, 26), serial, "num", ink, space=6)
        swallow(g, 899, 260, 44, left, 1, 0.14)
        swallow(g, 1021, 260, 44, right, -1, 0.12)
        disk(g, (960, 255), 7, cream)
        fit(
            g,
            (140, 535, 1640, 33),
            "球局仿真   MuJoCo      /      配乐与拟音   Sound      /      剧情虚构",
            "thin",
            "#c4b296",
            space=3,
        )
        fit(
            g,
            (200, 602, 1520, 24),
            "SIMULATED RALLIES    /    FICTIONAL CHARACTERS",
            "light",
            "#b9ab94",
            space=5,
        )
    return np.asarray(image)


@lru_cache(12)
def layer(w, h, style):
    data = cv2.resize(words(style).astype("f") / 255.0, (w, h), interpolation=cv2.INTER_AREA)
    coef = 0.06 if style == "credit" else 0.29
    glow = glow_gauss(data, w * 0.009) * coef + glow_gauss(data, w * 0.024) * (0.6 * coef)
    return data, glow


def roll(base, j, style="brush"):
    h, w = base.shape[:2]
    if j < at("title"):
        if j < 8:
            return np.uint8(np.rint(base * edge(j, 0, 8)))
        return base
    credit = j >= at("credit")
    sh = SHOTS["credit" if credit else "title"]
    f = j + 0.5 - sh.offset
    if credit:
        # Hold black for the rain. Fade the production line first. The names
        # from the shift tags have the last word.
        text, bloom = layer(w, h, "credit")
        v = text + bloom
        split = round(h * 0.577)
        v[split:] *= edge(f, 21, 15) * (1.0 - edge(f, sh.frames - 48, 11))
        left, right = round(w * 0.491), round(w * 0.509)
        a = edge(f, 19, 17)
        b = edge(f, 26, 17)
        v[:split, :left] *= a
        v[:split, left:right] *= edge(f, 37, 14)
        v[:split, right:] *= b
        v[:split] *= 1.0 - edge(f, sh.frames - 25, 18)
    else:
        x, y = layer(w, h, style)
        a = edge(f, 11, 21)
        r = (1.0 - 0.46 * edge(f, 4, 22)) * (1.0 - edge(f, sh.frames - 29, 23))
        v = base.astype("f") * (r / 255.0)
        v = v * (1.0 - a * x.max(axis=-1, keepdims=True)) + (x + y) * a
        v *= 1.0 - edge(f, sh.frames - 16, 12)
    return np.uint8(np.clip(v * 255 + 0.5, 0, 255))
