"""Viewpoint and shutter for the paired first-return comparisons."""

import numpy as np
from cinema.edit import smooth
from .prism import radial, take


def drift(lo, hi, t):
    return smooth(np.clip((t - lo) / (hi - lo), 0.0, 1.0))


def readout(t):
    q = drift(0.482, 0.596, t)
    return radial(42.0 - 20 * q, 0.220 - 0.038 * q, z=0.137 - 0.020 * q, stop=17)


def swing(k):
    q = drift(0.02, 0.973, k)
    return radial(22 + 88 * q, 0.182 - 0.003 * np.sin(q * np.pi), z=0.117 + q * 0.005, stop=17)


from scipy.interpolate import PchipInterpolator

altitude = PchipInterpolator(
    [0.596, 0.602, 0.626, 0.651, 0.685, 0.726, 0.766, 0.804, 0.862],
    [0.122, 0.127, 0.172, 0.213, 0.276, 0.333, 0.371, 0.392, 0.411],
)


def hoist(t):
    a = drift(0.596, 0.681, t)
    d = drift(0.721, 0.867, t)
    ox = -0.182 + 0.182 * drift(0.596, 0.777, t)
    oy = -0.074 - 0.030 * drift(0.596, 0.717, t)
    oz = float(altitude(t))
    width = 0.182 + 0.094 * a - 0.018 * d
    angle = 110.0 - 19.0 * a + 44 * d
    return radial(angle, width, x=ox, y=oy, z=oz, stop=17)


# Shutter edges in shot-local frames, then the corresponding SI time.
# Every moving comparison uses one lens and one scene clock. Freeze
# each take separately when the referee has ended it.
FALL = 90
TURN = 54
FLY = 88
TWIN = 57
FIRST = ("b_move", "b_tilt")
SECOND = ("a_both", "b_both")
# A disabled channel means original requests, not zero velocity.
GROUPS = {
    "drop": (FIRST, FALL),
    "turn": (FIRST, TURN),
    "rise": (FIRST, FLY),
    "both": (SECOND, TWIN),
}
last_clock = PchipInterpolator(
    [0.0, 10.0, 35.0, 56.0, 65.0, 88.0], [0.596, 0.618, 0.709, 0.776, 0.800, 0.862]
)


def shot(key, name, j):
    q = take(name)
    n = GROUPS[key][1]
    k = np.clip(float(j), 0, n) / n
    if key == "drop":
        t = 0.482 + 0.114 * (0.89 * k + 0.11 * drift(0, 1, k))
        return t, readout(t)
    if key == "turn":
        return q.contact, swing(k)
    if key == "rise":
        t = min(q.stop, float(last_clock(k * n)))
    elif key == "both":
        t = min(q.stop, 0.596 + 0.250 * k)
    else:
        raise ValueError(key)
    return t, hoist(t)


def sample_key(key, name, n):
    j = max(0, min(GROUPS[key][1], int(n)))
    if key == "turn" and j == 0:
        return "drop", name, FALL
    if key == "rise" and j == 0:
        return "turn", name, TURN
    if key in ("rise", "both"):
        q = take(name)
        if shot(key, name, j)[0] >= q.stop - 1e-8:
            while j > 0 and shot(key, name, j - 1)[0] >= q.stop - 1e-8:
                j -= 1
    return key, name, j


def exposure(key, name, j):
    centre, view = shot(key, name, j)
    if j in (0, GROUPS[key][1]) or (key in ("rise", "both") and centre >= take(name).stop - 1.0e-8):
        return centre, centre, view
    t0, cam0 = shot(key, name, j - 0.22)
    t1, cam1 = shot(key, name, j + 0.22)
    return t0, t1, np.stack((cam0, cam1))


def samples():
    return tuple(
        dict.fromkeys(
            sample_key(key, name, j)
            for key, (pair, n) in GROUPS.items()
            for j in range(n + 1)
            for name in pair
        )
    )
