"""The sound edit for Borrowed Light.

--sheet reconstructs placements from the motion negatives without audio files.
For a picture rebuild, take the released stereo mix directly from the MP4.
The optional mixing path requires matching source takes, which are not
in the project. Each effect can have a lead-in before its sync mark.

"""

from pathlib import Path
import numpy as np
import argparse
import scipy.signal as sig
import scipy.ndimage as ndi
from functools import lru_cache
from math import sin, cos
import json
from cinema.edit import SHOTS, TOTAL, FPS, lead as L, moment
from cinema.shoot import roll, optics
from cinema import token

STEMS = None
HZ = 48000
duration = TOTAL / FPS


def ns(t):
    return int(round(t * HZ))


def d(a):
    return 10.0 ** (np.asarray(a) / 20.0)


def db(x):
    return 20 * np.log10(np.maximum(1.0e-8, np.abs(x)))


@lru_cache(22)
def stem(k):
    import soundfile as sf

    a, sr = sf.read(STEMS / (k + ".wav"), dtype="float32", always_2d=True)
    if HZ != sr or a.shape[1] != 2:
        raise ValueError(f"{k} requires stereo at {HZ} Hz")
    return a


def filt(a, low=None, high=None):
    if low is not None:
        a = sig.sosfilt(sig.butter(2, low, "high", fs=HZ, output="sos").astype("f"), a, axis=0)
    if high is not None:
        a = sig.sosfilt(sig.butter(2, high, "low", fs=HZ, output="sos").astype("f"), a, axis=0)
    return a


def fade(a, left=0.007, right=0.03):
    for x, f in [(a, left), (a[::-1], right)]:
        n = min(len(a), ns(f))
        if n:
            x[:n] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n)))[:, None]
    return a


def tempo(a, k):
    if abs(k - 1) < 0.00001:
        return a
    ratio = np.round(k * 1000).astype(int)
    return sig.resample_poly(a, 1000, ratio, axis=0).astype("f")


def dry(a, peak=-10.0, pan=0.0, width=1.0):
    n = a.mean(axis=1, keepdims=True)
    a = n + width * (a - n)
    a *= d(peak) / max(1.0e-6, np.max(np.abs(a)))
    if np.isscalar(pan):
        a *= np.sqrt([1.0 - pan, 1.0 + pan])
    else:
        p = np.linspace(pan[0], pan[1], len(a), dtype="f")
        a[:, 0] *= np.sqrt(1.0 - p)
        a[:, 1] *= np.sqrt(1.0 + p)
    return a


def automate(a, keys, origin=0):
    k = np.asarray(keys, float)
    a *= d(np.interp(np.arange(len(a), dtype="f") / HZ + origin, k[:, 0], k[:, 1]))[:, None]
    return a


def layer(dst, t, x, level=0):
    start = ns(t)
    n = min(len(x) + min(0, start), len(dst) - max(0, start))
    if n > 0:
        dst[max(0, start) : max(0, start) + n] += x[max(0, -start) : max(0, -start) + n] * d(level)


def empty():
    return np.zeros((ns(duration), 2), "f")


space = None
bands = {}
placed = []


def add(
    bus,
    key,
    at,
    src,
    end,
    peak,
    pan=0.0,
    speed=1.0,
    sync=None,
    lp=None,
    hp=None,
    send=-15.0,
    fadein=0.004,
    fadeout=0.046,
    auto=None,
    width=0.86,
    flip=False,
):
    placed.append(
        dict(
            bus=bus,
            take=key,
            at_s=at,
            source_in_s=src,
            source_out_s=end,
            peak_db=peak,
            pan=pan,
            speed=speed,
            source_sync_s=sync,
            lowpass_hz=lp,
            highpass_hz=hp,
            send_db=send,
            fade_in_s=fadein,
            fade_out_s=fadeout,
            automation=auto,
            width=width,
            reverse=flip,
        )
    )
    if STEMS is None:
        return
    x = stem(key)[ns(src) : ns(end)].copy()
    if flip:
        x = x[::-1]
    x = tempo(x, speed)
    x = filt(x, hp, lp)
    x = fade(x, fadein, fadeout)
    x = dry(x, peak, pan, width)
    t = at if sync is None else at - ((end - sync) if flip else (sync - src)) / speed
    if auto:
        automate(x, auto, t)
    if bus not in bands:
        bands[bus] = empty()
    layer(bands[bus], t, x)
    if send is not None:
        layer(space, t, x, send)


def room_return():
    # Early reflections in a 3.5 m shop, damped by the shutter. A diffuse
    # tail made with a short section of the rain take as the exciter.
    a = empty()
    for dt, f in [
        (0.0053, -7.5),
        (0.0109, -3),
        (0.0164, -7.7),
        (0.0205, -8.6),
        (0.0311, -9.5),
        (0.048, -11.7),
    ]:
        layer(a, dt, space[:, ::-1] if dt in (0.0053, 0.0164, 0.0311) else space, f)
    a = filt(a, 117, 7011)
    n = ns(1.62)
    wet = np.zeros_like(a)
    for i in (0, 1):
        tx = stem("rain")[ns(39.0 + i * 2) : ns(39.0 + i * 2) + n, i]
        tx = np.gradient(np.gradient(tx))
        tx = filt(tx - tx.mean(), 218, 7563)
        tt = np.arange(n, dtype="f") / HZ
        tx = tx * (1.0 - np.exp(-tt * 104)) * np.exp(-tt * 13.7)
        tx[: ns(0.019)] = 0
        tx /= np.sqrt(np.sum(tx * tx))
        wet[:, i] = sig.oaconvolve(space[:, i] * 0.81 + space[:, 1 - i] * 0.31, tx, mode="full")[: len(a)]
    return 0.53 * a + 0.561 * wet


def beds():
    # Inside, outside, and back under the grille. Media clocks influence
    # offscreen perspective, never the occurrence of a hit.
    out = L("train")
    shut = L("shut")
    bolt = L("bolt")
    stub = L("stub")
    tape = L("again")
    end = moment("tape", 0.806)
    dance = L("dance")
    dim = L("spent")
    sw = L("dawn")
    title = L("title")
    cr = L("credit")
    add(
        "city",
        "rain",
        0,
        27,
        55,
        -21.7,
        width=1.26,
        send=None,
        fadein=0.471,
        fadeout=2.1,
        hp=71,
        lp=11433,
        auto=[
            (0, -11),
            (3, -4),
            (5, -9),
            (9, -5),
            (out - 0.36, -4),
            (out, 0.0),
            (shut - 0.1, 0),
            (shut + 0.04, -8),
            (bolt - 0.2, -7),
            (bolt, 0.8),
            (stub - 0.149, 0.18),
            (stub + 0.06, -7),
        ],
    )
    add(
        "city",
        "nighttrain",
        out - 9.23,
        0.0,
        34.8,
        -13.45,
        pan=(-0.309, 0.345),
        width=1.12,
        speed=1.131,
        send=None,
        hp=29,
        lp=12845,
        fadein=0.46,
        fadeout=2.19,
        auto=[
            (out - 6, -16),
            (out - 2, -16),
            (out - 0.47, -8.4),
            (out + 0.213, 0.72),
            (shut - 0.161, 1.1),
            (shut + 0.019, -11.76),
            (bolt - 0.14, -10.07),
            (bolt + 0.09, -1.54),
            (stub - 0.191, -3),
            (stub + 0.07, -14.2),
            (stub + 2, -16.0),
        ],
    )
    add(
        "city",
        "rain",
        stub,
        21,
        55.82,
        -24.6,
        width=1.23,
        hp=66,
        lp=5800,
        send=None,
        fadein=2,
        fadeout=3,
        auto=[
            (stub, -3),
            (tape - 0.71, -3),
            (tape, -9),
            (end - 0.621, -9.5),
            (end - 0.13, -24),
            (end + 0.26, -23),
            (end + 1.31, -2),
            (L("rule"), 0.4),
            (L("ask"), -4.2),
            (L("pin"), -3),
        ],
    )
    add(
        "city",
        "rain",
        L("answer") - 0.91,
        23.2,
        55.09,
        -23.8,
        width=1.15,
        hp=78,
        lp=5003,
        send=None,
        fadein=1.96,
        fadeout=1.034,
        auto=[
            (L("pin"), -5.0),
            (L("buy"), -6.0),
            (L("read"), -10.5),
            (dance, -11.5),
            (dim - 0.06, -17),
            (dim + 0.47, -13),
            (dim + 1.69, 0.6),
        ],
    )
    add(
        "city",
        "rain",
        L("vacant") - 0.267,
        31.137,
        55.82,
        -21.0,
        width=1.07,
        hp=72,
        send=None,
        fadein=2.3,
        fadeout=1.669,
        auto=[
            (dim, -4),
            (L("vacant") + 0.66, -3.65),
            (L("reply"), -7),
            (L("stay"), -5),
            (sw, -2),
            (title + 0.37, 1.26),
            (cr - 0.42, -1.96),
            (cr + 1.28, -7),
        ],
    )
    add(
        "city",
        "nighttrain",
        title - 1.04,
        25.0,
        34.85,
        -26.0,
        pan=0.24,
        hp=63,
        lp=870,
        send=None,
        fadein=2.21,
        fadeout=4.1,
    )
    add(
        "city",
        "viaduct",
        0.02,
        23.8,
        39.0,
        -31.0,
        width=1.24,
        speed=0.897,
        hp=46,
        lp=3312,
        send=None,
        fadein=0.45,
        fadeout=1.239,
    )
    add(
        "room",
        "viaduct",
        0.03,
        0.118,
        7.004,
        -25.6,
        0.26,
        0.814,
        lp=5831,
        send=-9,
        fadein=0.227,
        fadeout=1.33,
    )
    add(
        "room",
        "viaduct",
        8.012,
        0.014,
        7.757,
        -28.5,
        -0.19,
        0.746,
        lp=4660,
        send=-10,
        fadein=1.0,
        fadeout=1.08,
    )
    for s, j, p, k in [("shut", 0, -22.6, 0.93), ("wait", 0, -25.4, 0.763), ("spent", 0, -23.5, 0.895)]:
        add(
            "room",
            "viaduct",
            L(s) + 0.009,
            10.872,
            15.49,
            p - 5,
            0.074,
            k,
            sync=11.073,
            hp=94,
            lp=4561,
            send=-8,
            fadeout=0.74,
        )
    add(
        "room",
        "viaduct",
        L("wait") + 0.82,
        21,
        36.1,
        -30.5,
        -0.19,
        1.008,
        lp=2460,
        send=None,
        fadein=0.75,
        fadeout=2.21,
    )
    add(
        "room",
        "viaduct",
        L("same") - 0.5,
        1.15,
        6.91,
        -32,
        -0.14,
        0.698,
        lp=6089,
        send=-13.0,
        fadein=1.05,
        fadeout=0.52,
    )
    add(
        "room",
        "viaduct",
        L("spent") + 0.929,
        25.7,
        40.0,
        -32.4,
        0.11,
        0.852,
        lp=2903,
        send=None,
        fadein=0.873,
        fadeout=2.31,
    )


# Stable five-stroke phrase, first hinted at in the waning light,
# then recognized on the two bells. Same timing, sides and micro-dynamics.
INFLECT = [0.88, 1.97, -0.8, -1.8, 0.11]
BREATHE = [
    0.7,
    -0.7,
    -4.6,
    -4.2,
    -2.5,
    -4.3,
    -3.9,
    -2.25,
    -6.2,
    -4.1,
    -6.84,
    -4.8,
    -7.0,
    -5.81,
    -5.9,
    -3.34,
    -1.71,
    -1.5,
]


def timbre(side, p):
    return (1.094 if not side else 0.809) * p


def echo(side, t, pan, j):
    src, sync, end = ((7.197, 7.2815, 7.831), (10.745, 10.8056, 11.39))[side]
    strength = INFLECT[j]
    add(
        "prelude",
        "knock",
        t + 0.0012,
        src,
        end,
        [-22.7, -20.1, -20.3, -19.4, -17.28][j] + strength,
        pan,
        timbre(side, 1.0),
        sync=sync,
        hp=108,
        lp=3718,
        send=-6.814,
    )


def table():
    for track in ("a", "tape", "b"):
        q = roll(track)
        for j, (when, side) in enumerate(q.hits):
            h = moment(track, when)
            r = 2 * side - 1
            accent = [0, -1.86, 0.39, -0.718, -1.55, -0.76, 0.206, -1.27][j % 8]
            # Recorded events timestamp end of the two-millisecond collision step.
            # Foley is placed at the event. Stereo width changes with the cut.
            quiet = 0.0
            near = j < 2
            pan = 0.357 * r
            lp = 14118
            wet = -11.7
            if track == "a" and h >= L("record"):
                if h < L("watched"):
                    quiet = -6.54
                    lp = 3751
                elif h < L("train"):
                    quiet = -2.0
                    pan = -pan
                else:
                    quiet = -15.1
                    lp = 2031
                    wet = -7.0
            if track == "b" and j == 0:
                pan *= -0.44
            peak = (-10.56 if near else -11.58) + quiet + accent
            if track == "b" and j == 24:
                peak = -8.04
                wet = -8.4
            if side == 0:
                # The attacks on the five rubber hits were located in the source waveform.
                seq = [(1.573, 1.593, 1.926), (3.273, 3.3058, 3.641), (5.126, 5.16, 5.476)]
                num = (j // 2) % 3
            else:
                seq = [(7.635, 7.6826, 7.987), (9.732, 9.7753, 10.142)]
                num = (j // 2) % 2
            src, sync, end = seq[num]
            e = next(e for e in q.events if e["kind"] == "hit" and e["index"] == j + 1)
            # Move the listener with the carriage over the last unbroken take.
            if track == "b" and j >= 2:
                shot = SHOTS["dance"]
                c = optics.take(shot, shot.frame(when))
                dv = e["ball"] - c[:3]
                distance = np.linalg.norm(dv)
                pan = 0.8 * (dv @ c[3:6]) / (dv @ c[9:12] * c[12]) + 0.173 * r
                if j < 20:
                    peak += -18 * np.log10(distance / 0.83) + BREATHE[j - 2] - 0.65
                    lp = min(16100, 7070 / distance**1.35)
                    wet = -8.82 + 13 * np.log10(distance / 0.85)
                else:
                    peak += INFLECT[j - 20] - 0.68
                    echo(side, h, pan, j - 20)
            # Vary the foley with the measured impulse and the distance from centre.
            edge = min(1.0, e["radial"] / 0.043)
            peak += np.clip(6.5 * np.log10(e["impulse"] / 0.012), -1.67, 1.73) - 1.52 * edge
            slight = 1.0 + 0.028 * sin(j * 1.893 + 0.153) + 0.046 * edge
            speed = (0.72 if near else 0.907 if side else 0.976) * slight
            if track == "b" and j >= 2:
                speed *= 1.091 if not side else 0.918
            if track == "tape" and j == 1:
                speed = 0.791
                peak += 0.05
            add(
                "ball",
                "celluloid",
                h,
                src,
                end,
                peak,
                pan,
                speed,
                sync=sync,
                hp=135,
                lp=lp,
                send=wet,
                width=0.48,
            )
            if side == 1:
                add(
                    "ball",
                    "celluloid",
                    h + 0.0013,
                    5.132,
                    5.481,
                    peak - 9.6,
                    pan,
                    0.748 * speed,
                    sync=5.16,
                    hp=161,
                    lp=7504,
                    send=-12.0,
                )
            else:
                add(
                    "ball",
                    "celluloid",
                    h + 0.0015,
                    9.66,
                    10.053,
                    peak - 7.14,
                    pan,
                    1.142 * speed,
                    sync=9.7753,
                    hp=200,
                    lp=7846,
                    send=-12.0,
                )
            if near or j % 3 or track == "b":
                # A slightly rounder sound for L, a grainier click on R.
                pick = [[0.16, 1.294, 2.49, 5.004, 6.392], [8.11, 9.724, 11.755, 13.385, 16.007]][side][
                    (j // 2 + 2) % 5
                ]
                add(
                    "ball",
                    "hopper",
                    h + 0.0008,
                    pick - 0.041,
                    pick + 0.271,
                    peak - (5.65 if near else 5.9 + 1.13 * sin(j * 3.62)),
                    pan,
                    0.941 * slight * ((0.77 if side else 0.98) if near else (1.04 if side else 1.21)),
                    sync=pick,
                    hp=128,
                    lp=lp,
                    send=wet - 1.0,
                )
            if j < 2 or j == 24:
                # A restrained cabinet resonance below the short ping.
                add(
                    "ball",
                    "knock",
                    h + 0.002,
                    9.0,
                    9.578,
                    peak - 9.48,
                    pan * 0.7,
                    0.73 if side else 0.824,
                    sync=9.024,
                    lp=1716,
                    send=-7.0,
                )
            if track == "tape" and j == 1:
                add(
                    "ball",
                    "knock",
                    h + 0.002,
                    3.66,
                    4.057,
                    -24.34,
                    -0.28,
                    0.658,
                    sync=3.695,
                    hp=119,
                    lp=3404,
                    send=-7.0,
                )
            # Quiet geared approach before contact. More audible in close shots.
            windows = [(14.534, 15.194), (18.321, 18.981), (16.338, 16.819)]
            w, e = windows[j % 3]
            gear = (0.785 if near else 1.372) * slight
            loud = (-29.7 if near else -37.33) + quiet
            if near:
                if j == 1 and track == "b":
                    add(
                        "servos",
                        "elbow",
                        h - 0.626,
                        11.319,
                        12.558,
                        -38.0,
                        -0.29,
                        1.206,
                        sync=11.98,
                        lp=3650,
                        send=-13.4,
                    )
                    add(
                        "servos",
                        "tin",
                        h - 0.452,
                        27.377,
                        27.969,
                        -36.0,
                        -0.18,
                        1.027,
                        hp=410,
                        lp=7971,
                        send=-9.0,
                        flip=True,
                    )
                if track == "tape":
                    loud -= 0.82
            elif j % 3 == 2:
                loud -= 4.71
            if track == "b" and j > 2:
                gear *= 1.0 + 0.108 * cos(0.93 * j)
            add(
                "servos",
                "celluloid",
                h - 0.036,
                w,
                e,
                loud,
                pan * 0.68,
                gear,
                sync=e - 0.04,
                hp=208,
                lp=5000,
                send=-13.0,
                fadeout=0.077,
            )
        for j, (when, dv) in enumerate(q.gusts):
            h = moment(track, when)
            if j == 0:
                p = -0.69 * np.sign(dv[1])
                # The first valve has a thinner spring. Its partner on the other side
                # of the window makes the same lower sweep on the replay and retry.
                start = 20.052 if p < 0 else 18.127
                add(
                    "gust",
                    "knock",
                    h - 0.008,
                    start,
                    start + 0.306,
                    -25.73,
                    p,
                    1.194 if p < 0 else 0.747,
                    sync=start + 0.075,
                    hp=187,
                    lp=8494,
                    send=-10.0,
                )
                if p > 0:
                    add(
                        "gust",
                        "tin",
                        h + 0.138,
                        21.34,
                        21.907,
                        -32.5,
                        (p, -0.15),
                        0.794,
                        hp=195,
                        lp=7319,
                        send=-9.52,
                    )
                add(
                    "gust",
                    "plume",
                    h - 0.041,
                    3.908,
                    4.138,
                    -20.31,
                    (p, 0.49 * p),
                    0.677,
                    sync=3.936,
                    send=-8.7,
                    lp=13590,
                    hp=430,
                )
                add(
                    "gust",
                    "plume",
                    h,
                    4.169,
                    4.554,
                    -18.66,
                    (p, -0.41 * p),
                    0.563,
                    sync=4.218,
                    send=-9.0,
                    lp=15786,
                    hp=226,
                )
                add(
                    "gust",
                    "celluloid",
                    h - 0.017,
                    23.102,
                    23.492,
                    -22.4,
                    p,
                    0.721,
                    sync=23.174,
                    hp=220,
                    lp=7323,
                    send=-9.35,
                )
                add(
                    "gust",
                    "plume",
                    h + 0.09,
                    8.01,
                    9.997,
                    -31.14,
                    (p, -p),
                    1.04,
                    sync=8.464,
                    hp=266,
                    lp=2777,
                    send=-12.4,
                )
            elif track == "b" and j == 1:
                add(
                    "gust",
                    "plume",
                    h + 0.002,
                    7.477,
                    7.869,
                    -22.31,
                    0.42,
                    0.712,
                    sync=7.536,
                    hp=330,
                    lp=12636,
                    send=-13.0,
                )
            else:
                p = 0.082 if dv[1] < 0 else -0.082
                add(
                    "gust",
                    "plume",
                    h,
                    1.086,
                    1.395,
                    -36.0 + np.cos(float(j)) - (12 if track == "a" and h > L("record") else 0),
                    p,
                    1.543 + 0.1 * cos(1.5 * j),
                    sync=1.133,
                    hp=608,
                    lp=6043,
                    send=-11.0,
                )


def flutters():
    # A miniature foil flutters at the mouth of the working nozzle. Keep the
    # sound identical on the two B shots. Cut to the low updraft at the bat.
    for track in ("a", "tape", "b"):
        t = moment(track, 0.424)
        p = -0.68 if track == "a" else 0.68
        a, b, syn = (5.183, 6.188, 5.46) if p < 0 else (7.735, 8.835, 7.953)
        add(
            "wind",
            "silk",
            t + 0.096,
            a,
            b,
            -24.64,
            p,
            0.97 if p < 0 else 1.159,
            sync=syn,
            hp=430,
            lp=12684,
            send=-13.8,
        )
        # Their split tails shift in opposite directions as the arms adjust.
        if track == "b":
            add(
                "wind",
                "celluloid",
                moment(track, 0.525),
                14.698,
                15.184,
                -34.2,
                (0.063, -0.315),
                1.318,
                sync=14.901,
                hp=189,
                lp=5447,
                send=-13.0,
            )
        u = moment(track, 0.503)
        add(
            "wind",
            "silk",
            u,
            11.267,
            12.572,
            -23.95,
            (-0.13, 0.12),
            1.32,
            sync=11.769,
            hp=39,
            lp=4021,
            send=-13.2,
        )
        add(
            "wind",
            "silk",
            u + 0.047,
            23.111,
            23.5,
            -34.94,
            (0.21, -0.13),
            0.666,
            sync=23.302,
            hp=209,
            lp=6788,
            send=-12.6,
        )
        if track != "a":
            u = moment(track, 0.686)
            add(
                "wind",
                "silk",
                u,
                13.213,
                14.292,
                -25.9,
                (-0.24, 0.08),
                0.889,
                sync=13.684,
                hp=54,
                lp=4491,
                send=-14.2,
            )
            if track == "b":
                u = moment(track, 0.812)
                add(
                    "wind",
                    "silk",
                    u,
                    20.773,
                    21.222,
                    -33.7,
                    (0.036, 0.27),
                    0.679,
                    sync=21.036,
                    hp=129,
                    lp=5211,
                    send=-13.62,
                )
    add(
        "wind",
        "silk",
        L("slit") + 0.314,
        11.397,
        12.57,
        -25.944,
        (-0.16, 0.20),
        0.98,
        sync=11.759,
        lp=2381,
        hp=27.0,
        send=-15.0,
    )
    # Near the opening optic, inside the last unbroken rally, and the slow
    # private return to the keys. Proximity, never an extra contact.
    add(
        "wind",
        "silk",
        0.879,
        13.18,
        14.418,
        -26.61,
        (0.17, -0.043),
        0.687,
        sync=13.744,
        hp=45,
        lp=2784,
        send=-13.0,
    )
    add(
        "wind",
        "silk",
        2.95,
        20.739,
        21.208,
        -34.2,
        (0.25, -0.024),
        0.594,
        sync=21.035,
        hp=153,
        lp=6102,
        send=-11.0,
    )
    add(
        "wind",
        "silk",
        moment("b", 5.401),
        16.1,
        17.22,
        -25.62,
        (-0.163, 0.291),
        1.924,
        sync=16.519,
        hp=55,
        lp=3713,
        send=-15.0,
    )
    add(
        "wind",
        "silk",
        moment("b", 5.868),
        17.693,
        18.43,
        -25.83,
        (0.263, -0.227),
        1.86,
        sync=18.06,
        hp=68,
        lp=4222,
        send=-16.0,
    )
    add(
        "wind",
        "silk",
        moment("outro", 0.816),
        14.773,
        15.937,
        -32.0,
        -0.316,
        1.381,
        sync=15.211,
        hp=62,
        lp=3121,
        send=-13.0,
    )


def mechanics():
    # Start on a tight relay, a very light buzz and the winding sound.
    add("machine", "knock", 0.292, 18.117, 18.881, -17.5, 0.063, 0.743, sync=18.206, send=-9.0)
    add("machine", "plume", 0.531, 23.0, 24.656, -30.0, 0.093, 0.853, hp=198, lp=4618, send=-8.7)
    add(
        "machine",
        "plume",
        L("record") - 0.182,
        26.248,
        27.907,
        -21.2,
        0.21,
        1.209,
        hp=220,
        send=-10.0,
        fadeout=0.149,
    )

    def blades(h, k, peak, pan=0.0, src=0):
        a, b, c = [(24.481, 24.912, 25.245), (27.924, 28.213, 28.58)][src]
        add("machine", "shutters", h, a, c, peak, pan, k, sync=b, send=-7.83)
        add(
            "machine",
            "celluloid",
            h - 0.018,
            16.356,
            16.908,
            peak - 11.2,
            pan,
            k,
            sync=16.799,
            hp=284,
            lp=5197,
            send=-11.12,
        )

    blades(L("shut") + 0.558, 0.71, -12.0)
    add("machine", "shutters", L("bolt") + 0.084, 7.069, 8.076, -17.23, -0.26, 0.9, sync=7.286, send=-7.0)
    add(
        "machine",
        "shutters",
        L("bolt") + 52 / FPS,
        0.015,
        3.161,
        -13.71,
        0.0,
        0.831,
        sync=1.884,
        send=-7.9,
        hp=56,
    )
    add("machine", "viaduct", L("bolt") + 0.235, 5.933, 7.576, -26.0, -0.441, 0.892, sync=7.288, send=-8.0)
    blades(L("buy") + 0.678, 0.821, -11.83, src=1)
    blades(L("spent") + 0.401, 0.697, -14.41)
    # The pay slip and a token; the keeper stays shut until they agree.
    add("paper", "cash", L("stub") + 0.051, 22.098, 22.951, -18.55, -0.087, 0.972, sync=22.122, send=-11.67)
    add("paper", "cash", L("stub") + 0.913, 23.61, 24.685, -18.73, -0.087, 0.986, sync=23.87, send=-10.31)
    add("paper", "knock", L("wage") + 0.18, 16.207, 16.908, -18.52, -0.063, 0.786, sync=16.268, send=-12.0)
    drop = L("wage") + (5.0 + token.HIT / 0.018) / 24
    add("paper", "cash", drop, 0.292, 1.013, -12.335, 0.107, 0.86, sync=0.36, send=-9.75)
    add("paper", "cash", drop + 0.16, 16.752, 17.537, -18.42, 0.06, 1.159, sync=16.813, send=-8.7)
    # The machine can afford to remember the last set of movements.
    add("paper", "shutters", L("rewind") + 0.058, 14.002, 14.489, -14.3, 0.15, 1.27, sync=14.1, send=-12.0)
    add(
        "paper",
        "shutters",
        L("rewind") + 0.141,
        16.241,
        20.814,
        -21.5,
        0.075,
        1.92,
        hp=348,
        lp=5992,
        send=-13.0,
        fadein=0.348,
        fadeout=0.063,
    )
    add("paper", "knock", L("free") + 0.074, 20.052, 20.68, -17.85, 0.213, 1.15, sync=20.156, send=-10.0)
    add(
        "paper",
        "shutters",
        L("free") + 0.129,
        14.408,
        16.225,
        -25.3,
        0.122,
        1.135,
        send=-8.0,
        fadein=0.056,
        fadeout=0.394,
    )
    add(
        "paper",
        "shutters",
        L("again") - 0.157,
        15.32,
        18.57,
        -29.1,
        -0.05,
        0.426,
        hp=154,
        lp=1751,
        send=-11.0,
        fadein=0.216,
        fadeout=0.15,
    )
    # No impact, crash, bounce or alarm at the rejected clearance.
    add("paper", "knock", L("cost") + 0.159, 14.244, 14.913, -20.2, 0.23, 0.92, sync=14.36, send=-10.07)
    add("paper", "plume", L("cost") + 0.501, 16.155, 16.675, -23.15, 0.064, 0.797, sync=16.25, send=-5.63)
    # The left-green then right-red agreement retracts the pin.
    p = moment("coin", 0.0)
    add("coin", "knock", p - 0.072, 20.056, 20.717, -17.6, 0.041, 0.834, sync=20.163, send=-12.0)
    add("coin", "cash", p + 0.019, 0.289, 0.764, -16.93, -0.111, 0.916, sync=0.361, send=-8.51)
    add(
        "coin",
        "cash",
        p + 0.132,
        7.318,
        11.437,
        -19.66,
        (-0.42, 0.4),
        1.537,
        lp=8106,
        hp=201,
        send=-10.21,
        auto=[(p + 0.12, -12.6), (p + 0.432, -10), (p + 1.087, -4), (p + 2.198, 0)],
    )
    add("coin", "plume", p + 0.497, 23.173, 24.538, -26.74, (-0.21, 0.12), 0.75, hp=278, send=-8)
    hit = moment("coin", token.FINISH)
    add("coin", "cash", hit, 15.521, 16.183, -13.3, 0.224, 0.707, sync=15.579, send=-8.448)
    add("coin", "cash", hit + 0.251, 16.314, 17.537, -16.68, 0.277, 0.986, sync=16.36, send=-9.08)
    add("coin", "shutters", hit + 0.543, 7.087, 8.143, -17.7, 0.11, 1.059, sync=7.277, lp=6537, send=-8.377)
    add("coin", "knock", hit + 0.476, 1.783, 2.35, -21.05, 0.07, 0.816, sync=1.84, send=-4.63)


def talk():
    for k in ("pact", "outro"):
        outro = k == "outro"
        q = roll(k)

        def motor(t, j, index, speed, level=0.0, rev=False):
            p = -0.39 if not j else 0.363
            a, b = [(14.585, 15.162), (18.384, 18.933), (16.372, 16.815), (19.117, 19.638)][index]
            add(
                "fingers",
                "celluloid",
                moment(k, t),
                a,
                b,
                -29.87 + level,
                p,
                speed,
                hp=132,
                lp=6237,
                send=-8.52,
                flip=rev,
            )

        if not outro:
            add(
                "fingers",
                "elbow",
                moment(k, 0.317),
                11.22,
                12.627,
                -40.8,
                -0.355,
                1.307,
                hp=123,
                lp=3499,
                send=-9.0,
            )
            add(
                "fingers",
                "elbow",
                moment(k, 2.31),
                13.613,
                15.205,
                -39.9,
                0.316,
                1.375,
                hp=163,
                lp=3993,
                send=-8.0,
            )
            motor(0.17, 0, 1, 0.958, -2.0)
            motor(0.627, 0, 2, 1.52, -1.1)
            motor(1.591, 0, 0, 1.196, -2.72)
            motor(1.505, 1, 3, 1.164, -3.29)
            motor(2.267, 1, 0, 0.942, -2)
            motor(3.018, 1, 1, 1.472, -0.61, True)
            motor(3.538, 1, 3, 1.284, -0.87)
        else:
            add(
                "fingers",
                "elbow",
                moment(k, 7.351),
                31.448,
                33.779,
                -43.38,
                0.22,
                1.213,
                hp=150,
                send=-12.0,
            )
            motor(0.383, 0, 1, 1.0, -0.59)
            motor(0.796, 0, 3, 1.56, -1.22)
            motor(1.589, 1, 0, 1.093, -1.72, True)
            motor(2.342, 1, 2, 1.557, -0.33)
            motor(3.137, 0, 1, 1.173, -2)
            motor(3.61, 1, 1, 1.1, -7.73, True)
            motor(4.17, 0, 3, 1.26, -8.27)
            motor(4.557, 1, 2, 1.334, -7.31)
            motor(5.036, 0, 0, 1.419, -7.25)
            motor(5.51, 1, 1, 1.175, -7.93)
            motor(6.117, 0, 1, 1.409, -9.04, True)
            motor(7.03, 0, 1, 1.201, -1)
            motor(7.353, 1, 0, 1.19, -2.11)
        for i, (j, a, b, f) in enumerate(q.beats):
            t = moment(k, a)
            release = moment(k, b)
            pan = 0.386 * (2 * j - 1)
            kc = 1.0 + 0.031 * sin(i * 4.7)
            strength = 1.74 * cos(i * 2.981) + 0.75 * sin(i * 1.17)
            level = -14.21 + strength
            if outro and i > 2:
                if i < 8:
                    kc = 1.0
                    level = -15.98 + INFLECT[i - 3]
                else:
                    level = [-14.92, -17.12, -14.33, -16.6, -17.8, -18.1][i - 8]
            if outro and i in (2, 4, 6, 9, 11):
                level -= 0.4
            pan *= 1.127
            # The two spring keys persist after the rental lapses. Keep the order,
            # release times and relative timing of the staged gestures.
            src, sync, end = ((7.197, 7.2815, 7.831), (10.745, 10.8056, 11.39))[j]
            add(
                "pads",
                "knock",
                t,
                src,
                end,
                level,
                pan,
                timbre(j, kc),
                sync=sync,
                hp=75,
                lp=3567,
                send=-7.93,
            )
            src, sync, end = ((0.201, 0.309, 0.78), (1.761, 1.846, 2.382))[j]
            add(
                "pads",
                "knock",
                t + 0.0017,
                src,
                end,
                level - 4.89,
                pan,
                (0.928 if not j else 0.664) * kc,
                sync=sync,
                hp=370,
                lp=5520,
                send=-8.14,
            )
            add(
                "pads",
                "knock",
                release,
                16.196,
                16.705,
                level - 10.7,
                pan,
                0.932 * kc,
                sync=16.267,
                lp=6120,
                send=-12.0,
            )
            add(
                "pads",
                "hopper",
                t + 0.0006,
                2.438,
                2.827,
                level - 6.6,
                pan,
                (1.325 if not j else 1.041) * kc,
                sync=2.489,
                lp=4193,
                send=-8.3,
            )
            if not outro or i in (2, 3, 7, 8, 10, 13):
                src, sync, end = ((18.077, 18.153, 18.635), (21.818, 21.875, 22.42))[j]
                add(
                    "pads",
                    "plume",
                    t + 0.001,
                    src,
                    end,
                    level - 12.413,
                    pan,
                    0.819 if not j else 0.722,
                    sync=sync,
                    send=-4.46,
                )
    add(
        "city",
        "rain",
        L("dawn") - 0.09,
        7.106,
        14.315,
        -26.0,
        hp=120,
        width=1.113,
        send=None,
        fadein=0.74,
        fadeout=2.0,
    )
    add("city", "viaduct", L("dawn") - 0.3, 34.256, 39.72, -30.1, -0.15, 0.988, send=None, fadein=1.0)


def cab():
    # Moving behind the optical block brings its hum inside our head.
    add(
        "wall",
        "transformer",
        L("spent") - 4.64,
        26.592,
        32.19,
        -24.51,
        0.043,
        1.224,
        lp=1289,
        hp=47,
        width=1.31,
        send=None,
        fadein=1.409,
        fadeout=0.155,
    )
    add(
        "wall",
        "shutters",
        L("spent") - 3.961,
        10.493,
        12.093,
        -31.3,
        (0.23, -0.16),
        1.066,
        lp=4327,
        hp=199,
        width=1.114,
        send=-13.0,
        fadein=0.42,
        fadeout=0.473,
        flip=True,
    )
    # A sound like a third player, first from steel and finally from the street.
    z = moment("tape", 0.806)
    add(
        "wall",
        "transformer",
        0.243,
        0.174,
        7.979,
        -18.2,
        -0.08,
        0.874,
        sync=0.361,
        send=-11.6,
        lp=7377,
        hp=42,
        fadeout=0.66,
    )
    add(
        "wall",
        "transformer",
        L("record") - 2.95,
        26.057,
        37.81,
        -26.3,
        (-0.34, 0.235),
        0.881,
        send=-14,
        lp=2908,
        hp=32,
        fadein=1.51,
        fadeout=2.57,
        auto=[(L("watched"), 0.07), (L("train") + 0.49, -7), (L("shut"), -12)],
    )
    add(
        "wall",
        "transformer",
        L("shut") + 0.53,
        7.947,
        12.834,
        -13.34,
        -0.081,
        0.859,
        sync=8.014,
        send=-11,
        hp=27.0,
        lp=3732,
        fadeout=1.19,
    )
    add(
        "wall",
        "transformer",
        L("bolt") + 2.157,
        0.298,
        0.871,
        -18.69,
        0.029,
        0.661,
        sync=0.365,
        hp=29,
        lp=1878,
        send=-8.6,
        fadeout=0.28,
    )
    add(
        "room",
        "tin",
        L("bolt") + 2.332,
        34.0,
        34.713,
        -22.8,
        0.21,
        0.81,
        sync=34.156,
        hp=69,
        lp=4301,
        send=-10.0,
    )
    # A spring-loaded hopper both times, followed by a short fall into the scoring area.
    for shot, speed in [("again", 0.864), ("read", 1.016)]:
        tt = L(shot)
        add(
            "paper",
            "hopper",
            tt - 0.728,
            17.44,
            19.238,
            -23.98,
            0.27,
            speed,
            sync=18.73,
            hp=204,
            lp=5153,
            send=-8.8,
            fadeout=0.169,
        )
        add(
            "paper",
            "hopper",
            tt - 0.116,
            20.246,
            20.81,
            -24.45,
            0.34,
            speed,
            sync=20.333,
            hp=102,
            lp=2919,
            send=-11.93,
        )
    # An electrical hum withdrawing into the background. The machine deliberately
    # leaves off on a held breath. No click or impact at the loss.
    add(
        "wall",
        "transformer",
        L("again") - 0.454,
        26.369,
        35.523,
        -27.2,
        -0.17,
        0.759,
        hp=30,
        lp=786,
        fadein=1.02,
        fadeout=2.23,
        send=None,
        auto=[(L("again"), -7), (L("oppose"), -2), (z - 1, -2), (z - 0.28, -7.67), (z + 0.007, -37.44)],
    )
    add(
        "wall",
        "transformer",
        z - 3.17,
        8.147,
        12.1,
        -31.26,
        0.06,
        1.205,
        hp=50,
        lp=540,
        send=None,
        flip=True,
        fadein=0.54,
        fadeout=0.249,
    )
    add(
        "room",
        "tin",
        L("wait") + 0.902,
        0.465,
        1.533,
        -23.64,
        -0.46,
        0.644,
        sync=0.873,
        hp=250,
        lp=8571,
        send=-4.29,
    )
    add(
        "room",
        "tin",
        L("rule") + 1.66,
        4.691,
        6.229,
        -28.67,
        -0.382,
        0.69,
        sync=5.362,
        hp=255,
        lp=7113,
        send=-6.0,
    )
    # Homemade circuitry closing one half at a time.
    add(
        "wall",
        "transformer",
        L("cost") + 0.143,
        0.302,
        4.251,
        -24.1,
        0.353,
        1.333,
        sync=0.365,
        lp=5024,
        hp=167,
        send=-11.0,
        fadeout=0.749,
    )
    add(
        "wall",
        "transformer",
        L("rule") + 0.048,
        17.388,
        23.9,
        -38.4,
        0.113,
        0.797,
        lp=5420,
        hp=137,
        send=-10.0,
        fadein=0.93,
        fadeout=0.619,
    )
    add(
        "wall",
        "knock",
        L("signal") + 0.123,
        18.124,
        18.628,
        -24.05,
        -0.061,
        1.094,
        sync=18.204,
        hp=281,
        lp=7251,
        send=-8.24,
    )
    add(
        "wall",
        "transformer",
        L("signal") + 0.028,
        4.223,
        6.185,
        -31.91,
        -0.209,
        1.917,
        hp=270,
        lp=7319,
        send=-13.0,
        fadein=0.179,
        fadeout=0.142,
    )
    # Contact microphone on the tape measure itself. Tinkle synchronised
    # to the instant the coin reaches the keeper.
    p = moment("coin", 0.0)
    last = moment("coin", token.FINISH)
    add(
        "coin",
        "tin",
        last,
        24.471,
        26.2,
        -17.42,
        (-0.39, 0.429),
        0.657,
        sync=25.776,
        hp=147,
        lp=11900,
        send=-11.0,
    )
    add(
        "coin",
        "tin",
        p + 0.387,
        19.568,
        20.716,
        -24.48,
        (-0.52, 0.312),
        0.645,
        hp=383,
        lp=6356,
        send=-8.0,
        fadeout=0.196,
    )
    add(
        "coin",
        "transformer",
        p - 0.014,
        7.944,
        8.566,
        -20.751,
        -0.194,
        1.659,
        sync=8.015,
        lp=4089,
        send=-8.7,
    )
    add(
        "wall",
        "transformer",
        L("buy") + 0.378,
        0.23,
        3.461,
        -19.17,
        -0.046,
        0.942,
        sync=0.36,
        lp=6196,
        hp=54,
        send=-11.6,
        fadeout=0.876,
    )
    add(
        "wall",
        "transformer",
        L("spent") + 0.354,
        7.949,
        13.764,
        -16.25,
        -0.078,
        0.789,
        sync=8.014,
        send=-11,
        hp=29.0,
        lp=3172,
        fadeout=2.15,
    )
    # The last echo could have come from outside.
    add(
        "room",
        "tin",
        L("vacant") + 0.784,
        8.0,
        9.221,
        -28.84,
        -0.47,
        0.746,
        sync=8.387,
        hp=229,
        lp=6319,
        send=-5.46,
    )
    D = L("dawn")
    add(
        "room",
        "tin",
        D + 0.123,
        10.067,
        11.48,
        -25.146,
        -0.297,
        0.81,
        sync=10.674,
        hp=88,
        lp=6907,
        send=-10.3,
    )
    add(
        "room",
        "tin",
        D + 0.67,
        14.69,
        15.43,
        -26.18,
        -0.29,
        0.748,
        sync=14.969,
        hp=226,
        lp=6318,
        send=-8.116,
    )
    add(
        "room",
        "tin",
        D + 0.973,
        12.137,
        13.57,
        -25.93,
        -0.283,
        0.752,
        sync=12.659,
        hp=389,
        lp=7203,
        send=-8.09,
    )
    add(
        "room", "tin", D + 1.855, 33.916, 34.77, -23.7, 0.447, 0.92, sync=34.144, hp=114, lp=5311, send=-6.0
    )


def score():
    start = L("pin")
    if abs(moment("b", 11.07) - start - 24.0) >= 0.04:
        raise ValueError("Score cue off sync")
    add(
        "score",
        "borrow",
        start,
        0,
        24,
        -10.42,
        width=1.017,
        fadein=0.05,
        fadeout=0.063,
        hp=31,
        send=None,
        auto=[
            (start, -0.63),
            (start + 5, -1.75),
            (L("read"), -0.13),
            (L("adapt"), -0.91),
            (L("dance") + 0.3, -0.62),
            (L("dance") + 2.9, -3.44),
            (L("dance") + 4.7, -2.63),
            (L("dance") + 7.77, -2),
            (L("spent") - 1.29, -1.6),
            (L("spent") - 0.12, -2.4),
        ],
    )


def stats(x, step=2):
    y = x[: len(x) // (step * HZ) * step * HZ].reshape(-1, step * HZ * 2)
    v = db(np.mean(y * y, axis=1) ** 0.5)
    pk = db(np.max(abs(y), axis=1))
    print("By", step, "s")
    for j in range(0, len(v), 9):
        print("   ".join([f"{k * step:3} {v[k]:3.0f}/{pk[k]:3.0f}" for k in range(j, min(j + 9, len(v)))]))


def tc(x, n=4):
    return float(db(np.max(np.abs(sig.resample_poly(x, n, 1, axis=0)))))


def master(x, name, target=-16.6):
    import soundfile as sf
    import pyloudnorm as pyln

    x = filt(x, 23.0)
    meter = pyln.Meter(HZ)
    lufs = meter.integrated_loudness(x)
    print("unlimited", name, len(x) / HZ, lufs, "peaks", db(abs(x).max()), "mean", x.mean())
    x = x * d(target - lufs + 0.13)
    # A musical release on sparse high-amplitude transients, stereo coupled.
    rect = np.max(np.abs(x), axis=1)
    ahead = ndi.maximum_filter1d(rect, ns(0.009))
    level = np.minimum(1.0, d(-2.55) / (ahead + 1.0e-7))
    slow = ndi.minimum_filter1d(level, ns(0.017), origin=ns(0.007))
    slow = sig.lfilter([0.0008], [1, -0.9992], 1.0 - slow)
    level = ndi.uniform_filter1d(np.minimum(level, 1.0 - slow), ns(0.0034))
    x *= level[:, None]
    print("Reduction % samples over 2dB", np.mean(level < d(-2)) * 100)
    print("Pre delivery", meter.integrated_loudness(x), "dBTP", tc(x))
    sf.write(name, x, HZ, subtype="PCM_24")
    stats(x)
    return x


def main():
    global STEMS, space
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sheet", type=Path, help="Output placement summary JSON")
    p.add_argument("--stems", type=Path, help="Folder of matching unmixed stereo WAVs")
    p.add_argument("--output", type=Path, help="New PCM WAV, requires --stems")
    args = p.parse_args()
    if bool(args.stems) != bool(args.output) or not (args.sheet or args.output):
        p.error("Use --sheet alone or supply --stems and --output together")
    for path in (args.sheet, args.output):
        if path:
            if path.exists():
                p.error("Choose new output names")
            path.parent.mkdir(parents=True, exist_ok=True)
    if args.output and (args.sheet == args.output or args.output.suffix.lower() != ".wav"):
        p.error("The mix requires a separate WAV file")
    STEMS = args.stems
    if STEMS:
        space = empty()
    beds()
    table()
    flutters()
    mechanics()
    talk()
    cab()
    if STEMS:
        bands["roomreturn"] = room_return()
        effects = sum(bands.values())
    score()
    if STEMS:
        master(effects + bands["score"], args.output)
    if args.sheet:
        args.sheet.write_text(json.dumps(placed, ensure_ascii=False), encoding="utf-8")
        print(len(placed), "placements across", len(set(x["take"] for x in placed)), "source takes")


if __name__ == "__main__":
    main()
