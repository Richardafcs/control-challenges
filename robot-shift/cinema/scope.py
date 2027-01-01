"""View from the back of the cabinet's iris. Purely a point of view in the film."""

from math import asin, tau, pi, sin, cos
import numpy as np
from .studio import v, I, T, RX, RY, RZ, lens, point, faces
from .enamel import sign, fit, disk, bolt, eye
from .iris import FRONT, BLADES, PIVOT, CLEAR, OUTLINE, leaf_blank
from .edit import edge
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline

MOUNT = FRONT @ T(0, 0, 0.022) @ RY(pi)


def backing():
    w = 2048
    x = w // 2
    im = Image.new("RGB", (w, w), "#201c1b")
    d = ImageDraw.Draw(im)
    gold = "#bd8c54"
    ivory = "#eed79a"
    for r, t, ink in (
        (954, 8, gold),
        (804, 6, gold),
        (776, 2, ivory),
        (593, 7, ivory),
        (562, 3, ivory),
        (526, 4, gold),
    ):
        disk(d, (x, x), r, None, ink, t)
    for side in [-1, 1]:
        for j in range(90):
            ang = j * pi / 90.0
            h = 10 + (j % 5 == 0) * 15
            axis = v(side * cos(ang), side * sin(ang))
            d.line([tuple(x + scale * axis) for scale in (570, 570 + h)], fill=gold, width=3)
        for j in range(12):
            a = -0.178 + j * 0.148
            mx = x + side * 638 * cos(a)
            my = x - 638 * sin(a)
            if j > 4:
                disk(d, (mx, my), 7, gold if j % 3 else ivory)
                continue
            fit(d, (mx - 23, my - 36, 46, 72), str(j + 1), "num", ivory)
        for j in (-1, 1):
            y = x + 438 * j
            d.line([(x + side * 764, y), (x + side * 829, y)], fill=ivory, width=8)
        cx = x + side * 647
        cy = x + 249
        eye(d, cx, cy - 5, 102, ivory, "#241919")
        fit(
            d,
            (cx - 64 - side * 31, cy + 38, 128, 47),
            "余 光" if side < 0 else " SEC ",
            "ming" if side < 0 else "mono",
            ivory,
        )
    return im


def edge_inlay(s):
    # Viewed from behind, it is the *trailing* edge of each leaf that
    # crosses in front of its neighbour. The foil follows the folded tip.
    lines = np.roll(OUTLINE, -1, axis=0) - OUTLINE
    normals = lines[:, ::-1] * np.array([-1.0, 1.0]) / np.linalg.norm(lines, axis=1, keepdims=True)
    tips = normals + np.roll(normals, 1, axis=0)
    tips /= np.sum(tips * normals, axis=1, keepdims=True)
    for gap, width, paint in (
        (0.000156, 0.000254, "inlay"),
        (0.00058, 0.00022, "moss"),
        (0.00087, 0.000083, "reflector"),
    ):
        edge0 = OUTLINE + tips * gap
        edge1 = OUTLINE + tips * (gap + width)
        for j in range(2, len(OUTLINE)):
            i = (j + 1) % len(OUTLINE)
            coords = np.array([edge0[j], edge0[i], edge1[i], edge1[j]])
            s.raw(np.c_[coords, np.full(4, -0.000449)], [(0, 2, 1), (0, 3, 2)], v(0, 0, -1), paint)


def build(s):
    sign(s, "reverseface", backing(), radiance=(0.043, 0.026, 0.011), metal=0.65, rough=0.32, wear=0.55)
    s.coat("rearshutter", "22313c", rough=0.432, metal=0.58, age=0.72, size=0.044, bump=0.26)
    s.coat("film", "1e2b37", rough=0.335, metal=0.73, age=0.65, size=0.117)
    s.coat("mark", "d8b874", glow=(0.004, 0.003, 0.001), metal=0.687, rough=0.285, age=0.12, size=0.07)
    s.coat("inlay", "c89e69", glow=(0.001, 0.0007, 0.0002), metal=0.70, rough=0.337, age=0.55, size=0.038)
    s.coat("moss", "1a2f2f", rough=0.417, metal=0.68, age=0.8, size=0.13)
    s.coat("reflector", "1f282b", rough=0.22, metal=0.85, age=0.29, size=0.09)
    s.coat("barrel", "b6d5e1", (0.044, 0.387, 0.383), rough=0.25, metal=0.64)
    for j in range(12):
        s.coat("spark" + str(j), "4f2b27", glow=(2.9, 1.26, 0.174), rough=0.261, metal=0.29, age=0.26)
    with s.group("reverse", mask=1):
        s.spin(
            (0, 0, 0),
            [(0.391, 0.002), (0.0374, 0.002), (0.0374, -0.002), (0.064, -0.009), (0.39, -0.009)],
            "film",
            k=240,
            cap=False,
        )
        s.ring((0, 0, 0.002), 0.0379, 0.00026, "barrel", k=220)
        s.ring((0, 0, 0.00197), 0.039, 0.000172, "chrome", k=224)
        s.ring((0, 0, 0.00251), 0.03972, 0.00037, "film", k=224)
        s.ring((0, 0, 0.00315), 0.0415, 0.00061, "copper", k=232)
        s.ring((0, 0, 0.00381), 0.0433, 0.00041, "mark", k=228)
        s.ring((0, 0, 0.00435), 0.058, 0.00054, "film", k=240)
        s.ring((0, 0, 0.00449), 0.059, 0.00026, "copper", k=240)
        ang = np.linspace(0, tau, 241)
        xy = np.c_[np.cos(ang), np.sin(ang)]
        p = np.c_[np.vstack((0.0418 * xy, 0.0765 * xy)), np.full(482, 0.0036)]
        s.raw(p, faces(2, 241), v(0, 0, 1), "reverseface", 0.5 + p[:, :2] / 0.153 * v(1.0, -1.0))
        for j in range(144):
            a = tau * j / 144
            s.box(
                (0.074 * cos(a), 0.074 * sin(a), 0.00347),
                (0.0034, 0.0013, 0.004),
                "nickel" if j % 6 == 0 else "film",
                0.00016,
                R=RZ(a),
                k=1,
            )
        s.ring((0, 0, 0.005), 0.0759, 0.00051, "brass", k=240)
        for i in (-1, 1):
            for j in range(12):
                theta = -0.178 + j * 0.148
                a = theta if i == 1 else pi - theta
                r = 0.0536
                s.box((r * cos(a), r * sin(a), 0.00393), (0.0059, 0.00747, 0.00077), "film", 0.00028, RZ(a))
                for b in range(4):
                    t = a + (b - 1.5) * 0.02978
                    s.box(
                        (r * cos(t), r * sin(t), 0.00436),
                        (0.00478, 0.00126, 0.00122),
                        "spark" + str(j),
                        0.000206,
                        RZ(t),
                    )
                if j % 3 == 1:
                    t = a - 0.035
                    bolt(s, (0.063 * cos(t), 0.063 * sin(t), 0.00372), 0.00171, "iron", I)
            for j in range(6):
                t = j * 0.0442 - 0.151
                s.box(
                    (0.064 * cos(t) * i, 0.064 * sin(t), 0.00392),
                    (0.0069, 0.0015, 0.00091),
                    "film",
                    0.00015,
                    RZ(t * i),
                )
            s.box((0.08 * i, 0, 0.00255), (0.005, 0.121, 0.003), "film", 0.00025)
        s.light(
            "cobalt",
            (-0.027, 0.018, 0.040),
            "589abc",
            0.000248,
            (-0.029, -0.057, 0.045),
            r=0.019,
            reach=0.164,
            shadow=0.45,
        )
        s.light(
            "saffron",
            (0.056, -0.029, 0.042),
            "ffa546",
            0.000679,
            (0.063, 0.029, 0.043),
            r=0.018,
            reach=0.166,
            shadow=0.541,
        )
        s.light(
            "canyon",
            (0.007, -0.057, 0.026),
            "ff5317",
            0.00021,
            (-0.037, -0.056, 0.028),
            r=0.003,
            reach=0.085,
            shadow=0.54,
        )
    for i in range(BLADES):
        # The far side of the same thirteen overlapping blades.
        with s.group(f"leaf{i}", xform=RX(-0.057), mask=1):
            leaf_blank(s, "rearshutter")
            edge_inlay(s)
            s.box((-0.024, 0.00024, -0.000438), (0.0518, 0.00034, 0.000039), "film", 0.000013)
            s.box((-0.024, 0.00043, -0.000438), (0.0518, 0.00010, 0.000039), "mark", 0.000014)
            s.box((-0.024, 0.00118, -0.000433), (0.0518, 0.00016, 0.000047), "reflector", 0.000014)
            for m in (0, 1, 2):
                s.box((-0.019, 0.00343 + 0.0006 * m, -0.000433), (0.028, 0.00013, 0.000032), "moss")
            s.cyl((0, 0.0018, 0), 0.0015, 0.0018, "steel", 0.0003, k=22)


def blades(s, f0, f1, mounted=True):
    def leaf(theta, f):
        k = 1.0 - edge(f, 0.11, 10.7)
        a = asin((CLEAR * k - 0.00156 * (1.0 - k)) / PIVOT)
        return FRONT @ RZ(theta) @ T(PIVOT, 0, 0.02177) @ RZ(-a)

    for j in range(BLADES):
        theta = tau * j / BLADES + 0.39
        if not mounted:
            s.place(f"leaf{j}", T(0, 0, -3))
        else:
            s.place(f"leaf{j}", leaf(theta, f0), leaf(theta, f1))


def iris_cue(s, f, remain):
    s.place("reverse", MOUNT if f >= 110 else T(0, 0, -8))
    if f >= 144:
        for n in ["cobalt", "saffron", "canyon"]:
            light = s.lamps[s.practicals[n]]
            light[:3] = point(MOUNT, light[:3])
            light[3:6] = point(MOUNT, light[3:6])
            light[6:9] *= 0.73 * (0.16 + 0.84 * edge(remain, 0.0, 2.66))
    else:
        for n in ["cobalt", "saffron", "canyon"]:
            s.power(n, 0)
    for j in range(12):
        s.lit("spark" + str(j), 0.862 * edge(remain, j, 0.126) + 0.006)


# Pull back through the shutter during the last exchange
rig = np.array(
    [
        [0, 559, -1052, 149, 6, -114, 274, 33, 5.9],
        [27, 314, -820, 234, 3, -111, 280, 24, 5.5],
        [58, -212, -715, 279, -6, -111, 277, 19.2, 5.7],
        [80, -386, -665, 308, -3, -107, 272, 20.4, 6.7],
        [104, -255, -608, 382, 1, -104, 269, 17.7, 8.1],
        [118, -104, -568, 456, 0, -103, 277, 15.8, 12.6],
        [133, -7, -612, 541, 0, -103, 287, 15.9, 19.0],
        [145, 0, -657, 567.62, 0, -105, 294, 17.4, 26.0],
        [157, 0, -688, 582.37, 0, -107, 302, 18.6, 39.0],
        [171, 0, -705.25, 590.57, 0, -109, 304, 19.3, 65.0],
        [190, 0, -712.5, 594.0, 0, -110, 306, 19.45, 72.0],
        [217, 0, -718.5, 596.84, 0, -110, 307, 19.77, 72.0],
        [245, 0, -722.4, 598.75, 0, -110, 308, 19.9, 68.0],
    ]
)
lift = CubicSpline(rig[:, 0], rig[:, 1:], axis=0, bc_type="natural")


def reverse(f):
    p = lift(min(f, 245.0))
    if f > 126:
        p[0] *= 1.0 - edge(f, 126, 18)
    if f > 245.0:
        # As the blades eclipse the last light we travel one last centimetre.
        p[:3] += v(0, -9.03, 4.296) * edge(f, 244.0, 22.0)
        stop = 130.0 - 100.0 * edge(f, 245.0, 14.0)
        focus = 0.764 - 0.677 * edge(f, 245.0, 10.0)
    else:
        stop = p[7] + edge(f, 130, 47) * 64.0
        focus = None
    return lens(0.001 * p[:3], 0.001 * p[3:6], p[6], stop, focus=focus)
