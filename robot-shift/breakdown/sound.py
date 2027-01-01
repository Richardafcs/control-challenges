"""Sound edit for This Return and the 15-second split-screen.

Export placements with --sheet. The two released MP4 files each carry
their final stereo mix, usable directly without any of the private takes.
Run one mix per process. All times in seconds.
"""

import argparse
import json
from math import cos
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d

from cinema import soundedit as fx
from cinema.soundedit import add
from cinema.edit import SHOTS
from . import cue as C, path, arena

fps = C.FPS
end = C.TOTAL / fps
ts = fx.ns
k = fx.HZ
ROOT = Path(__file__).resolve().parents[1]


def shape(x, centre, Q, level):
    # A bell filter for matching distance and sibilants between clauses.
    if not level:
        return x
    w = 2 * np.pi * centre / k
    u = -2 * np.cos(w)
    a = np.sin(w) / (2 * Q)
    gain = 10 ** (level / 40)
    return signal.lfilter([1.0 + a * gain, u, 1.0 - a * gain], [1.0 + a / gain, u, 1.0 - a / gain], x)


def narration():
    y = fx.empty() if fx.STEMS else None
    if fx.STEMS:
        import pyloudnorm as ln

        m = ln.Meter(k)
    entries = []

    def speech(name, a, b, at=None, level=0, speed=1.0, pan=0.0, tone=(), radio=False):
        if at is None:
            at = a
        entries.append(
            dict(
                bus="voice",
                take=name,
                at_s=at,
                source_in_s=a,
                source_out_s=b,
                level_trim_db=level,
                speed=speed,
                pan=pan,
                tone_db=tone,
                radio=radio,
            )
        )
        if not fx.STEMS:
            return
        x = fx.stem(name)[ts(a) : ts(b)].copy()
        x = fx.tempo(x, speed).mean(1)
        x = signal.sosfilt(signal.butter(2, [90, 12201], fs=k, btype="bandpass", output="sos"), x)
        for f, g in zip([(178, 0.84), (824, 0.69), (2959, 0.76), (7504, 1.0)], tone):
            x = shape(x, *f, g)
        # The comparison lives on the little speakers on either side of the board.
        if radio:
            mono = fx.filt(x, 241, 5257)
            mono = shape(mono, 1334, 1.6, 4.35)
            mono = shape(mono, 448, 1.0, -3.6)
            x = 0.265 * x + 0.906 * mono
        x = fx.fade(x[:, None], 0.023, 0.045)[:, 0]
        l = m.integrated_loudness(x)
        x *= fx.d(-21.8 - l + level)
        rms = np.sqrt(uniform_filter1d(x**2, ts(0.205)).clip(0))
        g = 0.51 * np.minimum(0, -18.5 - fx.db(rms))
        x *= fx.d(uniform_filter1d(g, ts(0.18)))
        x = np.stack([x] * 2, axis=1) * np.sqrt([1.0 - pan, 1.0 + pan])
        print(name, a, b, "at", at, "LU", round(l, 2), "pk", round(fx.db(np.max(abs(x))), 1))
        fx.layer(y, at, x)
        fx.layer(fx.space, at, x, -8.8 if radio else -18.5)

    speech("serve-pickup", 0, 1.51, 0.0, -0.98, 0.982, tone=(0.5, -1.2, -0.8, -1.3))
    speech("serve-pickup", 1.53, 3.25, 1.48, 0.09, 1.036, tone=(-1, 0.0, -0.7, -2.41))
    speech("serve-pickup", 3.3, 4.63, 3.278, -0.866, 0.967, tone=(1.0, 1, 0.0, -2.5))
    speech("serve-pickup", 4.72, 7.72, 4.68, 0.14, 1.059, tone=(-1.7, 1, 0.4, -1.91))
    speech("serve-voice", 7.78, 12.39, 7.733, 0.11, 1.036, tone=(-1.05, 1.84, 0.85, -3.28))
    speech("serve-voice", 12.42, 13.12, 12.179, -0.39, 1.015, -0.16, (-1.3, 1.49, 1.61))
    speech("serve-voice", 15.04, 15.76, 14.217, -0.57, 0.987, 0.16, (-1.24, 1.45, 1.84))
    for off, second in ((12.801, 14.888), (47.017, 48.894)):
        speech("lamps-voice", 7.11, 8.55, off, -1.059, 1.074, -0.39, (0, 0, 0, 1.0), True)
        speech("lamps-voice", 8.84, 10.29, second, -1.177, 1.105, 0.39, (0, 0, 0, 1.0), True)
    speech("tilt-voice", 0, 3.2, 16.299, 0.02, 1.042, tone=(-1.4, 0.55, 0.8, -1.2))
    for a, b, shift in [
        (4.08, 9.4, 0.0),
        (9.4, 12.21, -0.107),
        (12.21, 15.0, 1.019),
        (15.0, 17.26, 2.21),
        (18.3, 19.8, 3.91),
    ]:
        speech("tilt-voice", a, b, a + 16.171 + shift, 0.24, 1.0, tone=(-0.45, 0.4, 0.45, 0.28))
    speech("lamps-voice", 0, 2.8, 39.934, -0.91, 0.984, tone=(0.22, -1.3, -1.64, -1.91))
    speech("lamps-voice", 3.62, 6.99, 43.334, 0.18, 1.0, tone=(-0.45, 0.65, 0.61))
    speech("lamps-pickup", 10.57, 12.8, 50.51, -0.9, 0.986, tone=(0.45, -0.69, -1.4, -2.22))
    speech("lamps-pickup", 13.1, 15.98, 55.165, -0.23, 1.0, tone=(0, -0.3, -0.3, -1.0))
    speech("lamps-voice", 15.984, 17.842, 57.991, -0.16, 1.0, tone=(-1, 0.27, 0, 0))
    speech("sight-voice", 2.6, 6.13, 59.97, -0.14, 1.087, tone=(-1.5, 0.4, -0.4, -3.15))
    speech("sight-voice", 6.13, 8.83, 63.442, 0.12, 1.063, tone=(-1.7, 0.33, 0.55, -2.7))
    speech("sight-voice", 8.86, 13.13, 66.117, 0.08, 1.069, tone=(-1.44, 0.41, 0.1, -2.32))
    speech("sight-voice", 13.16, 14.67, 70.463, -0.1, 1.02, tone=(-0.69, 0.4, 0, -0.49))

    return y, entries


# Short springy clicks for changes in the diagram, distinct from a ball strike.
def lever(t, pan, peak=-27, speed=1.0):
    add("tick", "knock", t, 18.117, 18.449, peak, pan, speed, sync=18.206, hp=401, lp=5842, send=-9)
    add(
        "tick",
        "cash",
        t + 0.015,
        22.108,
        22.452,
        peak - 8.4,
        -0.46 * pan,
        0.9 * speed,
        sync=22.138,
        hp=632,
        send=-11,
    )


def sweep(t, seg, pan=0, db=-29, speed=1.0):
    a, b, c = [(16.1, 16.52, 17.22), (17.69, 18.061, 18.43), (14.773, 15.211, 15.937)][seg]
    add(
        "sweep",
        "silk",
        t,
        a,
        c,
        db,
        pan,
        speed,
        sync=b,
        hp=61,
        lp=6381,
        send=-12.3,
        fadein=0.071,
        fadeout=0.103,
    )


def cross(t, pan, db=-26, speed=1):
    add(
        "pass", "plume", t, 7.474, 7.90, db, pan, speed, sync=7.536, hp=394, lp=7767, send=-11, fadeout=0.09
    )


def hold(t, pan, db=-26):
    # Relay cut-outs, never a fake knock against a window.
    add("stop", "shutters", t, 24.47, 25.245, db, pan, 0.671, sync=24.912, hp=46, lp=2065, send=-14.5)


def hit(t, pan=-0.15, j=1, db=-17, speed=0.946):
    a, b, c = [
        (7.635, 7.6826, 7.987),
        (1.573, 1.593, 1.926),
        (9.732, 9.7753, 10.142),
        (3.273, 3.3058, 3.641),
    ][j % 4]
    add("ball", "celluloid", t, a, c, db, pan, speed, sync=b, hp=100, lp=13126, send=-8.7, width=0.48)
    add(
        "ball",
        "hopper",
        t + 0.001,
        2.435,
        2.852,
        db - 5,
        pan,
        0.923 * speed,
        sync=2.49,
        hp=154,
        lp=8338,
        send=-8.7,
    )
    add("ball", "knock", t + 0.001, 9.0, 9.578, db - 8.6, pan * 0.7, 0.71, sync=9.024, lp=1721, send=-9)
    a, b = [(14.534, 15.194), (18.321, 18.981), (16.338, 16.819)][j % 3]
    add(
        "servo",
        "celluloid",
        t - 0.055,
        a,
        b,
        db - 14.67,
        pan * 0.72,
        speed * 1.24,
        sync=b - 0.04,
        hp=117,
        lp=5004,
        send=-13,
        fadeout=0.066,
    )


def study():
    y, entries = narration()
    add(
        "hall",
        "rain",
        0.0,
        5,
        56.0,
        -27.0,
        send=None,
        hp=98,
        lp=8262,
        width=1.14,
        fadein=0.18,
        fadeout=2.25,
        auto=[
            (0.0, 1),
            (2, -1),
            (5, -0.7),
            (12, -4),
            (15.6, 1.0),
            (18.91, 1),
            (19.95, -4.0),
            (27, -6),
            (34.1, -2.1),
            (38.1, -4.0),
            (42, -6.42),
            (47, -3.0),
        ],
    )
    add(
        "hall",
        "rain",
        44.75,
        16.43,
        51.68,
        -27.3,
        send=None,
        hp=60,
        lp=8941,
        fadein=1.82,
        fadeout=1.166,
        auto=[(45.5, -5.5), (52, -3.91), (62, -4.15), (69, -4.2), (71.88, 1.7), (79, 1.6), (80, -5.4)],
    )
    add(
        "hall",
        "viaduct",
        0.0,
        0.041,
        7.454,
        -24.7,
        0.14,
        0.882,
        send=None,
        fadein=0.201,
        fadeout=1.45,
        hp=48,
        lp=1104,
    )
    add(
        "hall",
        "viaduct",
        7.2,
        19.0,
        40.0,
        -32.19,
        (-0.09, 0.13),
        0.986,
        send=None,
        fadein=1.9,
        fadeout=2.83,
        hp=43,
        lp=1204,
    )
    add(
        "hall",
        "viaduct",
        23.0,
        1.99,
        17.0,
        -31.0,
        0.21,
        0.785,
        send=None,
        fadein=3.1,
        fadeout=1.53,
        hp=51,
        lp=1691,
    )
    add(
        "hall",
        "viaduct",
        46.0,
        6.0,
        40.0,
        -31.43,
        (-0.24, 0.18),
        0.882,
        send=None,
        fadein=2.1,
        fadeout=1.53,
        hp=56,
        lp=2111,
    )
    # The prologue opens on a wide tracking shot before the first gust.
    game = json.loads((ROOT / "work/night/b.json").read_text())
    t0 = arena.CUE.frame(0.214) / fps
    hit(t0, 0.312, 0, -17.61, 0.806)
    wind = (arena.CUE.frames + SHOTS["same"].frame(0.424) - SHOTS["same"].offset) / fps
    cross(wind, (0.45, -0.22), -20.8, 0.682)
    add(
        "gust",
        "plume",
        wind + 0.087,
        4.169,
        4.554,
        -22.7,
        (0.49, -0.41),
        0.57,
        sync=4.218,
        hp=249,
        lp=9002,
        send=-9.34,
    )
    sweep(C.QUIZ / fps, 0, 0.136, -25.6, 1.3)
    lever(C.QUIZ / fps, -0.09, -25, 0.698)
    lever(C.FALL / fps, 0.197, -23.3, 0.999)
    add(
        "servo",
        "elbow",
        11.036,
        11.319,
        12.558,
        -30.0,
        (-0.3, 0.3),
        0.619,
        sync=11.98,
        hp=53,
        lp=3092,
        send=-15,
    )
    lever(292 / fps, -0.52, -27.0, 0.714)
    lever(341 / fps, 0.52, -27.2, 0.905)
    sweep((C.TURN + 29) / fps, 2, (0.213, -0.213), -26.8, 0.505)
    lever((C.TURN + 56) / fps, -0.149, -26.2, 1.083)
    # One synchronous launch. Contact is registered 2 ms after the start of the step.
    for key, start in [("rise", C.RELEASE), ("both", C.DOUBLE_RELEASE)]:
        keys, n = path.GROUPS[key]

        def find(name, t):
            a, b = 0, n
            for u in range(32):
                m = (a + b) * 0.5
                if path.shot(key, name, m)[0] >= t - 1e-9:
                    b = m
                else:
                    a = m
            return (start + b) / fps

        for part, name in enumerate(keys):
            q = path.take(name)
            pan = [-0.55, 0.55][part]
            if part == 0:
                hit(
                    find(name, q.meta["hit"]),
                    0.0,
                    1,
                    -13.07 if key == "rise" else -16.82,
                    0.769 if key == "rise" else 0.846,
                )
            if q.pass_ok:
                cross(find(name, q.stop), pan, -23.4 if key == "rise" else -26.5, 0.74 if part else 1.06)
            else:
                hold(find(name, q.stop), pan, -22.93)
        sweep((start + 0.49 * n) / fps, 0, (-0.191, 0.142), -25.7, 0.863)
    sweep(C.WIND / fps, 1, (0.27, -0.27), -27.4, 1.023)
    reverse = (C.WIND - 4 + SHOTS["gust"].frame(0.424) - SHOTS["gust"].offset) / fps
    cross(reverse, (-0.7, -0.34), -24.4, 0.796)
    sweep(C.REVERSE / fps, 1, (0.27, -0.27), -28.0, 1.051)
    lever(C.REVERSE / fps, 0.14, -29.1, 1.236)
    hold((C.CROSS_START + (C.CROSS_END - C.CROSS_START) * (0.852 - 0.777) / 0.085) / fps, -0.518, -27.2)
    cross(C.CROSS_END / fps, 0.426, -27.4, 0.627)
    lever((C.CROSS_END + 4) / fps, -0.44, -26.91, 1.305)
    sweep(C.DOUBLE / fps, 1, -0.24, -26.57, 0.915)
    lever((C.DOUBLE + 5) / fps, 0.0, -27.0, 1.002)
    add(
        "servo",
        "elbow",
        (C.DOUBLE + 29) / fps,
        11.248,
        12.347,
        -28.5,
        (0.35, -0.32),
        0.891,
        sync=11.861,
        hp=97,
        lp=2348,
        send=-13,
    )
    # Lamps and the gap between the two failures.
    add("ticket", "cash", C.BOARD / fps, 0.292, 1.0, -20.87, -0.17, 0.799, sync=0.36, hp=109, send=-9.1)
    sweep(C.BOARD / fps + 0.18, 2, -0.25, -27.0, 0.731)
    lever(C.EXAMPLE / fps, -0.15, -23.92, 0.876)
    cross((C.EXAMPLE + 69.146) / fps, -0.40, -29.35, 1.021)
    cross((C.EXAMPLE + 70) / fps, 0.4, -29.33, 0.83)
    add(
        "pilot",
        "knock",
        (C.EXAMPLE + 81) / fps,
        7.197,
        7.831,
        -24.62,
        0.03,
        1.29,
        sync=7.2815,
        hp=380,
        send=-7.8,
    )
    for index, time in enumerate(C.BULBS):
        pan = [-0.39, 0.0, 0.39][index]
        lever(time / fps, pan, -25.211, 0.774 + index * 0.033)
        if index:
            for j in range(4 if index == 1 else 11):
                add(
                    "lamps",
                    "cash",
                    time / fps + 0.124 + 0.053 * j,
                    0.307,
                    0.503,
                    (-34.36 + j * 0.43 if index > 1 else -31.0),
                    pan + 0.05 * np.sin(j),
                    1.536 + 0.106 * np.cos(j),
                    sync=0.36,
                    hp=420,
                    lp=5359,
                    send=-11.0,
                )
        if index == 2:
            sweep(time / fps + 0.55, 2, (-0.18, 0.42), -21.75, 0.754)
            add(
                "pilot",
                "knock",
                time / fps + 0.70,
                7.197,
                7.831,
                -22.42,
                0.31,
                1.1,
                sync=7.2815,
                hp=390,
                send=-7.0,
            )
    lever(C.DARK_LAMPS / fps, -0.27, -24.2, 0.638)
    lever((C.DARK_LAMPS + 9) / fps, 0.23, -24.7, 0.574)
    sweep(C.IDENTIFY / fps, 0, (0.14, 0.31), -25.39, 0.79)
    add(
        "shutter",
        "shutters",
        C.IDENTIFY / fps + 0.24,
        27.91,
        28.597,
        -23.56,
        0.23,
        0.887,
        sync=28.213,
        send=-10,
    )
    sweep(C.FEED / fps, 2, 0.24, -28.0, 1.453)
    lever(C.FEED / fps, -0.18, -26.6, 1.316)
    lever(C.PREDICT / fps, -0.21, -27.21, 1.401)
    lever(C.GATE / fps, 0.21, -28.31, 1.409)
    # The camera takes 10 ms steps and receives the frame from 20 ms earlier.
    hit(C.TOUCH / fps, -0.26, 1, -25.38, 0.741)
    cross(C.PASS / fps, 0.156, -29.0, 1.113)
    # Original score used on the final sweep only.
    add(
        "resolution",
        "borrow",
        C.END / fps - 5.89,
        9.82,
        24.0,
        -14.85,
        send=None,
        fadein=3.95,
        fadeout=0.228,
        hp=36,
        auto=[(65.72, -13.3), (70.87, -7.66), (71.998, 0.02), (74.11, 0.0), (78.5, -1.15), (80, -0.8)],
    )
    add(
        "train",
        "nighttrain",
        C.END / fps - 2.32,
        1.0,
        12.0,
        -25.0,
        (0.213, -0.207),
        0.976,
        send=None,
        fadein=2.56,
        fadeout=0.89,
        hp=52,
        lp=1276,
    )
    sweep(C.END / fps, 0, (-0.3, 0.195), -21.8, 1.054)
    j = 0
    for e in game["events"]:
        at = C.END / fps + (e["time"] - 0.0075)
        if at > end:
            break
        if e["kind"] == "hit":
            pan = (-1 if not e["side"] else 1) * (0.39 - 0.23 * j / 17.0)
            hit(at, pan, j, -12.12 - 1.5 * cos(0.95 * j), 0.984 if not e["side"] else 0.857)
            j += 1
        elif e["kind"] == "wind":
            cross(at, 0.161, -32.2, 1.639)
    if j != 18:
        raise RuntimeError("Last volley changed")
    if not fx.STEMS:
        return entries, None
    channels = sum(fx.bands.values()) + fx.room_return()
    out = y + channels
    return entries, fx.fade(out, 0.017, 0.21)


def split():
    from cinema.paired import timing

    def film(i, time):
        a, x, k = timing[i]
        b, y, _ = timing[i + 1]
        return (a + (time - x) * (b - a) / (y - x)) / 24

    h = film(0, 0.424)
    add(
        "room",
        "viaduct",
        0,
        0.031,
        6.95,
        -40,
        0.13,
        1.017,
        fadein=0.28,
        hp=74,
        lp=3406,
        send=None,
        fadeout=1.41,
    )
    add(
        "room",
        "viaduct",
        0,
        0.053,
        7.11,
        -32,
        -0.16,
        0.652,
        fadein=0.24,
        hp=94,
        lp=2970,
        send=-12.0,
        fadeout=1.3,
        auto=[(0, -1.2), (3.0, -5.6), (4.81, -14), (6.93, -15), (7.5, -7)],
    )
    add("room", "rain", -0.02, 33.377, 50.3, -29.5, 0.1, 1.0, hp=257, lp=4331, fadein=0.721, fadeout=1.1)
    add("gust", "plume", h - 0.037, 3.909, 4.138, -26, 0.069, 0.519, sync=3.937, hp=321, send=-9.0)
    add("gust", "plume", h, 4.17, 4.64, -23.5, (0.27, -0.282), 0.44, sync=4.218, hp=246, send=-7.8)
    add("gust", "plume", h + 0.08, 7.867, 9.667, -29, (0.36, -0.37), 0.847, sync=8.427, hp=202, lp=3077)
    add("motor", "celluloid", 2.91, 14.571, 15.251, -32, -0.45, 0.635, hp=174, lp=4507, send=-12.0)
    add("motor", "celluloid", 3.22, 18.255, 18.959, -31.5, 0.48, 0.566, hp=157, lp=5101, send=-12.0)
    add("motor", "elbow", 3.1, 11.297, 12.647, -40, 0.48, 0.968, hp=133, lp=3207, send=-12.0)
    h = film(3, 0.598)
    add("hit", "celluloid", h, 7.635, 7.991, -18.4, 0.566, 0.762, sync=7.6826, hp=136, send=-9.0)
    add(
        "hit",
        "knock",
        h + 0.0015,
        3.66,
        4.041,
        -27.4,
        -0.589,
        0.628,
        sync=3.695,
        hp=122,
        lp=3737,
        send=-8.0,
    )
    add("hit", "hopper", h, 13.28, 13.588, -20.0, -0.544, 0.942, sync=13.387, hp=162, send=-9.0)
    add("hit", "hopper", h + 0.0012, 1.186, 1.619, -19.4, 0.366, 1.3, sync=1.295, hp=82, send=-11.0)
    add("motor", "elbow", h + 0.2, 13.606, 15.241, -42, (-0.18, 0.17), 0.93, send=-12.0)
    add("motor", "celluloid", h + 0.36, 16.392, 16.879, -35, 0.142, 0.591, lp=3960)
    h = film(6, 0.838)
    add("gust", "plume", h, 7.477, 7.891, -25.3, 0.637, 0.612, sync=7.535, hp=336, lp=12336, send=-9.0)
    if not fx.STEMS:
        return [], None
    return [], fx.fade(sum(fx.bands.values()) + fx.room_return(), 0.21, 0.7)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sheet", type=Path)
    p.add_argument("--stems", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument(
        "--split", action="store_true", help="15-second split-screen instead of the explanatory short"
    )
    args = p.parse_args()
    if bool(args.stems) != bool(args.output) or not (args.sheet or args.stems):
        p.error("Use --sheet alone or supply --stems and --output together")
    if args.output and (args.sheet == args.output or args.output.suffix.lower() != ".wav"):
        p.error("Choose a separate WAV file")
    for f in (args.sheet, args.output):
        if not f:
            continue
        if f.exists():
            p.error("Refusing to overwrite an existing file")
        f.parent.mkdir(exist_ok=True, parents=True)
    fx.STEMS = args.stems
    fx.duration = 357 / fps if args.split else end
    if args.stems:
        fx.space = fx.empty()
    speech, out = split() if args.split else study()
    cuts = sorted(fx.placed + speech, key=lambda row: row["at_s"])
    if args.output:
        fx.master(out, args.output, -20.7 if args.split else -17.7)
    if args.sheet:
        args.sheet.write_text(json.dumps(cuts, indent=2, allow_nan=False) + "\n")
        print(
            len(cuts),
            "placements,",
            len(speech),
            "voice edits,",
            len(set(e["take"] for e in cuts)),
            "source takes",
        )


if __name__ == "__main__":
    main()
