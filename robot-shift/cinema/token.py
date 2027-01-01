"""An embossed brass token, a tape measure and a spring keeper.
Independent story-world property animation. SI units throughout.
"""

from math import cos, sin, tau, pi, sqrt, atan
import numpy as np
import cv2
from PIL import Image, ImageDraw
from .studio import v, normal, X, Y, Z, T, I, RX, RY, RZ, faces
from .enamel import fit, disk, swallow, eye, sign, bolt, roughened

# A solid disc starts from rest in a guide. On the straight run the no-slip
# constraint gives I=mr²/2 and 1.5 a = g sin(slope). At the end the speed
# exceeds the wrap-around threshold. Drop freely until the padded stop.
G = 9.81
R = 0.0175
H = 0.0034
SLOPE = atan(0.059 / 0.38)
AXIS = RY(SLOPE)
TANGENT = AXIS[:3, 0]
NORMAL = AXIS[:3, 2]
PATH = 0.38 / cos(SLOPE)
P0 = v(-0.203, -0.527, -0.253)
CRADLE = P0 + R * NORMAL
PIN = CRADLE + (0.0175 + 0.0035) * X
TAIL = P0 + PATH * TANGENT
A = 2.0 / 3.0 * G * sin(SLOPE)
DURATION = sqrt(2 * PATH / A)
V0 = A * DURATION
RELEASE = 0.063
HIT = sqrt(2 * RELEASE / G)
# Volumetric guide placed far enough beyond the lip for a full disc.
WALL = TAIL[0] + 0.062
FINISH = DURATION + (WALL - R - TAIL[0] - R * NORMAL[0]) / (V0 * cos(SLOPE))
EASE = 0.045


def soft(t):
    u = min(1, max(0, t))
    return u * u * (3 - 2 * u)


def fall(t):
    # A few short bounces inside the pay guide, with velocity restitution .31.
    if t <= 0:
        return RELEASE
    if t < HIT:
        return RELEASE - 0.5 * G * t * t
    t -= HIT
    speed = G * HIT * 0.31
    for j in range(5):
        tail = 2.0 * speed / G
        if t < tail:
            return t * speed - 0.5 * G * t * t
        t -= tail
        speed *= 0.31
    return 0.0


def centre(t, drop=None):
    """Prescribed slot and guide, analytic rollout, ballistic arc, damped catch."""
    if t < 0:
        return CRADLE + Z * (fall(drop) if drop is not None else 0.0), 0.0
    if t <= DURATION:
        x = 0.5 * t * t * A
        return CRADLE + x * TANGENT, x / R
    dt = min(t, FINISH) - DURATION
    p = TAIL + R * NORMAL + V0 * dt * TANGENT - 0.5 * G * dt * dt * Z
    turn = (PATH + dt * V0) / R
    if t > FINISH:
        k = t - FINISH
        p -= Z * (k * (V0 * sin(SLOPE) + G * dt) + 0.5 * G * k * k)
        # The felt lined guide arrests the horizontal velocity and spin.
        turn += (0.004 * V0 / R) * (1 - np.exp(-k / 0.004))
    return p, turn


def token_matrix(t, drop=None):
    if t > FINISH + 0.094 or (drop is not None and drop < -0.008):
        return T(0, 0, -10)
    p, r = centre(t, drop)
    return T(p) @ RY(r - 0.041) @ RX(pi / 2)


def keeper(t):
    return T(y=0.029 * soft((t + 0.028) / 0.044))


def animate(s, t0, t1=None, drop=None, drop1=None):
    if t1 is None:
        t1 = t0
    if drop1 is None:
        drop1 = drop
    a, b = token_matrix(t0, drop), token_matrix(t1, drop1)
    if abs(a[2, 3] - b[2, 3]) > 1.0:
        # The parked mesh is only a visibility sentinel. Never let the open
        # shutter interpolate across its trip to or from the offstage point.
        u = None if drop is None else (drop + drop1) * 0.5
        a = b = token_matrix((t0 + t1) * 0.5, u)
    s.place("token", a, b)
    s.place("keeper", keeper(t0), keeper(t1))


def relief(m, obv):
    # Relief in the brass, with a depression at the very centre like a pupil.
    im = Image.new("L", (m, m), 45)
    d = ImageDraw.Draw(im)
    h = m / 2
    for r, w in [(0.98, 0.032), (0.893, 0.014), (0.802, 0.007)]:
        disk(d, (h, h), r * h, None, 237, int(w * h))
    if obv:
        for q in range(44):
            a = tau * q / 44
            disk(d, (h + 0.849 * h * cos(a), h + 0.849 * h * sin(a)), 0.014 * h, 211)
        swallow(d, h - 0.392 * h, h, 0.334 * h, 231, 1, 0.17)
        swallow(d, h + 0.392 * h, h, 0.334 * h, 231, -1, 0.17)
        for k in (-1, 1):
            disk(d, (h + k * h * 0.24, h * 0.983), 0.018 * h, 52)
        disk(d, (h, h), 0.109 * h, 237)
        disk(d, (h, h), 0.063 * h, 114)
        fit(d, (0.589 * h, 0.289 * h, 0.822 * h, 0.26 * h), "双 燕", "ming", 238)
        fit(d, (0.568 * h, 1.46 * h, 0.864 * h, 0.224 * h), "壹 枚", "ming", 227)
    else:
        eye(d, h, h, 1.38 * h, 241, 51)
        fit(d, (0.558 * h, 1.446 * h, 0.884 * h, 0.176 * h), "NAN KONG", "press", 235)
        for j in range(60):
            a = tau * j / 60
            d.line(
                (
                    h + 0.82 * h * cos(a),
                    h + 0.82 * h * sin(a),
                    h + 0.875 * h * cos(a),
                    h + 0.875 * h * sin(a),
                ),
                fill=188,
                width=5 if j % 5 else 11,
            )
    a = cv2.GaussianBlur(np.asarray(im, dtype="f"), (0, 0), m * 0.004)
    return a / 255.0


def strike(s, res=256):
    s.fast_spins.add("token")
    s.coat("fluted", "dc9950", rough=0.264, metal=0.83, age=0.73, size=0.058, bump=0.113)
    s.coat("core", "8c542c", rough=0.28, metal=0.78, age=0.93, size=0.045, bump=0.124)
    with s.group("token"):
        # Rolled edge and instamped edge grades.
        s.cyl((0, 0, 0), R - 0.00011, H - 0.00049, "core", 0.00023, k=120)
        for i in range(112):
            a = i * tau / 112.0
            s.box(
                ((R - 0.00016) * cos(a), (R - 0.00016) * sin(a), 0),
                (0.00031, 0.00054, H - 0.00094),
                "fluted",
                0.00011,
                RZ(a),
                1,
            )
        for d in (-1, 1):
            s.ring((0, 0, d * (H * 0.5 - 0.00043)), R - 0.000434, 0.000423, "fluted", k=176)
            s.ring((0, 0, d * (H * 0.5 - 0.00031)), R - 0.00084, 0.00021, "core", k=170)
            # Convert the stamping to actual relief and an oxidation map.
            n = res
            m = res * 3
            relief0 = relief(m, d > 0)
            a = cv2.resize(relief0, (n, n), interpolation=cv2.INTER_AREA)
            u = np.linspace(-1.0, 1.0, n)
            x, y = np.meshgrid(u, -u)
            r = R - 0.00044
            z = H * 0.5 - 0.000365 + 0.000349 * a
            xyz = np.dstack((r * x, r * y, z)).reshape(-1, 3)
            sy, sx = np.gradient(z, 2 * r / (n - 1))
            ns = normal(np.dstack((-sx, sy, np.ones_like(z)))).reshape(-1, 3)
            idx = faces(n, n)
            inside = (x * x + y * y).ravel()
            idx = idx[(inside[idx] <= 0.999).all(axis=1)]
            g = np.random.default_rng(784 + d)
            v0 = (
                0.37
                + 0.945 * relief0
                + cv2.resize(
                    g.normal(0, 0.092, (22, 22)).astype("f"), (m, m), interpolation=cv2.INTER_CUBIC
                )
            )
            c = np.clip((0.5 + v0 * 0.48)[..., None] * np.array([234, 164, 85]), 0, 255).astype("B")
            shade = sign(s, "medal" + str(d), c, metal=0.82, rough=0.285)
            s.styles[s.coats[shade]][10:12] = (0.92, 0.063)
            s.raw(
                xyz,
                idx,
                ns,
                shade,
                0.5 + np.stack((x, -y), axis=2).reshape(-1, 2) * 0.5,
                xform=I if d > 0 else RY(pi),
            )


def ruler():
    # Face of a recovered steel tape. The steel folds around the guide.
    w, h = 3960, 150
    im = Image.new("RGB", (w, h), "#dca545")
    d = ImageDraw.Draw(im)
    c = "#362a24"
    for i in range(396):
        a = i * 10
        b = 56 if i % 10 == 0 else 39 if i % 5 == 0 else 20
        d.line((a, 0, a, b), fill=c, width=3)
        d.line((a, h, a, h - b * 0.38), fill=c, width=2)
        if i % 10 == 0:
            col = c
            if i % 100 == 0:
                d.rounded_rectangle((a - 40, 49, a + 42, 130), 8, "#9f2b1e")
                col = "#fde893"
            fit(d, (a - 32, 61, 65, 55), str(i // 10), "num", col)
    d.line((0, 5, w, 5), c, 3)
    return roughened(im, 0.73, 768)


def chute(s):
    s.coat("tin", "685442", rough=0.32, metal=0.82, age=0.96, size=0.113, bump=0.23)
    s.coat("mildew", "8b4318", rough=0.45, metal=0.42, age=0.93, size=0.076, kind=3)
    s.coat("fray", "6f5545", rough=0.78, age=1, size=0.04, bump=0.35)
    s.coat("tapeRed", "bd432a", rough=0.63, age=0.92, size=0.053, bump=0.42)
    s.coat("tapeTeal", "368c82", rough=0.56, age=0.92, size=0.048, bump=0.41)
    sign(s, "rule", ruler(), wear=0, rough=0.38, metal=0.35)
    with s.group(xform=T(P0) @ AXIS):
        L = PATH + 0.028
        h = PATH - L / 2
        s.box((h, 0, -0.00144), (L, 0.016, 0.0028), "tin", 0.00078)
        s.box((h, 0, -0.0003), (L, 0.0063, 0.0006), "nickel", 0.00022)
        # Ridge alongside the centred coin. The calibration is on the folded apron.
        for side in (-1, 1):
            s.box((h, 0.004 * side, 0.00243), (L, 0.0016, 0.006), "brassrim", 0.00052)
            s.rod((-0.028, side * 0.00386, 0.005), (PATH, side * 0.00386, 0.005), 0.00062, "chrome")
        s.box((h, -0.006, -0.00539), (L, 0.00213, 0.01476), "mildew", 0.00063)
        s.panel((PATH - 0.198, -0.00714, -0.0054), (0.396, 0.015), "rule")
        s.rod((-0.028, -0.00687, -0.01294), (PATH, -0.00687, -0.01294), 0.00071, "tin")
        for i, x0 in enumerate((0.029, 0.117, 0.291, 0.348)):
            # Escapement clamps patched in two colours. No tape across the rolling face.
            key = "tapeTeal" if i < 2 else "tapeRed"
            s.box((x0, 0.038, -0.008), (0.018, 0.091, 0.012), "tin", 0.002)
            s.box((x0, 0.079, -0.012), (0.042, 0.029, 0.045), "case", 0.003)
            s.box((x0, -0.006, -0.007), (0.018, 0.0038, 0.018), "fray", 0.00086)
            for layer in range(5):
                a = x0 + (layer - 2) * 0.00356
                s.box(
                    (a, -0.0082 - 0.000111 * layer, -0.007),
                    (0.0047, 0.00126, 0.0201 + (layer % 3) * 0.00071),
                    key,
                    0.00029,
                    RY(0.096 * cos(layer * 3.2 + i)),
                )
                s.box((a, 0.0042, -0.014), (0.0049, 0.027, 0.004), key, 0.00053)
            for j in range(2):
                s.rod(
                    (x0 - 0.006 + (0.011 * j), -0.0095, -0.0165),
                    (x0 - 0.004 + (0.011 * j), -0.0095, 0.003),
                    0.00048,
                    "copper",
                )
            bolt(s, (x0, -0.0098, -0.0075), 0.00177, "nickel")
        # A few stray fibres beside the repair, out of the path.
        g = np.random.default_rng(433)
        for x in (0.031, 0.295):
            for i in range(12):
                a = x + g.uniform(-0.005, 0.005)
                b = g.normal() * 0.0051
                p = [
                    (a + j * b, -0.0085 - j * 0.005, -0.016 - 0.01 * j * j)
                    for j in np.linspace(0, g.uniform(0.18, 1.26), 4)
                ]
                s.tube(p, 0.00016, "tapeTeal" if x < 0.1 else "tapeRed", 5)
        for a in (-0.021, PATH - 0.009):
            s.box((a, 0.0135, -0.006), (0.013, 0.036, 0.009), "iron", 0.00055)
            bolt(s, (a, -0.008, -0.006), 0.0022)
    with s.group("keeper"):
        s.cyl(PIN + Y * 0.013, 0.0035, 0.052, "chrome", 0.00076, RX(pi / 2))
        s.cyl(PIN - Y * 0.0126, 0.00348, 0.0024, "brass", 0.0008, RX(pi / 2))
        s.cyl(PIN - Y * 0.0137, 0.00289, 0.00053, "red", 0.00025, RX(pi / 2))
        s.cyl(PIN - Y * 0.0142, 0.0018, 0.00053, "amber", 0.00018, RX(pi / 2))
    s.box(PIN + Y * 0.067, (0.026, 0.062, 0.039), "case", 0.004)
    s.cyl(PIN + Y * 0.033, 0.009, 0.015, "nickel", 0.0011, RX(pi / 2))
    s.ring(PIN + Y * 0.021, 0.006, 0.00117, "iron", RX(pi / 2))
