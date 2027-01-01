"""Mechanical eyelid and the rented seconds dial. A prop in the story world.
The image on its monitor comes separately from the two orthographic cameras.
"""

from math import asin, pi, tau, cos, sin
import numpy as np
from PIL import Image, ImageDraw
from .enamel import sign, bolt, fit, disk
from .studio import v, Z, I, T, RX, RZ, aimed, normal

POST = v(0, -0.662, 0.57)
FRONT = aimed(POST, (0, 0.578, -0.275))
BLADES = 13
PIVOT = 0.049
CLEAR = 0.0373


def letterpress(im, txt, t, r, pt, space, ink, face="press", below=False):
    w = im.width
    for j, c in enumerate(txt):
        a = (j - (len(txt) - 1) * 0.5) * space + t
        patch = Image.new("RGBA", (pt * 2, pt * 2))
        d = ImageDraw.Draw(patch)
        fit(d, (pt * 0.5, pt * 0.5, pt, pt), c, face, ink)
        if below:
            a = pi - a
            rot = 180 - np.degrees(a)
        else:
            rot = -np.degrees(a)
        patch = patch.rotate(rot, resample=Image.Resampling.BICUBIC)
        im.paste(patch, (round(w / 2 + r * sin(a) - pt), round(w / 2 - r * cos(a) - pt)), patch)


def annulus():
    w = 1800
    x = w * 0.5
    im = Image.new("RGB", (w, w), "#172626")
    d = ImageDraw.Draw(im)
    c = "#dda35e"
    b = "#f5dda1"
    g = "#988055"
    for r, t, col in [(869, 10, c), (822, 5, g), (712, 4, g), (668, 7, c), (630, 2, g), (618, 13, b)]:
        disk(d, (x, x), r, None, col, t)
    for j in range(168):
        a = tau * j / 168
        r = 829
        h = 13 if j % 7 else 32
        d.line(
            (x + r * sin(a), x - r * cos(a), x + (r + h) * sin(a), x - (r + h) * cos(a)),
            fill=b if j % 7 else c,
            width=3 + (j % 7 == 0) * 2,
        )
    for j in range(48):
        a = tau * j / 48
        r = 651
        h = -8 if j % 4 else -19
        d.line(
            (x + r * sin(a), x - r * cos(a), x + (r + h) * sin(a), x - (r + h) * cos(a)), fill=g, width=4
        )
    letterpress(im, "南 港 光 学", 0, 765, 80, 0.104, b, "ming")
    letterpress(im, "TWIN • SWALLOW", 0, 764, 58, 0.078, b, "press", True)
    letterpress(im, "01", -pi / 2, 760, 54, 0.067, b, "mono")
    letterpress(im, "02", pi / 2, 760, 54, 0.067, b, "mono")
    for j in (-1, 1):
        for k in (-1, 1):
            a = j * pi / 4 if k == 1 else j * 3 * pi / 4
            disk(d, (x + 757 * sin(a), x - 757 * cos(a)), 13, b)
            for t in np.linspace(a - 0.36, a + 0.36, 13):
                if abs(t - a) > 0.09:
                    disk(d, (x + 757 * sin(t), x - 757 * cos(t)), 4, g)
    return im


def folio(s):
    sign(s, "ringprint", annulus(), radiance=(0.064, 0.044, 0.021), metal=0.54, rough=0.34, wear=0.45)
    s.coat(
        "lensblue",
        "a2bbce",
        glow=(0.003, 0.005, 0.008),
        rough=0.067,
        metal=0.39,
        age=0.07,
        size=0.173,
        bump=0.026,
        kind=10,
    )
    s.coat("lensback", "070811", rough=0.29, metal=0.46, age=0.081, reflect=0.1)
    s.coat("glassedge", "004752", rough=0.155, metal=0.71, age=0.116)
    s.coat("anodized", "13202b", rough=0.31, metal=0.79, age=0.611, size=0.134)
    s.coat("eyecasing", "1e353f", rough=0.33, metal=0.36, kind=3, age=0.97, size=0.29)
    s.coat("irisline", "7f8582", rough=0.25, metal=0.72, age=0.47, size=0.072)
    s.coat("blink", "3d6576", (0.07, 1.38, 0.98), rough=0.24, metal=0.55, spec=0.73, reflect=0.29)
    s.coat("indicator", "f16535", (4.0, 0.33, 0.09), rough=0.27, age=0.53)
    s.coat("diaphragm", "394753", rough=0.37, metal=0.66, age=0.68, size=0.109, bump=0.126)
    s.coat("engrave", "192631", rough=0.42, metal=0.59, age=0.46, size=0.091)
    for i in range(12):
        s.coat("digit" + str(i), "5b3734", (2.0, 0.59, 0.103), rough=0.28, age=0.49, size=0.065)
    # Hood, rear inspection panel, ridged heat sink, repair tape.
    with s.group(xform=FRONT):
        s.box((0, 0, -0.077), (0.413, 0.204, 0.09), "panel", 0.019)
        s.box((0, 0, -0.046), (0.394, 0.19, 0.059), "eyecasing", 0.012)
        s.box((0, 0, -0.022), (0.387, 0.175, 0.017), "steel", 0.006)
        s.box((0, 0, -0.019), (0.384, 0.17, 0.018), "eyecasing", 0.008)
        s.box((0, 0, -0.011), (0.232, 0.166, 0.016), "wire", 0.005)
        for side in (-1, 1):
            for sign0 in (-1, 1):
                a = v(side * 0.1, sign0 * 0.069, -0.004)
                s.box(a, (0.017, 0.014, 0.013), "case", 0.003)
                bolt(s, a + Z * 0.0073, 0.0033, "nickel", I, 22)
                bolt(s, (side * 0.18, sign0 * 0.071, -0.01), 0.0048, "steel", I, 26)
            for j in range(11):
                y = -0.055 + j * 0.011
                s.box((side * 0.15, y, -0.009), (0.053, 0.007, 0.006), "wire", 0.003)
                s.box(
                    (side * 0.15, y + 0.002, -0.006), (0.052, 0.0025, 0.005), "nickel", 0.00095, RX(-0.31)
                )
                if j % 2 == 0:
                    s.box((side * 0.138, y + 0.0009, -0.006), (0.004, 0.002, 0.00155), "indicator", 0.00047)
            for z in np.linspace(-0.108, -0.03, 7):
                s.box((side * 0.206, 0, z), (0.013, 0.151, 0.005), "steel", 0.001)
            s.box((side * 0.094, 0, 0.0008), (0.026, 0.091, 0.0096), "steel", 0.003)
            s.box((side * 0.094, 0, 0.0045), (0.022, 0.086, 0.006), "case", 0.002)
            for j in range(5):
                s.box((side * 0.094, 0.014 * j - 0.028, 0.0078), (0.013, 0.003, 0.002), "black", 0.00082)
            for j in range(2):
                s.box((side * 0.117, 0, -0.004), (0.004, 0.139, 0.008), "wire", 0.001)
            s.box((side * 0.116, 0, 0.0008), (0.001, 0.099, 0.002), "wheat", 0.00041)
            s.cyl((side * 0.094, 0.034, 0.0064), 0.0047, 0.004, "indicator", 0.0009)
        # Concentric protective rings, micro-etched graduations.
        s.cyl((0, 0, -0.0058), 0.082, 0.023, "anodized", 0.004, k=180)
        s.cyl((0, 0, 0.0055), 0.079, 0.01, "boot", 0.001, k=180)
        for j in range(144):
            t = tau * j / 144
            s.box(
                (0.078 * cos(t), 0.078 * sin(t), 0.005),
                (0.004, 0.00155, 0.009),
                "steel",
                0.00051,
                RZ(t),
                k=1,
            )
        s.ring((0, 0, 0.0093), 0.076, 0.0013, "brassrim", k=200)
        s.ring((0, 0, 0.0093), 0.0733, 0.0012, "iron", k=200)
        for j in range(12):
            a = pi / 2 - tau * j / 12
            for k in range(4):
                z = a + (1.5 - k) * 0.114
                p = v(0.0705 * cos(z), 0.0705 * sin(z), 0.01084)
                s.box(p, (0.00388, 0.0074, 0.00119), "digit" + str(j), 0.00042, RZ(z))
        s.ring((0, 0, 0.01081), 0.0681, 0.00085, "brassrim", k=188)
        s.cyl((0, 0, 0.0122), 0.0675, 0.0083, "anodized", 0.0008, k=196)
        for i in range(108):
            a = pi * i / 54
            s.box(
                (0.0674 * cos(a), 0.0674 * sin(a), 0.0143),
                (0.0012, 0.0023, 0.0059),
                "boot",
                0.0004,
                RZ(a),
                1,
            )
        # Raised metal lip with circular enamel printing around the clear opening.
        angle = np.linspace(0, tau, 221)
        xy = np.stack([np.cos(angle), np.sin(angle)], axis=1)
        from .studio import faces

        p = np.c_[np.vstack([xy * r for r in (0.043, 0.0651)]), np.full(442, 0.0232)]
        s.raw(p, faces(2, 221), Z, "ringprint", 0.5 + p[:, :2] / 0.1302 * v(1, -1))
        s.spin(
            (0, 0, 0.016),
            [(0.0656, 0), (0.0656, 0.0071), (0.043, 0.0071), (0.043, 0)],
            "iron",
            k=192,
            cap=False,
        )
        s.ring((0, 0, 0.0229), 0.0657, 0.0007, "anodized", k=200)
        s.ring((0, 0, 0.0234), 0.0644, 0.00107, "copper", k=200)
        s.ring((0, 0, 0.0236), 0.0449, 0.0016, "brassrim", k=202)
        for j in range(6):
            a = (j + 0.5) * tau / 6
            bolt(s, (0.0554 * cos(a), 0.0554 * sin(a), 0.02355), 0.0019, "nickel", I, 20)
        # Deeply baffled bore. Stops and blades sit *above* a dished front element.
        s.spin(
            (0, 0, 0.0218),
            [
                (0.0436, 0),
                (0.0428, 0.0017),
                (0.0423, 0.0037),
                (0.0414, 0.005),
                (0.0402, 0.0056),
                (0.0395, 0.0054),
                (0.0382, 0.0038),
                (0.0373, 0.0031),
                (0.0372, 0.002),
                (0.0372, 0.001),
            ],
            "anodized",
            k=220,
            cap=False,
        )
        s.ring((0, 0, 0.0274), 0.041, 0.00029, "nickel", k=196)
        s.ring((0, 0, 0.0267), 0.039, 0.00019, "chrome", k=196)
        s.cyl((0, 0, 0.01719), 0.042, 0.00045, "lensback", k=196)
        for r, mat in [
            (0.0356, "glassedge"),
            (0.032, "iron"),
            (0.029, "anodized"),
            (0.026, "glassedge"),
            (0.023, "anodized"),
            (0.0201, "glassedge"),
            (0.017, "anodized"),
            (0.0124, "blink"),
        ]:
            s.ring((0, 0, 0.01758), r, 0.00026, mat, k=152, j=6)
        with s.group("element", mask=1):
            prof = [
                (r, 0.01805 + 0.00152 * (1 - (r / 0.038) ** 2)) for r in np.linspace(0.00001, 0.038, 50)
            ]
            # The reflective coating has a steeper optical normal than the thin cover.
            from .studio import lathe

            p, n, f, uv = lathe(tuple(prof), 184, False)
            n = normal(
                np.c_[p[:, :2], np.sqrt(np.maximum(0.00001, 0.093**2 - (p[:, :2] ** 2).sum(axis=1)))]
            )
            s.raw(p, f, n, "lensblue", uv)
        s.ring((0, 0, 0.02391), 0.03712, 0.00042, "blink", k=208)
    readers(s)
    # The leading cut on each blade lies just forward of its neighbour.
    for j in range(BLADES):
        with s.group("blade" + str(j), xform=RX(-0.057)):
            leaf_blank(s, "diaphragm")
            s.box((-0.024, 0.00024, 0.000014), (0.0518, 0.00036, 0.000039), "irisline", 0.000013)
            s.box((-0.024, 0.00118, 0.000018), (0.0518, 0.00028, 0.000047), "engrave", 0.000014)
            for m in (0, 1, 2):
                s.box((-0.019, 0.00343 + 0.0006 * m, 0.000012), (0.028, 0.00013, 0.000032), "engrave")
            s.cyl((0, 0.0018, 0), 0.0015, 0.0018, "steel", 0.0003, k=22)


# Section in the hinge plane, in metres. The tail tapers at the
# pin so its entire sweep stays behind the 65 mm annular faceplate.
OUTLINE = (
    np.array(
        [[-50.0, 0.0], [2.0, 0.0], [2.0, 14.6], [-12.0, 21.4], [-32.0, 23.0], [-44.0, 22.8], [-50.0, 21.9]]
    )
    * 0.001
)


def leaf_blank(s, paint):
    n = len(OUTLINE)
    top = np.c_[OUTLINE, np.full(n, -0.00001)]
    base = top - 0.00042 * Z
    cap = [(0, i, i + 1) for i in range(1, n - 1)]
    s.raw(top, cap, Z, paint)
    s.raw(base, [f[::-1] for f in cap], -Z, paint)
    for j in range(n):
        a, b = top[j - 1], top[j]
        s.raw([a, base[j - 1], base[j], b], [(0, 1, 2), (2, 3, 0)], normal(np.cross(b - a, Z)), paint)


def opening(s, k=0.99, l=None, rent=None, on=True, company=False):
    if l is None:
        l = k

    # With a negative stop, the final blades overlap across the axis.
    def extend(t, f):
        a = asin((CLEAR * f - 0.00156 * (1.0 - f)) / PIVOT)
        return FRONT @ RZ(t) @ T(PIVOT, 0, 0.02177) @ RZ(-a)

    for i in range(BLADES):
        t = tau * i / BLADES + 0.39
        s.place("blade" + str(i), extend(t, k), extend(t, l))
    s.lit("indicator", 0.007 if on else 0.61)
    s.lit("blink", (0.55 if company else 0.35) * k)
    for j in range(12):
        if rent is None:
            s.lit("digit" + str(j), 0.004 if not company else 0.42, "75ebe8")
        else:
            s.lit("digit" + str(j), max(0.006, min(2, 2 * (rent - (11 - j)))))


def readers(s):
    # The cabinet is fictional. Its front and top video monitors show the two
    # actual 224 x 160 arrays, without drawing a reticle, prediction or new pixel.
    for i in (0, 1):
        key = "raster" + str(i)
        s.tex(key, np.zeros((160, 224, 3), "B"))
        s.coat(key, 0, glow=(2.24, 2.09, 1.73), rough=0.43, metal=0.05, tex=key, kind=1, spec=0)
        im = Image.new("RGB", (1016, 106), "#182325")
        d = ImageDraw.Draw(im)
        c = "#e1c88d"
        for j in range(7):
            x = 18 + j * 6
            d.rectangle((x, 19, x + 3, 87), "#e79963")
        fit(d, (77, 8, 187, 84), ["正视", "俯视"][i], "han", c)
        fit(d, (282, 20, 198, 60), ["FRONT", "TOP"][i], "press", c, align=0)
        fit(d, (493, 19, 499, 63), "224 × 160", "num", c, space=8)
        sign(s, "encoder" + str(i), im, radiance=(0.29, 0.21, 0.13), wear=0.447, rough=0.48, spec=0.42)
        im = Image.new("RGB", (924, 105), "#141c21")
        d = ImageDraw.Draw(im)
        fit(d, (22, 15, 797, 77), ["RGB    /    100  Hz", "延迟     20  ms"][i], "han", "#c6decf", space=7)
        disk(d, (862, 52), 25, "#df5c38", None)
        sign(s, "temporal" + str(i), im, radiance=(0.24, 0.29, 0.34), wear=0.599, spec=0.37)
        with s.group(xform=FRONT @ T((2 * i - 1) * 0.135, 0, 0)):
            s.box((0, 0, -0.001), (0.106, 0.126, 0.026), "anodized", 0.006)
            s.box((0, 0, 0.009), (0.103, 0.121, 0.014), "steel", 0.0036)
            s.box((0, 0, 0.016), (0.098, 0.116, 0.008), "eyecasing", 0.0028)
            s.box((0, 0, 0.021), (0.099, 0.076, 0.011), "iron", 0.003)
            s.box((0, 0, 0.026), (0.095, 0.071, 0.007), "wire", 0.0026)
            s.box((0, 0, 0.026), (0.096, 0.069, 0.009), "lensback", 0.003)
            s.panel((0, 0, 0.0307), (0.0903, 0.0645), key, I)
            for k in (-1, 1):
                s.box((0, 0.047 * k, 0.021), (0.084, 0.018, 0.006), "brassrim", 0.002)
                s.box((0, 0.047 * k, 0.024), (0.082, 0.016, 0.004), "wire", 0.001)
                s.panel(
                    (0, 0.047 * k, 0.02615),
                    (0.078, 0.009),
                    ("encoder" if k > 0 else "temporal") + str(i),
                    I,
                )
                for j in (-1, 1):
                    bolt(s, (j * 0.045, 0.047 * k, 0.021), 0.0022, "nickel", I, 15)


def feed(s, track, t, strength):
    if not strength > 0.0:
        pair = None
    else:
        pair = track.read(t)
    for i in (0, 1):
        key = "raster" + str(i)
        if pair is not None:
            s.tex(key, pair[i])
        s.lit(key, strength)
        s.lit("encoder" + str(i), 0.09 + 0.91 * strength)
        s.lit("temporal" + str(i), 0.09 + 0.91 * strength)
