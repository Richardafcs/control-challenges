"""Check 余光 with the simulator, NumPy and FFmpeg. No renderer required.

A replay checks the archived score and the last change of plan. On the
delivered 50 Hz video we look for the physical ball at its projection and
the orange areas (ball AND distractors) from the two delayed 100 Hz inputs.
These are checks of timing, crop and visibility under lighting and lossy
encoding, not claims of bitwise image equality or new performance trials.
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

from rally import run
from rally.scene import Case
from rally.study import Recorded

from .capture import SEED, TRIALS
from .verify import MEDIA, attacks, require, video

N = 650
START = 46
STOP = 600
RATE = 50
SIZE = (1080, 1440)


def repeat():
    shots = []
    centres = []
    changes = []
    previous = None
    missing = []
    events = []

    def sample(t, plant, agent, view, scene):
        nonlocal previous
        k = len(agent.tape) - 1
        require(
            abs(t - k / 100.0) < 1.0e-9
            and abs(view.stamp - max(0.0, t - 0.02)) < 1.0e-9,
            "Sensor clock",
        )
        if previous is not agent.plan:
            previous = agent.plan
            changes.append((k, agent.plan))
        if agent.ball is None:
            missing.append(k)
        if k % 2 == 0:
            shots.append(view.images[..., 0] > 180)
            centres.append(plant.p.copy())

    case = Case(SEED, "stress", True, 24)
    score = run.simulate(case, Recorded, observe=sample, log=events)
    rows = [
        r
        for r in map(json.loads, TRIALS.read_bytes().splitlines())
        if r["control"] == "player" and all(r[k] == v for k, v in vars(case).items())
    ]
    require(rows == [dict(control="player", **score)], "Recorded score")
    require(
        score["completed"] == 24
        and score["seconds"] == 11.07
        and len(shots) == STOP - START,
        "Rally length",
    )
    hits = [e for e in events if e["kind"] == "hit"]
    require(
        len(hits) == 25 and hits[-1]["side"] == 1 and hits[-1]["time"] == 11.07,
        "Final contact",
    )
    # The companion photographs span the three last solver samples.
    # The right still is already after the impulse, not a ball at rest.
    final = hits[-1]
    require(
        final["incoming"][0] > 0 > final["outgoing"][0]
        and final["incoming"][2] < 0 < final["outgoing"][2]
        and -0.00024 < final["gap"] < -0.00022,
        "Direction and contact sample in the final photographs",
    )
    k, strike = changes[-1]
    require(
        k == 1100 and strike.side == 1 and k / 100.0 < strike.time < 11.07,
        "Plan for the right paddle must be set on frame 596",
    )
    require(
        missing[-1] == 1106 and 1100 not in missing and 1104 not in missing,
        "Loss of the ball on the final command",
    )
    require(
        (shots[-1].sum(axis=(1, 2)) == 36).all(),
        "Only the four small orange distractors remain in each image",
    )
    print(
        "Last plan at 11.00 s, ball absent on both inputs at 11.06 s, last hit reported at 11.07 s."
    )
    return np.stack(shots), np.stack(centres), [0.93 + e["time"] for e in hits]


def project(centres):
    # Independent pinhole calculation on the central ray. Full exposures
    # have aperture and motion blur. Decode into a half-size 540x720 image.
    a = np.deg2rad(21.0)
    eye = np.array([0.978 * np.sin(a), -0.115 - 0.978 * np.cos(a), 0.138])
    right = np.array([np.cos(a), np.sin(a), 0])
    look = np.array([0, -0.115, 0.289]) - eye
    look /= np.linalg.norm(look)
    rel = centres - eye
    sc = 270.0 * (48 / 18) / (rel @ look)
    xy = np.array([270.0, 206.5]) + sc[:, None] * np.stack(
        [rel @ right, -rel @ np.cross(right, look)], axis=1
    )
    return np.floor(xy).astype(int)


def phosphors():
    # Back-project the centre of each camera texel on the face of the CRT.
    z = 1.0 / (1.0 - 12.1 * 36 / (48.0 * 1080.0))
    x = np.arange(224) - 111.5
    y = np.arange(160) - 79.5
    xx = np.array([270.0 + (panel * 0.5 - 270.0 + x) * z for panel in (272.0, 808.0)])
    yy = 206.5 + (384.0 + y) * z
    return np.floor(xx).astype(int), np.floor(yy).astype(int)


def compare(im, gold, pos, sampling):
    x, y = sampling
    pair = im[y[None, :, None], x[:, None, :]].astype("i2")
    red = pair[..., 0] - pair[..., 2]
    orange = red > 86
    area = gold.sum((1, 2)) + orange.sum((1, 2))
    overlap = 2.0 * (gold & orange).sum((1, 2)) / area

    u, v = pos
    ball = im[v - 10 : v + 11, u - 10 : u + 11].astype("i2")
    r, g, b = ball.transpose(2, 0, 1)
    warm = (r > 163) & (g - b > 48) & (r - g > 9) & (g > 72)
    return *overlap, int(warm.sum())


def check_frames(path, gold, centres):
    positions = project(centres)
    sample = phosphors()
    checks = []
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "2",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-filter_threads",
        "1",
        "-vf",
        "scale=540:720:flags=area:in_color_matrix=bt709,format=rgb24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        try:
            for i in range(N):
                frame = process.stdout.read(540 * 720 * 3)
                im = np.frombuffer(frame, np.uint8).reshape(720, 540, 3)
                if 30 <= i < STOP and 4 <= i % 50 < 46:
                    count = int(
                        (
                            im[447, 96 + np.rint(np.arange(12) * 31.5).astype(int), 1]
                            > 141
                        ).sum()
                    )
                    require(count == 12 - i // 50, f"Balance on picture {i}")
                if START <= i < STOP:
                    j = i - START
                    checks.append(compare(im, gold[j], positions[j], sample))
            require(process.stdout.read(1) == b"", "Unexpected extra picture")
            require(process.wait() == 0, "Failed to finish decoding")
        except BaseException:
            process.kill()
            raise
    m = np.array(checks)
    for j, (label, threshold) in enumerate(
        [("front", 0.54), ("top", 0.54), ("upper ball", 52)]
    ):
        a = m[:, j]
        print(
            f"{label}: minimum {a.min():.3f} at {a.argmin() + START}, median {np.median(a):.3f}"
        )
        require(a.min() >= threshold, f"Inspect {label} on frame {a.argmin() + START}")
    require(np.mean(m[:, :2]) > 0.70, "Check exposure clock and sensor sampling")
    print("Checked both panels and the playing field on all 554 live pictures.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", type=Path, nargs="?", default=MEDIA / "twelve.mp4")
    ap.add_argument("--simulation-only", action="store_true")
    args = ap.parse_args()
    gold, centres, hits = repeat()
    if args.simulation_only:
        return
    mix = video(args.file, SIZE, N, rate=RATE)
    shift = attacks(mix, hits)
    print("Maximum transient error (ms)", max(map(abs, shift)))
    check_frames(args.file, gold, centres)


if __name__ == "__main__":
    main()
