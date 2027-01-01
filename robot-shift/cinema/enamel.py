"""Signwriting, enamel masks and brass stamps drawn for the diegetic props."""

from pathlib import Path
from functools import lru_cache
from math import cos, sin, tau, pi
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import cv2
from .studio import WORK, V, v, I, RX, RZ, T

LOCAL = Path(__file__).with_name("fonts")
SHAPES = {
    "brush": "MaShanZheng-Regular.ttf",
    "cell": "ZCOOLQingKeHuangYou-Regular.ttf",
    "pen": "LongCang-Regular.ttf",
    "sweep": "LiuJianMaoCao-Regular.ttf",
    "num": "Oxanium%5Bwght%5D.ttf",
}
NAMES = {
    "ming": "opentype/noto/NotoSerifCJK-Bold.ttc",
    "song": "opentype/noto/NotoSerifCJK-Regular.ttc",
    "han": "opentype/noto/NotoSansCJK-Bold.ttc",
    "thin": "opentype/noto/NotoSansCJK-Regular.ttc",
    "press": "opentype/urw-base35/NimbusSansNarrow-Bold.otf",
    "light": "opentype/urw-base35/NimbusSansNarrow-Regular.otf",
    "mono": "truetype/dejavu/DejaVuSansMono.ttf",
    "heavy": "truetype/dejavu/DejaVuSansMono-Bold.ttf",
}


@lru_cache(256)
def typeface(name, pt):
    if name in NAMES:
        fn = Path("/usr/share/fonts") / NAMES[name]
    else:
        fn = LOCAL / (name + ".ttf")
        if not fn.is_file():
            fn = WORK / "type" / SHAPES[name]
    f = ImageFont.truetype(str(fn), int(pt), index=2 if fn.suffix == ".ttc" else 0)
    if name == "num":
        try:
            f.set_variation_by_name("SemiBold")
        except (OSError, ValueError):
            pass
    return f


def fit(draw, box, text, face="han", colour="#ffe7ca", border=0, outline=None, space=0, align=0.5):
    x, y, w, h = box
    font = typeface(face, max(10, round(h)))
    lw = int(border)
    xmin, ymin, xmax, ymax = font.getbbox(text, stroke_width=lw)
    scale = min(w / max(1, xmax - xmin + (len(text) - 1) * space), h / max(1, ymax - ymin))
    font = typeface(face, max(8, round(h * scale)))
    xmin, ymin, xmax, ymax = font.getbbox(text, stroke_width=lw)
    p = x - xmin + (w - (xmax - xmin + (len(text) - 1) * space)) * align
    q = y - ymin + (h - ymax + ymin) * 0.5
    if not space:
        draw.text((round(p), round(q)), text, font=font, fill=colour, stroke_width=lw, stroke_fill=outline)
    else:
        for a in text:
            draw.text((round(p), round(q)), a, font=font, fill=colour, stroke_width=lw, stroke_fill=outline)
            p += font.getlength(a) + space


def disk(d, xy, r, c, line=None, thickness=1):
    x, y = xy
    d.ellipse((x - r, y - r, x + r, y + r), fill=c, outline=line, width=thickness)


def polygon(d, pts, c):
    d.polygon([tuple(p) for p in pts], c)


def roughened(im, worn=0.65, seed=103, chips=0.11):
    a = np.asarray(im.convert("RGBA"), np.float32)
    if not worn:
        return a.astype(np.uint8)
    h, w = a.shape[:2]
    g = np.random.default_rng(seed)

    def layer(m, n):
        return cv2.resize(
            g.standard_normal((m, n), dtype=np.float32), (w, h), interpolation=cv2.INTER_CUBIC
        )

    cloud = layer(9, 13) * 0.056 + layer(26, 42) * 0.052 + layer(93, 117) * 0.042 + layer(h, w) * 0.069
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    d = np.minimum(np.minimum(yy, h - yy), np.minimum(xx, w - xx))
    loss = np.exp(-d / (min(h, w) * 0.042)) + cloud * 1.75
    dye = np.maximum(cloud * 2.1 + 0.4 * layer(6, 203) + loss * 0.62 - 0.68, 0.0)
    pat = 1.0 - worn * (np.clip(dye, 0, 1) * 0.66 + np.clip(loss, 0, 1) * 0.18 + cloud)
    a[:, :, :3] *= pat[..., None]
    for i in range(int(w * h / 1492 * worn)):
        x, y = g.integers(0, w), g.integers(0, h)
        if i % 6 == 1:
            y = g.choice([g.uniform(0, 0.04) * h, h - 1 - g.uniform(0, 0.04) * h])
        le = int(min(w * 0.19, abs(g.standard_t(3)) * w * 0.014))
        r = int(i % 17 == 1) + 1
        q = int(np.round(y))
        t = g.uniform(0, tau)
        v = g.uniform(1.0 - chips * 0.9, 1.0)
        cv2.line(
            a, (int(x), q), (int(x + le * cos(t)), int(y + le * sin(t))), (67 * v, 53 * v, 43 * v, 255.0), r
        )
    return np.clip(a, 0, 255).astype("B")


# Wing tips point away from a shared luminous ball. Entirely original silhouette.
def silhouette():
    # A forked rectrix, swept wrist and a slight crown rather than straight rays.
    p = V([0.794, -0.127])
    pts = [p]
    for ctrl, end in [
        ((0.698, -0.171), (0.582, -0.179)),
        ((0.481, -0.293), (0.298, -0.228)),
        ((0.224, -0.254), (0.088, -0.423)),
        ((-0.148, -0.752), (-0.603, -1.002)),
        ((-0.37, -0.702), (-0.298, -0.524)),
        ((-0.276, -0.412), (-0.257, -0.309)),
        ((-0.2, -0.147), (-0.172, -0.131)),
        ((-0.418, -0.017), (-0.606, -0.057)),
        ((-0.778, -0.099), (-1.053, -0.127)),
        ((-0.791, -0.027), (-0.655, 0.065)),
        ((-0.564, 0.14), (-0.499, 0.166)),
        ((-0.574, 0.306), (-0.687, 0.397)),
        ((-0.826, 0.581), (-0.931, 0.646)),
        ((-0.576, 0.549), (-0.393, 0.36)),
        ((-0.236, 0.21), (-0.089, 0.194)),
        ((-0.104, 0.348), (-0.118, 0.482)),
        ((-0.135, 0.72), (-0.296, 0.942)),
        ((0.077, 0.72), (0.195, 0.466)),
        ((0.271, 0.318), (0.293, 0.176)),
        ((0.313, 0.095), (0.292, 0.076)),
        ((0.473, 0.044), (0.558, -0.062)),
        ((0.627, -0.1), (0.794, -0.127)),
    ]:
        for t in np.arange(1, 8) / 7:
            pts.append((1 - t) ** 2 * p + 2 * t * (1 - t) * V(ctrl) + t * t * V(end))
        p = V(end)
    return V(pts)


SWALLOW = silhouette()


def swallow(d, x, y, r, c, flip=1, a=0):
    m = np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
    polygon(d, SWALLOW @ m * (r * v(flip, 1)) + v(x, y), c)


def badge(w=768, c="#ffe3a6", bg="#14333a", line="#cd5939", twin=True):
    im = Image.new("RGB", (w, w), bg)
    d = ImageDraw.Draw(im)
    for rr, t in ((0.475, 0.011), (0.437, 0.004)):
        disk(d, (w * 0.5, w * 0.5), w * rr, None, line, int(w * t))
    if twin:
        swallow(d, w * 0.278, w * 0.509, w * 0.194, c, 1, 0.05)
        swallow(d, w * 0.722, w * 0.509, w * 0.194, c, -1, 0.05)
        disk(d, (w * 0.50, w * 0.485), w * 0.056, line)
    else:
        swallow(d, w * 0.5, w * 0.51, w * 0.398, c)
    return im


def eye(d, x, y, w, c, bg):
    a = np.linspace(-1, 1, 66)
    curve = np.maximum(1.0 - a * a, 0) * w * 0.279
    upper = np.stack([x + a * w * 0.5, y - curve], axis=1)
    lower = np.stack([x + a * w * 0.5, y + curve], axis=1)
    line = max(1, int(w * 0.033))
    for path in [upper, lower]:
        d.line([tuple(p) for p in path], fill=c, width=line, joint="curve")
    disk(d, (x, y), w * 0.176, c)
    disk(d, (x, y), w * 0.108, bg)
    disk(d, (x + w * 0.052, y - 0.056 * w), w * 0.051, c)


def bolt(s, p, r=0.003, metal="nickel", R=RX(pi / 2), k=14):
    with s.group(xform=T(p) @ R):
        s.cyl((0, 0, 0), r, 0.62 * r, metal, 0.13 * r, k=k)
        s.box((0, 0, 0.31 * r), (r * 1.52, 0.29 * r, 0.048 * r), "black", R=RZ(p[0] * 71 + p[2] * 47))


def sign(
    s, key, im, back="ffffff", radiance=0, metal=0.13, wear=0, kind=0, rough=0.39, opacity=1, spec=0.68
):
    s.tex(key, roughened(im, wear) if wear else im)
    s.coat(
        key,
        back,
        glow=radiance,
        metal=metal,
        rough=rough,
        tex=key,
        age=wear * 0.61,
        size=0.45,
        kind=kind,
        opacity=opacity,
        spec=spec,
    )
    return key


def nameplate(s, key, p, w, h, ink="black", bezel="iron", R=I, b=0.002, level=0, rivets=True):
    with s.group(xform=T(p) @ R):
        s.box((0, 0, 0), (w + 2 * b, 0.0036, h + 2 * b), bezel, min(0.00128, b * 0.49))
        s.box((0, -0.00155, 0), (w + b, 0.0024, h + b), ink, min(0.00083, b * 0.43))
        s.panel((0, -0.00284, 0), (w, h), key)
        if rivets:
            d = min(0.0026, h * 0.061)
            for j in (-1, 1):
                for k in (-1, 1):
                    bolt(s, (j * (w / 2 - d * 1.46), -0.003, k * (h / 2 - d * 1.47)), d)


def caution(w, h, text="小心夹手", sub="WATCH YOUR HANDS", tone="#ea982f"):
    im = Image.new("RGB", (w, h), tone)
    d = ImageDraw.Draw(im)
    d.rectangle((0.013 * w, 0.04 * h, 0.987 * w, 0.96 * h), outline="#1d1c21", width=int(min(w, h) * 0.035))
    c = "#1c1b1f"
    polygon(d, [(w * 0.072, h * 0.80), (w * 0.16, h * 0.17), (w * 0.248, h * 0.80)], c)
    fit(d, (w * 0.13, 0.36 * h, 0.06 * w, 0.38 * h), "!", "press", tone)
    fit(d, (w * 0.26, h * 0.11, w * 0.68, h * 0.47), text, "han", c)
    fit(d, (w * 0.26, h * 0.61, w * 0.68, h * 0.23), sub, "press", c, space=2)
    return im


def serial(w, h, num, letter="L"):
    im = Image.new("RGB", (w, h), "#181c20")
    d = ImageDraw.Draw(im)
    c = "#f9e8cb"
    d.rectangle((6, 6, w - 7, h - 7), outline=c, width=3)
    fit(d, (12, 0.11 * h, w * 0.39, h * 0.26), "双燕球社", "cell", c)
    fit(d, (8, 0.41 * h, w * 0.387, h * 0.13), "TWIN SWALLOW", "light", c, space=2)
    fit(d, (0.47 * w, 0.12 * h, w * 0.48, h * 0.4), letter + " " + num, "num", c)
    fit(d, (12, h * 0.78, w - 25, h * 0.12), "RS-" + num + " / 南港电机厂  叁 型  /  100 HZ", "thin", c)
    d.line(((11, h * 0.58), (w - 10, h * 0.58)), fill=c, width=2)
    g = np.random.default_rng(844)
    x = w * 0.054
    while x < w * 0.946:
        d.rectangle((x, h * 0.64, x + g.uniform(1, 6), h * 0.75), c)
        x += g.uniform(4, 11)
    return im


def fan(d, x, y, r, col):
    a = np.linspace(0, pi, 200)
    for j in (0.95, 0.86, 0.71, 0.47):
        d.line(
            list(zip(x + r * j * np.cos(a), y - r * j * np.sin(a))), fill=col, width=max(1, int(0.017 * r))
        )
    for t in np.linspace(0, pi, 24):
        d.line((x, y, x + r * 0.88 * cos(t), y - r * 0.88 * sin(t)), fill=col, width=max(1, int(0.015 * r)))


def deck():
    w, h = 1920, 940
    im = Image.new("RGB", (w, h), "#1b3437")
    d = ImageDraw.Draw(im)
    c = "#ba9261"
    k = "#878673"
    n = "#542c2e"
    # Backplate print is intentionally faded. It is never a clearance guide.
    for a in range(3):
        r = 31 + 9 * a
        d.rounded_rectangle((r, r, w - r, h - r), 88, outline=(k, c, n)[a], width=(5, 2, 4)[a])
    for i in range(2):
        x = w * (0.296 if i == 0 else 0.704)
        y = h * 0.586
        for radius, col, b in ((207, k, 3), (181, c, 4), (137, k, 2), (43, k, 3)):
            disk(d, (x, y), radius, None, col, b)
        for j in range(28):
            a = tau * (j / 28)
            d.line(
                (x + 168 * cos(a), y + 168 * sin(a), x + 202 * cos(a), y + 202 * sin(a)),
                fill=k,
                width=(9 if j % 7 == 0 else 2),
            )
        swallow(d, x, y, 116, c, flip=1 - i * 2)
    for k0 in range(7):
        for side in (-1, 1):
            x = w * 0.5 + side * (125 + 13 * k0)
            a = [
                (x, 46),
                (x, 159 + k0 * 13),
                (x + 130 * side, 325 + k0 * 12),
                (x + 130 * side, 728 + k0 * 12),
                (x + 198 * side, 844 + k0 * 7),
            ]
            d.line(a, fill=(k, c)[k0 == 0], width=(3 if k0 else 7))
    fan(d, w * 0.5, h * 0.783, 141, c)
    fit(d, (w * 0.444, h * 0.30, w * 0.112, h * 0.121), "双燕", "brush", "#c08045")
    fit(d, (w * 0.455, h * 0.43, w * 0.09, h * 0.038), "TWIN SWALLOW", "press", k)
    for side in (-1, 1):
        x = w * 0.5 + side * w * 0.387
        d.rounded_rectangle((x - 86, 180, x + 86, 745), radius=60, outline=k, width=4)
        for i, ch in enumerate("八方来客" if side < 0 else "尽兴而归"):
            fit(d, (x - 56, 219 + 123 * i, 112, 100), ch, "brush", "#b78b5e")
        for q in range(6):
            disk(d, (x - 26 + q * 10, 198), 3, c)
    return roughened(im, 0.74, seed=15)


@lru_cache(1)
def celluloid():
    """A faint two-swallow maker's mark. The game uses a spinless ball."""
    shape = (2048, 1024)
    im = Image.new("RGB", shape, "#fffdfa")
    d = ImageDraw.Draw(im)
    for j in (0, 1):
        x, y = 1698 - 1024 * j, 513
        for side in (-1, 1):
            swallow(d, x + side * 46, y, 38, "#a58974", -side, 0.04)
        disk(d, (x, y - 4), 8, "#97775f")
        d.arc((x - 92, y - 91, x + 92, y + 91), 205, 335, fill="#d7baa1", width=2)
        d.arc((x - 92, y - 91, x + 92, y + 91), 25, 155, fill="#d7baa1", width=2)
    # A subtle great circle: the two halves of a mould.
    a = np.arange(2048) * (2 * pi / 2048.0)
    u = 512 + np.arctan(0.571 * np.sin(a - 1.385)) * 1024 / pi
    for x in range(2048):
        y = round(u[x])
        d.line((x, y - 2, x, y + 1), fill="#ebddd3")
        d.point((x, y + 2), fill="#fffef4")
    g = np.random.default_rng(4728)
    a = np.asarray(im).astype("f")
    pores = g.normal(-0.006, 0.047, size=a.shape[:2]).astype("f")
    for _ in range(3400):
        i, j = g.integers(0, shape[0] - 17), g.integers(0, shape[1] - 17)
        cv2.line(pores, (i, j), (i + g.integers(2, 17), j + g.integers(-11, 13)), g.uniform(-0.17, 0.04), 1)
    a *= 1.0 + pores[:, :, None]
    return np.clip(a, 0, 255).astype("B")


@lru_cache(2)
def bat_stamp(j):
    """Screen-printed varnish and scratched arc on the playing surface."""
    w = 1024
    c = w // 2
    im = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gold = "#f5d790"
    ink = "#dddaca"
    offset = 7 if j == 0 else 173
    for a, b in ((0, 111), (122, 184), (191, 344)):
        d.arc((100, 100, w - 100, w - 100), a + offset, b + offset, fill=ink, width=8)
    for n in range(48):
        a = (n + 0.5) * tau / 48
        width = 34 if n % 6 == 0 else 13 if n % 2 == 0 else 7
        d.line([(c + cos(a) * r, c + sin(a) * r) for r in (398, 398 - width)], fill=gold, width=5)
    for n in (0, 180):
        d.arc((318, 318, 706, 706), n + 212, n + 335, fill=gold, width=7)
    swallow(d, c, c, 99, ink, 1 - 2 * j, 0.213)
    g = np.random.default_rng(709 + j)
    rub = 1.1 + 0.61 * cv2.resize(g.standard_normal((54, 54)), (w, w), interpolation=cv2.INTER_CUBIC)
    rub *= g.uniform(0.11, 0.86, (w, w))
    for _ in range(2085):
        x, y = g.integers(40, w - 40, 2)
        cv2.line(rub, (x, y), (x + g.integers(-21, 33), y + g.integers(-11, 24)), g.uniform(0, 0.16), 1)
    a = np.array(im)
    a[:, :, 3] = np.clip(a[:, :, 3] * rub * 0.922, 0, 255).astype("B")
    return a
