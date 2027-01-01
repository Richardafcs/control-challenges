"""Clocking out, a reel-to-reel and the coin gate below the two players."""

from math import cos, sin, tau, pi
import numpy as np
from scipy.interpolate import CubicSpline
from .studio import v, T, RZ, RY, RX, X, Y, normal, faces
from .enamel import bolt, nameplate
from .ticket import manufacture
from . import token

WIDTH = 0.19
HEIGHT = 0.102
LEAD = -0.171
PAY = -0.224
CHARGE = 0.239


def punched(s):
    x = PAY
    z = LEAD
    # A printer, bank of magnetic readers and a lamp over the coin.
    s.box((x, -0.448, -0.156), (0.252, 0.062, 0.189), "store", 0.012)
    s.box((x, -0.475, -0.124), (0.223, 0.026, 0.143), "verdig", 0.011)
    s.box((x, -0.486, -0.122), (0.202, 0.013, 0.122), "tapedust", 0.006)
    s.box((x, -0.494, -0.13), (0.196, 0.005, 0.104), "wire", 0.001)
    s.box((x, -0.492, -0.183), (0.221, 0.015, 0.035), "case", 0.003)
    for i in (-1, 1):
        s.box((x + i * 0.109, -0.489, -0.129), (0.014, 0.022, 0.123), "steel", 0.002)
        for j in (-1, 1):
            bolt(s, (x + i * 0.109, -0.501, -0.126 + j * 0.052), 0.0031)
        s.box((x + i * 0.103, -0.499, -0.153), (0.007, 0.014, 0.039), "brassrim", 0.0014)
        for j in range(6):
            y = -0.498 - 0.00047 * j
            s.box((x + i * 0.103, y, -0.101 + 0.006 * j), (0.009, 0.006, 0.001), "black", 0.0003)
        s.box((x + i * 0.113, -0.479, -0.23), (0.014, 0.022, 0.056), "iron", 0.004)
        bolt(s, (x + i * 0.113, -0.494, -0.239), 0.0041)
    s.cyl((x, -0.501, z - 0.002), 0.0065, 0.211, "black", 0.0011, RY(pi / 2))
    for i in range(14):
        s.cyl((x + (i - 6.5) * 0.014, -0.501, z - 0.002), 0.0072, 0.0093, "iron", 0.00056, RY(pi / 2), 26)
    n = 48
    b = np.linspace(0, HEIGHT, n)
    curve = -0.4992 - 0.00065 * np.sin(b * 135) - 0.0046 * (b / HEIGHT) ** 3
    grid = np.empty((n, 2, 3))
    grid[:, :, 0] = [x - WIDTH / 2, x + WIDTH / 2]
    grid[:, :, 1] = curve[:, None]
    grid[:, :, 2] = b[:, None] + z
    d = normal(np.stack((np.zeros(n), -np.ones(n), np.gradient(curve, b)), axis=1))
    uv = np.stack(np.meshgrid((0, 1), 1 - b / HEIGHT), axis=2)
    with s.group("stub"):
        s.raw(grid, faces(n, 2), np.repeat(d, 2, axis=0), "rebate", uv)
    s.box((x, -0.511, z - 0.059), (0.212, 0.018, 0.114), "case", 0.003)
    s.box((x, -0.509, z - 0.017), (0.227, 0.026, 0.031), "verdig", 0.004)
    s.box((x, -0.518, z - 0.014), (0.216, 0.008, 0.023), "iron", 0.002)
    s.box((x, -0.543, z - 0.012), (0.181, 0.007, 0.003), "ticker", 0.0007)
    s.box((x, -0.539, z - 0.008), (0.207, 0.016, 0.004), "steel", 0.001)
    for i in range(14):
        s.box((x + 0.0136 * (i - 6.5), -0.519, z - 0.044), (0.004, 0.006, 0.029), "steel", 0.00083)
    # Allow for the thickness of the moving coin. Shadowed mouth of the chute.
    cx = token.CRADLE[0]
    s.box((cx, -0.538, -0.175), (0.052, 0.014, 0.047), "steel", 0.004)
    s.box((cx, -0.544, -0.19), (0.057, 0.015, 0.02), "iron", 0.002)
    s.box((cx, -0.546, -0.179), (0.053, 0.006, 0.012), "steel", 0.0013)
    for i in (-1, 1):
        s.box((cx + 0.021 * i, -0.532, -0.183), (0.004, 0.035, 0.044), "brassrim", 0.00072)
        s.cyl((cx + i * 0.021, -0.55, -0.194), 0.0024, 0.002, "iron", 0.00031, RX(pi / 2))
    nameplate(s, "cash", (x - 0.063, -0.526, -0.224), 0.074, 0.021, bezel="steel", b=0.0017, rivets=False)
    s.box((x - 0.065, -0.495, -0.285), (0.09, 0.041, 0.067), "iron", 0.007)
    for j in range(6):
        s.box((x - 0.066, -0.516, -0.303 + j * 0.008), (0.069, 0.003, 0.0042), "black", 0.001)
        s.box((x - 0.066, -0.518, -0.304 + j * 0.008), (0.069, 0.003, 0.0012), "steel", 0.00053)
    s.box((x + 0.065, -0.493, -0.281), (0.063, 0.04, 0.058), "steel", 0.004)
    s.box((x + 0.065, -0.516, -0.281), (0.059, 0.008, 0.052), "fan", 0.003)
    for k in range(2):
        xx = x + 0.053 + k * 0.023
        s.cyl((xx, -0.522, -0.284), 0.0087, 0.009, "chrome", 0.001, RX(pi / 2))
        s.cyl((xx, -0.527, -0.284), 0.0057, 0.003, "strike" + "LR"[k], 0.00071, RX(pi / 2))


def rental(s):
    x = CHARGE
    s.box((x, -0.462, -0.216), (0.279, 0.082, 0.271), "cabinet", 0.019)
    s.box((x, -0.49, -0.20), (0.263, 0.041, 0.224), "verdig", 0.012)
    s.box((x, -0.509, -0.186), (0.25, 0.022, 0.14), "knife", 0.008)
    s.box((x, -0.516, -0.184), (0.242, 0.016, 0.131), "ear", 0.0056)
    s.box((x, -0.52, -0.184), (0.23, 0.014, 0.122), "steel", 0.004)
    s.box((x, -0.526, -0.184), (0.223, 0.012, 0.115), "iron", 0.004)
    s.panel((x, -0.53243, -0.184), (0.213, 0.1012), "price")
    for i in (-1, 1):
        for j in (-1, 1):
            bolt(s, (x + i * 0.12, -0.521, -0.184 + j * 0.057), 0.0041, "lever")
        s.box((x + i * 0.129, -0.5, -0.224), (0.012, 0.025, 0.249), "iron", 0.003)
        for j in range(6):
            s.box((x + i * 0.129, -0.514, -0.278 + 0.027 * j), (0.01, 0.009, 0.007), "wire", 0.0013)
    s.box((x, -0.519, -0.254), (0.21, 0.015, 0.015), "black", 0.0032)
    for i in range(12):
        xx = x + (i - 5.5) * 0.016
        s.box((xx, -0.527, -0.254), (0.0128, 0.003, 0.005), "look" if i % 3 != 0 else "ticker", 0.00073)
    # Coin bed against the backdrop, with rim and padded stop.
    xt = token.TAIL[0]
    s.box((xt + 0.025, -0.504, -0.335), (0.124, 0.023, 0.105), "verdig", 0.006)
    s.box((xt + 0.018, -0.512, -0.323), (0.104, 0.011, 0.08), "black", 0.0047)
    s.box((xt + 0.014, -0.517, -0.333), (0.067, 0.005, 0.096), "counter", 0.002)
    s.box((token.WALL + 0.0075, -0.528, -0.328), (0.015, 0.041, 0.087), "leather", 0.002)
    s.box((token.WALL + 0.015, -0.529, -0.327), (0.008, 0.044, 0.095), "tin", 0.002)
    s.box((xt - 0.0033, -0.528, -0.351), (0.013, 0.022, 0.042), "steel", 0.001)
    s.box((xt + 0.029, -0.553, -0.393), (0.121, 0.038, 0.094), "metalcrate", 0.008)
    s.box((xt + 0.029, -0.489, -0.393), (0.121, 0.063, 0.094), "metalcrate", 0.008)
    for i in (-1, 1):
        s.box((xt + 0.031 + 0.052 * i, -0.527, -0.392), (0.011, 0.041, 0.092), "iron", 0.003)
    s.box((xt + 0.029, -0.527, -0.443), (0.121, 0.092, 0.009), "metalcrate", 0.003)
    s.box((xt + 0.03, -0.55, -0.355), (0.115, 0.038, 0.064), "verdig", 0.006)
    s.box((xt + 0.031, -0.548, -0.328), (0.111, 0.02, 0.019), "nickel", 0.004)
    s.box((xt + 0.031, -0.555, -0.322), (0.107, 0.023, 0.01), "steel", 0.002)
    s.box((xt + 0.031, -0.561, -0.318), (0.066, 0.008, 0.004), "sensor", 0.0007)
    nameplate(s, "insert", (xt + 0.03, -0.57, -0.354), 0.085, 0.023, b=0.0016)
    for j in range(3):
        s.rod(
            (x + 0.057 + j * 0.014, -0.519, -0.291), (x + 0.057 + j * 0.014, -0.519, -0.392), 0.005, "boot"
        )
        s.cyl((x + 0.057 + j * 0.014, -0.519, -0.317), 0.007, 0.027, "steel", 0.001)
        s.cyl((x + 0.057 + j * 0.014, -0.519, -0.293), 0.006, 0.006, "ear", 0.001)
    s.box((x + 0.076, -0.516, -0.289), (0.067, 0.025, 0.038), "panel", 0.004)
    for i in (-1, 1):
        bolt(s, (x + 0.076 + 0.023 * i, -0.53, -0.291), 0.003)


# Tape transport. Those small holes rotate with the reels. The loop is inside
# the shell, under the two travelling bands that run between the capstans.
def transport(s):
    s.box((0, -0.449, -0.156), (0.207, 0.07, 0.188), "panel", 0.013)
    s.box((0, -0.47, -0.157), (0.199, 0.04, 0.176), "verdig", 0.009)
    s.box((0, -0.485, -0.161), (0.188, 0.024, 0.164), "case", 0.007)
    s.box((0, -0.494, -0.136), (0.175, 0.017, 0.102), "steel", 0.005)
    s.box((0, -0.499, -0.137), (0.167, 0.012, 0.097), "darkglass", 0.005)
    nameplate(s, "memory", (0, -0.496, -0.21), 0.163, 0.0373, bezel="lever", b=0.002)
    for i, l in enumerate(("takeup", "supply")):
        x = (-0.04, 0.04)[i]
        s.fast_spins.add(l)
        w = (0.0293, 0.0281)[i]
        p = v(x, -0.51, -0.136)
        s.cyl(p, 0.034, 0.009, "tapedust", 0.001, RX(pi / 2), k=72)
        s.cyl(p - Y * 0.004, w, 0.005, "counter", 0.001, RX(pi / 2), k=60)
        s.ring(p - Y * 0.005, 0.034, 0.00069, "nickel", RX(pi / 2), k=80)
        for r in np.arange(0.016, w, 0.0015):
            s.ring(p - Y * 0.006, r, 0.00016, "audit", RX(pi / 2), k=61, j=5)
        with s.group(l):
            for j in range(5):
                t = j * tau / 5
                s.box(
                    (0.021 * cos(t), 0.021 * sin(t), 0.001),
                    (0.02, 0.005, 0.0023),
                    "lever",
                    0.00089,
                    RZ(t),
                    1,
                )
                s.box(
                    (0.021 * cos(t), 0.021 * sin(t), 0.0023),
                    (0.012, 0.0015, 0.00057),
                    "copper",
                    0.00021,
                    RZ(t),
                    1,
                )
                s.cyl((0.0263 * cos(t), 0.0263 * sin(t), 0.0022), 0.0015, 0.0005, "iron", 0.00015, k=14)
            s.spin(
                (0, 0, 0),
                [
                    (0.033, -0.0004),
                    (0.0335, 0.00049),
                    (0.033, 0.0014),
                    (0.0325, 0.002),
                    (0.028, 0.002),
                    (0.028, 0.0004),
                ],
                "alum",
                k=84,
                cap=False,
            )
            s.ring((0, 0, 0.002), 0.0311, 0.0004, "iron", k=72, j=5)
            s.cyl((0, 0, 0.001), 0.014, 0.0037, "lever", 0.00061, k=58)
            s.cyl((0, 0, 0.003), 0.01, 0.0015, "wire", 0.00034, k=58)
            s.cyl((0, 0, 0.005), 0.0054, 0.0064, "steel", 0.00053, k=8)
            s.cyl((0, 0, 0.008), 0.0026, 0.0015, "alum", 0.00044, k=12)
            s.box((0, 0.015, 0.0032), (0.0017, 0.023, 0.00064), "ticker" if i else "reelight", 0.00026)
            s.box((0, 0.033, 0.0024), (0.0031, 0.0024, 0.00044), "ear", 0.00021)
        s.cyl((1.602 * x, -0.512, -0.17), 0.0052, 0.022, "iron", 0.001, RX(pi / 2))
        s.cyl((1.602 * x, -0.523, -0.17), 0.0032, 0.003, "lever", 0.00069, RX(pi / 2))
        s.box((1.73 * x, -0.513, -0.159), (0.0006, 0.005, 0.026), "oxblood", 0.00025, RX(0.1))
        s.rod((x * 1.692, -0.512, -0.17), (0, -0.512, -0.177), 0.001, "leather")
        for j in (-1, 1):
            bolt(s, (x * 2.24, -0.5, -0.154 + j * 0.071), 0.0026, "nickel")
    s.box((0, -0.514, -0.174), (0.032, 0.012, 0.017), "nickel", 0.002)
    s.box((0, -0.52, -0.172), (0.021, 0.006, 0.011), "case", 0.001)
    for j in range(3):
        s.box(
            (-0.007 + 0.007 * j, -0.525, -0.173),
            (0.003, 0.004, 0.003),
            "reelight" if j else "ticker",
            0.00064,
        )
    s.box((0, -0.494, -0.248), (0.14, 0.021, 0.028), "iron", 0.002)
    for j in range(5):
        x = 0.024 * (j - 2)
        s.box((x, -0.511, -0.247), (0.021, 0.025, 0.017), "black" if j != 4 else "ear", 0.002, RX(-0.09))
        s.box((x, -0.522, -0.245), (0.011, 0.003, 0.0018), "nickel" if j else "reelight", 0.00051)


def counter(s):
    s.coat("metalcrate", "283436", rough=0.37, metal=0.46, age=0.91, bump=0.212, kind=3)
    manufacture(s)
    s.box((0, -0.01, -0.516), (1.039, 0.815, 0.857), "cabinet", 0.026)
    s.box((0, -0.397, -0.395), (1.021, 0.068, 0.625), "metalcrate", 0.017)
    s.box((0, -0.431, -0.209), (0.918, 0.034, 0.312), "steel", 0.013)
    s.box((0, -0.441, -0.218), (0.867, 0.021, 0.305), "boot", 0.009)
    # Patterned vents, access panels, worn feet and shields below the pay station.
    for i in (-1, 1):
        s.box((i * 0.496, -0.411, -0.464), (0.055, 0.091, 0.86), "panel", 0.014)
        s.box((i * 0.49, -0.463, -0.432), (0.021, 0.017, 0.761), "brick", 0.006)
        s.box((i * 0.485, -0.47, -0.453), (0.004, 0.009, 0.697), "brassrim", 0.002)
        s.box((i * 0.405, -0.443, -0.239), (0.04, 0.04, 0.278), "case", 0.007)
        for j in range(12):
            s.box((i * 0.406, -0.466, -0.12 - j * 0.021), (0.04, 0.012, 0.012), "iron", 0.003)
            s.box((i * 0.406, -0.474, -0.117 - j * 0.021), (0.023, 0.005, 0.003), "wire", 0.001)
        for j in range(9):
            bolt(s, (i * 0.457, -0.453, -0.051 - 0.087 * j), 0.005)
        s.box((i * 0.202, -0.439, -0.595), (0.379, 0.038, 0.313), "steel", 0.012)
        s.box((i * 0.202, -0.454, -0.595), (0.367, 0.028, 0.292), "verdig", 0.012)
        s.box((i * 0.202, -0.47, -0.552), (0.314, 0.012, 0.14), "counter", 0.006)
        for j in range(10):
            s.box(
                (i * 0.202, -0.482, -0.492 - j * 0.0136), (0.299, 0.018, 0.006), "panel", 0.0016, RX(0.29)
            )
        s.rod((i * 0.032, -0.46, -0.702), (i * 0.37, -0.46, -0.702), 0.0086, "nickel")
        for j in (-1, 1):
            bolt(s, (i * 0.2 + 0.157 * j, -0.47, -0.66), 0.0037, "alum")
        s.box((i * 0.386, -0.351, -0.901), (0.169, 0.137, 0.132), "wire", 0.018)
        s.box((i * 0.386, -0.351, -0.965), (0.178, 0.146, 0.03), "boot", 0.007)
    s.box((0, -0.447, -0.793), (0.921, 0.081, 0.052), "cabinet", 0.012)
    s.box((0, -0.489, -0.791), (0.821, 0.011, 0.008), "steel", 0.003)
    s.box((0, -0.425, -0.052), (0.965, 0.072, 0.048), "metalcrate", 0.011)
    s.box((0, -0.468, -0.054), (0.912, 0.033, 0.019), "brassrim", 0.003)
    s.box((0, -0.485, -0.055), (0.908, 0.014, 0.011), "iron", 0.003)
    # At the centre someone installed a loop of cable and added both colours.
    s.box((-0.08, -0.462, -0.364), (0.384, 0.032, 0.109), "iron", 0.004)
    for j in range(7):
        s.rod((-0.217, -0.478, -0.335 - 0.009 * j), (0.061, -0.478, -0.335 - 0.009 * j), 0.0031, "wire")
    nameplate(s, "vcode", (-0.062, -0.495, -0.366), 0.138, 0.04, b=0.0021)
    for j in (-1, 1):
        for k in range(3):
            line = []
            for t in np.linspace(0, 1, 52):
                line.append(
                    (
                        0.039 * j + j * 0.145 * t + 0.012 * cos(t * 13.1),
                        -0.471 - 0.018 * sin(t * pi) + 0.003 * k,
                        -0.322 - 0.009 * k - 0.027 * t - 0.067 * sin(t * 4.08 + 0.177 * k) - 0.128 * t * t,
                    )
                )
            s.tube(line, 0.004 if k else 0.0057, ["wire", "boot", "copper"][k], 8)
    token.chute(s)
    transport(s)
    punched(s)
    rental(s)
    token.strike(s)
    salvage(s)


def spindle(side, u):
    # Index positions at the two parked lengths are part of the prop.
    # Keep both marks. Gear down the five bright arms so the red leader
    # can be followed at 24 fps, then use the same gearing in reverse.
    home = 0.9 if side else 0.0
    if u is None:
        return home
    first, last = 0.806, 11.066
    rate = 6.7 if side else 7.02
    if u in (first, last):
        return home + u * rate
    travel = (last - first) * rate - tau * (7 if side else 8)
    return home + first * rate + (u - first) * travel / (last - first)


def reel(s, t, t1):
    for i, l in enumerate(("takeup", "supply")):
        x = (-0.04, 0.04)[i]

        def spin(u):
            return T(x, -0.518, -0.136) @ RX(pi / 2) @ RZ(spindle(i, u))

        s.place(l, spin(t), spin(t1))


def stub(s, k=0, l=None):
    if l is None:
        l = k

    def turn(u):
        return T(0, 0, HEIGHT * (u - 1))

    s.place("stub", turn(k), turn(l))


def cue(
    s,
    printing=0,
    printed=None,
    tape=None,
    tape1=None,
    pay=-5,
    pay1=None,
    drop=-1,
    drop1=None,
    free=0,
    fare=0.31,
    off=1,
    lit=0,
):
    reel(s, tape, tape if tape1 is None else tape1)
    stub(s, printing, printed)
    token.animate(s, pay, pay1, drop, drop1)
    s.lit("memory", 0.006 + 0.97 * free)
    s.lit("reelight", 0.019 + 1.44 * free)
    s.lit("price", fare)
    s.lit("cash", 0.015 + off)
    s.lit("ticker", 0.11 + 0.69 * off)
    s.lit("sensor", 0.04 + 0.6 * fare + 0.74 * lit)
    s.lit("look", 0.029 + 0.035 * fare + 0.97 * lit)
    s.lit("rebate", 0.74 + 0.55 * printing)
    s.lit("insert", 0.08 + 0.84 * fare)


def install(s):
    for i, k in enumerate("LR"):
        s.light(
            "wipe" + k,
            (PAY + 0.053 + i * 0.023, -0.537, -0.285),
            ("1df1ff", "ff6122")[i],
            0.000071,
            r=0.007,
            reach=0.048,
            shadow=0.16,
        )
    s.light(
        "amberbar",
        (-0.23, -0.57, -0.16),
        "ffa454",
        0.0045,
        (-0.174, -0.57, -0.17),
        0.014,
        shadow=0.56,
        reach=0.415,
    )
    s.light(
        "charger",
        (0.165, -0.55, -0.18),
        "f8c17a",
        0.005,
        (0.34, -0.55, -0.16),
        0.034,
        shadow=0.67,
        reach=0.315,
    )
    s.light(
        "gutter",
        (-0.312, -0.883, -0.087),
        "75c8ed",
        0.036,
        (0.05, -0.842, -0.074),
        0.031,
        shadow=0.67,
        reach=0.94,
    )
    s.light(
        "train", (0.318, -0.83, 0.097), "3cacd4", 0.062, (0.434, -0.8, 0.31), 0.037, shadow=0.58, reach=1.12
    )
    s.light(
        "spill",
        (0.19, -0.606, -0.392),
        "eb4b26",
        0.004,
        (0.3, -0.597, -0.392),
        0.015,
        shadow=0.7,
        reach=0.46,
    )
    s.light(
        "alley2",
        (-0.29, -0.741, -0.318),
        "ff7222",
        0.006,
        (-0.34, -0.694, -0.038),
        0.035,
        shadow=0.71,
        reach=0.58,
    )
    s.light(
        "amp",
        (0, -0.553, -0.152),
        "ff9a57",
        0.0019,
        (-0.063, -0.563, -0.133),
        0.013,
        reach=0.29,
        shadow=0.41,
    )
    s.light(
        "tube",
        (-0.16, -0.57, -0.358),
        "d89653",
        0.0064,
        (0.129, -0.579, -0.356),
        0.015,
        shadow=0.51,
        reach=0.54,
    )


def focus(s, free=0, charge=0.0, wage=1, train=1, route=0.2):
    s.power("amp", 0.02 + 0.69 * free)
    s.power("amberbar", 0.09 + 0.83 * wage)
    s.power("charger", 0.23 + 0.63 * charge)
    s.power("spill", 0.26 + 0.75 * charge)
    s.power("train", 0.25 + 0.75 * train)
    s.power("tube", 0.11 + route)
    s.power("gutter", 0.7)
    s.power("alley2", 0.85)


def salvage(s):
    # Tin, old cloth-covered wires and crimped copper.
    for j in range(2):
        x = -0.171 + 0.023 * j
        color = ["218b8c", "b34a2e"][j]
        rubber = s.coat("splice" + str(j), color, rough=0.46, metal=0.14, age=0.85, size=0.156)
        s.cyl((x, -0.52, -0.299), 0.0061, 0.009, "iron", 0.0011, RX(pi / 2))
        s.cyl((x, -0.523, -0.299), 0.0048, 0.006, "brass", 0.00047, RX(pi / 2), 6)
        s.cyl((x, -0.523, -0.299), 0.003, 0.008, rubber, 0.00065, RX(pi / 2), 16)
        # Follow the service wiring back through the bottom right corner of the warning.
        xy = np.array(
            [
                (x, -0.527, -0.299),
                (x - 0.001, -0.53, -0.305),
                (-0.178 + 0.019 * j, -0.522, -0.337),
                (-0.155 + 0.017 * j, -0.516, -0.398 + 0.005 * j),
                (-0.078 + 0.007 * j, -0.513, -0.405 + 0.007 * j),
                (-0.033 + 0.004 * j, -0.511, -0.396 + 0.006 * j),
                (-0.010 + 0.005 * j, -0.510, -0.381 + 0.004 * j),
                (0.002 + 0.009 * j, -0.507, -0.366),
                (0.013 + 0.009 * j, -0.511, -0.342),
                (0.019 + 0.011 * j, -0.514, -0.331),
                (0.019 + 0.011 * j, -0.498, -0.33),
            ]
        )
        path = CubicSpline(np.arange(len(xy)), xy, axis=0, bc_type="natural")
        s.tube(path(np.linspace(0.0, 10.0, 71)), 0.00232, rubber, 14)
        for i in [0.0, 0.51, 1.56, 2.31, 6.34, 9.73]:
            p = path(i)
            s.rod(
                p - 0.00099 * normal(path(i, 1)),
                p + 0.00099 * normal(path(i, 1)),
                0.0028,
                "tin" if i else "copper",
            )
        # Stitched band near the loose end.
        for i in np.arange(4.05, 4.276, 0.032):
            p = path(i)
            tng = normal(path(i, 1))
            s.rod(p - 0.001 * tng, p + 0.001 * tng, 0.00287, "woven", 12)
        s.cyl((0.019 + 0.011 * j, -0.496, -0.33), 0.00467, 0.009, "tin", 0.00066, RX(pi / 2), k=6)
        s.cyl((0.019 + 0.011 * j, -0.501, -0.33), 0.00391, 0.0023, "brass", 0.00033, RX(pi / 2), k=9)
    s.box((0.0245, -0.476, -0.33), (0.058, 0.03, 0.028), "iron", 0.004)
    for i in range(2):
        s.box((0.0245, -0.491, -0.34 + i * 0.02), (0.057, 0.004, 0.0029), "tin", 0.00045)
        bolt(s, (0.025 + (i - 0.5) * 0.041, -0.492, -0.33), 0.00258, "chrome")

    # A fraying strip pressed around the leads and over the warning.
    knots = np.array(
        [
            [-0.112, -0.4981, -0.37],
            [-0.115, -0.5, -0.377],
            [-0.124, -0.517, -0.388],
            [-0.133, -0.518, -0.399],
            [-0.143, -0.496, -0.412],
            [-0.154, -0.477, -0.418],
        ]
    )
    arc = CubicSpline(np.arange(len(knots)), knots, axis=0, bc_type="natural")
    for j in range(7):
        p = np.linspace(j % 3 * 0.046, 5.0 - j % 4 * 0.061, 31)
        pos = arc(p)
        up = normal(arc(p, 1))
        across = normal(np.cross(up, Y))
        N = normal(np.cross(up, across))
        a = (j - 3) * 0.00281
        centre = pos + across * a + N[:, 1:2] * (j % 2) * 0.00028 * Y
        s.raw(
            np.stack([centre - across * 0.00154, centre + across * 0.00154], axis=1),
            faces(31, 2),
            np.repeat(N, 2, axis=0),
            "fray",
        )
        if j in (0, 1, 6):
            s.tube(centre[:10] + np.linspace(0.004, 0.0, 10)[:, None] * (-X - Y), 0.000232, "fray")
