"""A stationary ear inside the club. Effects only, no dialogue or score.

Print the cue sheet with no arguments. The release includes the mixed track
in the MP4. Re-recording from individual effects needs the original takes.
"""

import argparse
import json
from math import cos, log10, sin
from pathlib import Path

import numpy as np

from . import soundedit as room
from .shoot import roll

add = room.add


def score(q):
    # As the last two lamps go out, let the air and motor gear fall
    # away. Leave one last strong hit and let the room give it back.
    # The case admits a little light and rain even with the power off.
    add(
        "street",
        "rain",
        -0.42,
        33.681,
        47.981,
        -23.18,
        0.07,
        1.0,
        hp=99,
        lp=5707,
        send=None,
        fadeout=0.26,
        auto=[(0, -1), (0.81, -2), (1.55, -3), (8.89, -4), (11.79, -2), (12.33, 0)],
    )
    add(
        "mains",
        "transformer",
        0.009,
        7.88,
        19.78,
        -26.73,
        -0.07,
        0.972,
        hp=58,
        lp=1903,
        send=-15.6,
        fadein=0.225,
        fadeout=0.18,
        auto=[
            (0.24, -2),
            (0.8, 0),
            (1.39, -5),
            (9.2, -4),
            (11.4, -1),
            (11.85, -20),
            (12.23, -20),
        ],
    )
    add(
        "coin",
        "cash",
        0.098,
        15.52,
        16.183,
        -13.8,
        0.22,
        0.761,
        sync=15.579,
        hp=89,
        send=-8.95,
    )
    add(
        "coin",
        "cash",
        0.244,
        16.31,
        17.537,
        -18.7,
        -0.14,
        1.038,
        sync=16.36,
        send=-9.48,
    )
    add(
        "mains",
        "shutters",
        0.525,
        27.924,
        28.58,
        -23.8,
        0.05,
        0.91,
        sync=28.213,
        hp=58,
        lp=5402,
        send=-10.85,
    )
    add(
        "mains",
        "plume",
        0.201,
        26.256,
        27.893,
        -29.91,
        (-0.11, 0.18),
        1.355,
        hp=169,
        lp=5904,
        fadeout=0.225,
    )
    add(
        "mains",
        "knock",
        0.914,
        18.117,
        18.593,
        -20.73,
        0.03,
        1.068,
        sync=18.206,
        send=-10.5,
    )
    for j, (when, side) in enumerate(q.hits):
        mark = 0.930 + when
        # Different slate marks for the two playing surfaces. Pan follows
        # the screen position, including small variations within each lane.
        pos = q.ball(when)
        pan = min(0.49, max(-0.49, 2.02 * pos[0]))
        if side:
            taps = [(7.635, 7.6826, 7.987), (9.732, 9.7753, 10.142)]
            pickup = [8.11, 9.724, 11.755, 13.385, 16.007]
        else:
            taps = [(1.573, 1.593, 1.926), (3.273, 3.3058, 3.641), (5.126, 5.16, 5.476)]
            pickup = [0.16, 1.294, 2.49, 5.004, 6.392]
        start, sync, end = taps[(j // 2) % len(taps)]
        impulse = next(
            e["impulse"] for e in q.events if e["kind"] == "hit" and e["index"] == j + 1
        )
        strength = 7.41 * log10(impulse / 0.012)
        peak = (
            -11.32
            + strength
            + (0.49 if side else 0.0)
            + 0.83 * cos(j * 1.54)
            - 0.39 * sin(j * 0.41)
        )
        last = j == len(q.hits) - 1
        if last:
            peak = -9.66
        k = (0.84 if side else 1.073) * (1 + 0.033 * sin(j * 1.893 + 0.153))
        add(
            "skin",
            "celluloid",
            mark,
            start,
            end,
            peak,
            pan,
            k,
            sync=sync,
            hp=138,
            lp=13070,
            send=-6.84 if last else -12.5,
            width=0.36,
        )
        pick = pickup[(j // 2 + 2) % 5]
        add(
            "shell",
            "hopper",
            mark + 0.0008,
            pick - 0.041,
            pick + 0.271,
            peak - 8.23,
            pan,
            1.14 if not side else 0.82,
            sync=pick,
            hp=103,
            lp=6090,
            send=-9.83,
            width=0.54,
        )
        add(
            "rubber",
            "celluloid",
            mark + 0.0013,
            5.132 if side else 9.66,
            5.481 if side else 10.053,
            peak - 9.89,
            pan,
            k * (0.784 if side else 1.117),
            sync=5.16 if side else 9.7753,
            hp=167,
            lp=5670,
            send=-11.5,
            width=0.64,
        )
        w, e = [(14.483, 15.194), (11.34, 12.092), (9.34, 10.148)][j % 3]
        add(
            "motor",
            "elbow",
            mark - 0.042,
            w,
            e,
            -47.92 + 2.9 * cos(j * 2.37),
            pan * 0.89,
            1.368 + 0.23 * cos(j),
            sync=e - 0.04,
            hp=148,
            lp=1914,
            send=-13.0,
            auto=[(10.55, 0), (11.87, -13)],
            fadein=0.077,
            fadeout=0.068,
        )
        # A soft, differentiated tooth train behind each swing.
        w = 26.471 + 0.107 * cos(j * 1.654)
        add(
            "gears",
            "plume",
            mark - 0.183,
            w,
            w + 0.332,
            -38.18 + 1.61 * sin(j * 1.21),
            pan * 0.65,
            1.4 + 0.21 * sin(j * 1.869),
            hp=240,
            lp=3380,
            auto=[(9.62, 0), (11.65, -15)],
            send=-10.4,
            fadein=0.065,
            fadeout=0.077,
            flip=bool(side),
        )
    for j, (when, dv) in enumerate(q.gusts):
        p = 0.17 if dv[1] < 0 else -0.17
        h = 0.93 + when
        add(
            "air",
            "plume",
            h,
            1.086,
            1.395,
            -37.36 + 2.13 * cos(j),
            p,
            1.753 + 0.332 * cos(j * 1.41),
            sync=1.133,
            auto=[(10.61, 0), (11.51, -9)],
            hp=547,
            lp=6503,
            send=-11.0,
        )
    add(
        "mains",
        "shutters",
        12.17,
        24.481,
        25.245,
        -16.9,
        0.03,
        0.83,
        sync=24.912,
        lp=5280,
        send=-8.77,
    )
    add(
        "mains",
        "knock",
        12.219,
        3.66,
        4.057,
        -21.33,
        -0.104,
        0.731,
        sync=3.695,
        hp=64,
        lp=1948,
        send=-10.72,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stems", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if bool(args.stems) != bool(args.out):
        ap.error("Supply both --stems and --out, or neither")
    if args.out and args.out.exists():
        raise FileExistsError(args.out)
    room.STEMS = args.stems
    room.duration = 13.0
    room.space = room.empty()
    score(roll("b"))
    if not args.out:
        print(json.dumps(room.placed, indent=2))
        return
    mix = room.fade(sum(room.bands.values()) + 1.68 * room.room_return(), 0.035, 0.303)
    # Round just the fastest transients. Keep stereo gain linked, even
    # on a largely single-sided hit. The room noise stays almost linear.
    crest = np.max(np.abs(mix), axis=1, keepdims=True) / room.d(-18.38)
    mix /= np.sqrt(1.0 + crest**2)
    room.master(mix, args.out, target=-16.88)


if __name__ == "__main__":
    main()
