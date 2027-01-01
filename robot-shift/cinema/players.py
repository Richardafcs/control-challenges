"""The two performers. All 21 body transforms come from the 500 Hz tracks."""

import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from .studio import WORK, T, RX, RY, RZ, pi, tau, sin, cos, rgb


class Track:
    def __init__(self, name):
        self.name = name
        self.record = json.loads((WORK / f"{name}.json").read_text())
        self.events = self.record["events"]
        self.end = self.record["score"]["seconds"]
        self.dt = 0.002
        self.src = np.load(WORK / f"{name}.npz")
        self.pose = self.src["poses"]
        self.gate = self.src["gates"]
        self.bodies = self.record["bodies"]
        self.hits = [(e["time"], e["side"]) for e in self.events if e["kind"] == "hit"]
        self.gusts = [(e["time"], e["dv"]) for e in self.events if e["kind"] == "wind"]
        self.rgb = None

    def read(self, t):
        # Only for an on-set display of actual delayed controller inputs.
        if self.rgb is None:
            self.rgb = self.src["eyes"]
        return self.rgb[np.clip(int(t * 100 + 1e-7), 0, len(self.rgb) - 1)]

    def at(self, t):
        k = np.clip(t, 0, self.end) / self.dt
        a = min(len(self.pose) - 2, int(k))
        f = k - a
        p, q = self.pose[a], self.pose[a + 1]
        h = (1 - f) * p + f * q
        sign = np.sum(p[:, 3:] * q[:, 3:], axis=1) < 0
        h[sign, 3:] -= 2 * f * q[sign, 3:]
        m = np.broadcast_to(np.eye(4), (len(h), 4, 4)).copy()
        m[:, :3, :3] = Rotation.from_quat(h[:, [4, 5, 6, 3]]).as_matrix()
        m[:, :3, 3] = h[:, :3]
        gate = (1 - f) * self.gate[a] + f * self.gate[a + 1]
        return m, gate

    def ball(self, t):
        return self.at(t)[0][-1, :3, 3]

    def place(self, s, t0, t1=None, ball=True):
        m, g = self.at(t0)
        n, h = (m, g) if t1 is None or t0 == t1 else self.at(t1)
        for j, key in enumerate(self.bodies[1:], 1):
            s.place(key, m[j], n[j])
        s.place("carriage", T(0, 0, g[1]), T(0, 0, h[1]))
        s.place("gate", T(0, *g), T(0, *h))
        if not ball:
            s.place("ball", T(0, 0, -12))

    def light(self, s, t, brightness=1):
        for j, key in enumerate("LR"):
            hot = max([0] + [np.exp(-(t - t0) * 17.0) for t0, side in self.hits if j == side and t0 <= t])
            s.lit(key + "pilot", 0.7 * brightness + hot * 0.81)
            s.lit(key + "rim", 0.5 * brightness + hot * 0.94)


def palette(s):
    s.coat("iron", "2c343e", rough=0.39, metal=0.68, age=0.69, bump=0.12)
    s.coat("case", "233038", rough=0.28, metal=0.38, age=1, size=0.32, kind=3)
    s.coat("wire", "1d1b20", rough=0.43, metal=0.13, age=0.5)
    s.coat("boot", "151a21", rough=0.53, metal=0.1, age=0.96, size=0.08)
    s.coat("alum", "9eaaa8", rough=0.29, metal=0.79, age=0.65, size=0.18)
    s.coat("chrome", "ced3d4", rough=0.145, metal=0.91, age=0.27, size=0.12)
    s.coat("copper", "c58048", rough=0.3, metal=0.74, age=0.82, size=0.14)
    s.coat("brass", "ecd58d", rough=0.23, metal=0.82, age=0.58, size=0.21)
    s.coat("nickel", "777972", rough=0.23, metal=0.78, age=0.82, size=0.16)
    s.coat("warning", "e38130", rough=0.38, metal=0.38, age=1, size=0.33, kind=3)
    s.coat("porcelain", "e7dcc4", rough=0.28, metal=0.26, age=0.68, size=0.27, kind=3)
    s.coat("leather", "331c1b", rough=0.54, metal=0.04, age=0.92, size=0.14)
    s.coat("red", "96332b", rough=0.43, metal=0.12, age=0.8, size=0.14, kind=3)
    s.coat("amber", "ff650b", (3.22, 0.46, 0.024), rough=0.21, age=0.21, size=0.14)
    s.coat("fuse", "c3eddd", (2.8, 3.2, 2.4), rough=0.23, metal=0.23)
    s.coat("black", "080d12", rough=0.42, age=0.48)
    s.coat("rim", "646052", rough=0.22, metal=0.9, age=0.53)
    from .enamel import celluloid

    s.tex("imprint", celluloid())
    s.coat(
        "ball",
        "ff721d",
        (1.72, 0.278, 0.019),
        rough=0.427,
        metal=0.012,
        age=0.64,
        size=0.04,
        bump=0.21,
        spec=0.82,
        kind=8,
        tex="imprint",
    )
    s.coat("enamel", "6a7b78", rough=0.32, metal=0.6, age=0.85, size=0.18, kind=3)
    s.coat("gatebody", "295751", rough=0.31, metal=0.62, age=0.6, kind=3)
    s.coat("gatetube", "cdffe5", (0.34, 4.14, 2.36), rough=0.25, age=0.15)
    s.coat("gateflank", "fec180", (2.87, 0.81, 0.12), rough=0.31)
    for key, shell, coat, wash in [
        ("L", "b2d1c4", "1c838c", "45ecfa"),
        ("R", "db502c", "9c2c25", "ff5d2b"),
    ]:
        s.coat(key + "paint", shell, rough=0.31, metal=0.31, age=0.78, size=0.21, bump=0.19, kind=3)
        s.coat(key + "arm", shell, rough=0.32, metal=0.25, age=0.7, size=0.23, bump=0.16, kind=3)
        s.coat(key + "rubber", coat, rough=0.57, metal=0.06, age=0.88, size=0.087, bump=0.21)
        s.coat(key + "rim", wash, rgb(wash) * 5, rough=0.3)
        s.coat(key + "pilot", wash, rgb(wash) * 6.0, rough=0.21)
        s.coat(key + "stripe", coat, rough=0.33, metal=0.43, age=0.83, size=0.16, kind=3)


def head(s, key):
    # small fictional indicator lamps and mouldings on the wrist casing
    flip = 1 if key == "L" else -1
    with s.group(key + "link6"):
        s.box((0, 0, 0.126), (0.017, 0.0056, 0.038), "nickel", 0.001)
        s.box((0, flip * 0.005, 0.141), (0.023, 0.023, 0.012), "iron", 0.002)
        s.box((0, flip * 0.005, 0.144), (0.02, 0.024, 0.002), key + "pilot", 0.00062)
        s.box((0, flip * 0.078, 0.145), (0.0128, 0.126, 0.0124), "chrome", 0.00175)
        for side in [-1, 1]:
            s.box((side * 0.0064, flip * 0.078, 0.145), (0.0009, 0.103, 0.0038), key + "rim", 0.00027)
        s.cyl((0, flip * 0.15, 0.135), 0.006, 0.019, "chrome", 0.0007)
        s.cyl((0, flip * 0.15, 0.144), 0.008, 0.006, "iron", 0.001)
        s.box((0, flip * 0.09, 0.148), (0.0124, 0.065, 0.0065), key + "stripe", 0.0016)
        s.box((0, flip * 0.09, 0.152), (0.006, 0.032, 0.002), key + "pilot", 0.00043)
        for j in range(3):
            s.cyl((0, flip * (0.019 + 0.005 * j), 0.1515), 0.0013, 0.0009, "iron", 0.00018, k=8)
    with s.group(key + "face"):
        # exactly 104 mm in diameter, with the contact plane at local +.004
        s.cyl((0, 0, 0), 0.052, 0.008, key + "rubber", 0.00042, k=96)
        s.cyl((0, 0, -0.00047), 0.05205, 0.0036, "alum", 0.00032, k=96)
        s.cyl((0, 0, 0.0001), 0.05209, 0.0017, key + "rim", 0.00026, k=96)
        s.ring((0, 0, 0.00382), 0.0487, 0.00048, "porcelain", k=108)
        s.ring((0, 0, 0.00391), 0.0468, 0.00019, "porcelain", k=108, j=5)
        s.cyl((0, 0, -0.006), 0.014, 0.008, "iron", 0.001)
        s.ring((0, 0, -0.007), 0.0139, 0.00067, "brass")
        s.ring((0, 0, -0.0038), 0.042, 0.001, "wire")
        for i in range(6):
            a = i * pi / 3
            s.box(
                (0.028 * cos(a), 0.028 * sin(a), -0.0047), (0.028, 0.003, 0.00155), "nickel", 0.0005, RZ(a)
            )
        s.ball((0, 0, -0.009), 0.0084, "chrome", 24)
        s.ring((0, 0, 0.00389), 0.012, 0.00024, "alum", k=64)
        for j in range(3):
            s.box((-0.0018 + j * 0.0018, 0, 0.00396), (0.00093, 0.007 - 0.0017 * j, 0.00010), "porcelain")
    with s.group(key + "base_link"):
        for rr, h, z, mat in (
            (0.061, 0.048, -0.038, "iron"),
            (0.065, 0.011, -0.056, "boot"),
            (0.063, 0.006, -0.014, key + "stripe"),
            (0.057, 0.004, -0.009, key + "pilot"),
            (0.059, 0.008, -0.004, "alum"),
        ):
            s.cyl((0, 0, z), rr, h, mat, 0.0008, k=64)
        for i in range(12):
            a = i * tau / 12
            s.cyl((0.052 * cos(a), 0.052 * sin(a), 0.0001), 0.0032, 0.0032, "nickel", 0.0004, k=6)


def window(s):
    with s.group("gate"):
        a, b = 0.057, 0.061
        for sign in (-1, 1):
            s.box((0, sign * (a + 0.004), 0), (0.008, 0.008, 2 * b + 0.016), "gatebody", 0.00083)
            s.box((0, 0, sign * (b + 0.004)), (0.008, 2 * a, 0.008), "gatebody", 0.00065)
            s.box((0, sign * (a + 0.00065), 0), (0.0073, 0.00131, 2 * b), "gatetube", 0.00032)
            s.box((0, 0, sign * (b + 0.00065)), (0.0073, 2 * a, 0.00131), "gatetube", 0.00032)
            for u in (-1, 1):
                s.box((u * 0.00387, sign * (a + 0.0017), 0), (0.00028, 0.0033, 2 * b + 0.003), "gatetube")
                s.box((u * 0.00387, 0, sign * (b + 0.0017)), (0.00028, 2 * a, 0.0033), "gatetube")
                s.box((u * 0.00398, sign * (a + 0.0061), 0), (0.00021, 0.00052, 2 * b - 0.01), "brass")
                s.box((0, sign * (a + 0.0046), u * (b + 0.0046)), (0.009, 0.009, 0.009), "chrome", 0.001)
                for d in (-1, 1):
                    s.cyl(
                        (d * 0.0046, sign * (a + 0.0046), u * (b + 0.0046)),
                        0.0021,
                        0.00056,
                        "iron",
                        0.00021,
                        RY(pi / 2),
                        k=8,
                    )
        s.box((0, -a - 0.00796, 0), (0.0029, 0.00016, 0.12), "gatetube")
        for i in (-1, 1):
            s.rod((0, a + 0.0065, 0.011 * i), (0, 0.161, 0.011 * i), 0.0031, "chrome")
        s.box((0, a + 0.012, 0), (0.014, 0.013, 0.04), "iron", 0.002)
        s.box((0, a + 0.012, 0), (0.015, 0.004, 0.032), "gateflank", 0.001)
    with s.group("carriage"):
        s.box((0, 0.069, 0), (0.037, 0.055, 0.044), "case", 0.004)
        s.box((0, 0.052, 0), (0.039, 0.009, 0.038), "alum", 0.002)
        s.box((0, 0.093, 0), (0.036, 0.016, 0.022), "warning", 0.0015)
        for j in (-1, 1):
            s.cyl((0, 0.034, j * 0.011), 0.0059, 0.024, "nickel", 0.00078, RX(pi / 2), k=20)
            s.cyl((0, 0.037, j * 0.011), 0.0061, 0.0012, "copper", 0.0003, RX(pi / 2), k=20)
    s.box((0, 0.092, 0.015), (0.078, 0.067, 0.03), "iron", 0.004)
    s.box((0, 0.098, 0.264), (0.027, 0.023, 0.51), "case", 0.0024)
    s.box((0, 0.082, 0.262), (0.007, 0.004, 0.505), "iron", 0.0006)
    for j in (-1, 1):
        s.rod((j * 0.011, 0.08, 0.027), (j * 0.011, 0.08, 0.527), 0.0033, "nickel")
    for i in range(28):
        s.box((-0.005, 0.084, 0.045 + 0.0167 * i), (0.0022 + (i % 5 == 0) * 0.005, 0.003, 0.00076), "alum")
    s.box((0, 0.088, 0.524), (0.04, 0.046, 0.017), "iron", 0.002)
    s.box((0, 0.067, 0.524), (0.024, 0.006, 0.003), "gatetube", 0.001)


def players(s):
    data = np.load(Path(__file__).with_name("piper.npz"))
    names = ["", "base_link", "link1", "link2", "link3", "link4", "link5", "link6", "link7", "link8"]
    for name in data.files:
        if not name.endswith(".v"):
            continue
        i, mesh, material, _ = name.split(".")
        i = int(i)
        verts = data[name]
        faces = data[name[:-1] + "f"]
        for key in "LR":
            mat = {
                "gray_mat": key + ("paint" if i > 4 else "arm"),
                "white_mat": "alum",
                "light_gray_mat": "alum",
                "light_medium_gray_mat": "nickel",
                "dark_gray_mat": "iron",
                "darker_gray_mat": "wire",
                "black_mat": "boot",
                "red_mat": key + "stripe",
                "light_blue": key + "rim",
            }[material]
            if i in (8, 9):
                mat = "iron"
            with s.group(key + names[i]):
                s.raw(verts[:, :3], faces, verts[:, 3:], mat)
    for key in "LR":
        head(s, key)
    window(s)
    with s.group("ball"):
        s.ball((0, 0, 0), 0.016, "ball", 256)
