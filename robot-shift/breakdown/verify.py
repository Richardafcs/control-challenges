"""Check the explanatory short against camera frames and actual trial rows.

Requires the base simulation environment and FFmpeg. No film renderer,
intermediate frame files, stored camera images or audio stems are read.
"""

import argparse
import json
from pathlib import Path
import subprocess
import numpy as np

from cinema.verify import attacks, video, require
from rally import run
from rally.spec import H, GATE_HALF, G, R
from rally.scene import Case, draw
from . import cue as C, vision, take

ROOT = Path(__file__).resolve().parents[1]


def extract(movie, filters):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "2",
        "-ss",
        str(filters[0] / C.FPS),
        "-i",
        str(movie),
        "-vf",
        filters[2],
        "-frames:v",
        str(filters[1]),
        "-fps_mode",
        "passthrough",
        "-an",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    return np.frombuffer(subprocess.check_output(cmd), np.uint8)


def lamps(movie, scale):
    directory = ROOT / "results" / "aim"
    plan = json.loads((directory / "plan.json").read_bytes())
    rows = [json.loads(s) for s in (directory / "trials.jsonl").read_bytes().splitlines()]
    conditions = ("move", "tilt", "both")
    by_seed = dict.fromkeys(plan["seeds"])
    require(len(by_seed) == len(plan["seeds"]) == 256, "Lamp order")
    # Rebuild a set from the singles that actually cleared. Ignore totals.
    lit = {(r["seed"], r["condition"], r["flip"]) for r in rows if r["clear_ms"] is not None}
    points = np.asarray(
        [[all((s, c, f) in lit for f in (True, False)) for s in by_seed] for c in conditions]
    )
    w, h = C.WIDTH // scale, C.HEIGHT // scale
    y = (239 + 32 * (np.arange(256) // 16)) // scale
    x = (110 + 610 * np.arange(3)[:, None] + 32 * (np.arange(256) % 16)) // scale
    for n, i in enumerate([C.COMPARE + 4, C.BULBS[0] + 21, C.BULBS[1] + 21, C.DARK_LAMPS - 8]):
        pixels = extract(movie, (i, 1, "scale=in_color_matrix=bt709,format=rgb24")).reshape(h, w, 3)
        lamps = np.stack([pixels[y + dy, x + dx, 1] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]).mean(0)
        expected = points.copy()
        expected[n:] = False
        require(np.all((lamps < 101) | (lamps > 155)), f"Lamp contrast at {i}")
        require(np.array_equal(expected, lamps > 128), f"A lamp at {i} does not match the results")
    print("Screen readback against 768 wind pairs, in plan order:", points.sum(1).tolist())


def gap(data, meta):
    # The last recorded pose precedes a failed full-step lower bound.
    # Verify the small positive geometric gap depicted in the inset.
    a = data["a_tilt_state"]
    last = a[-1]
    t, x, y, z = last[:4]
    require(t == 0.852 and not meta["a_tilt"]["clear"], "Wrong cutaway instant")
    scene = draw(Case(vision.SEED, "stress", False, 2))
    gy, gz = last[-2:]
    wy, wz = scene.window
    require(x > GATE_HALF and z > gz - wz and abs(y - gy) + R < wy, "Review the measured corner")
    remaining = np.hypot(x - GATE_HALF, z - (gz - wz)) - R
    require(0.00078 < remaining < 0.00080, "Inset no longer depicts a gap")
    # Euler drift through free fall. Only gravity is active at this instant.
    v = (last[1:4] - a[-2, 1:4]) / H
    v[-1] -= G * H
    bound = run.margin(scene, t, x, y, z, *v)
    require(bound <= 0, "Window stop should precede a step without guaranteed clearance")
    angle = np.degrees(np.arccos(np.dot(meta["b_move"]["normal"], meta["b_tilt"]["normal"])))
    require(4.0 < angle < 5.0 and meta["b_move"]["radial"] < meta["b_tilt"]["radial"], "Change of impact")
    require(
        all(
            meta[tag]["clear"] == (tag in ("a_both", "b_both", "b_tilt"))
            for tag in ("b_move", "b_tilt", "a_tilt", "a_both", "b_both")
        ),
        "Cut results changed",
    )
    print(
        f"Before stopping, geometric gap {remaining * 1000:.4f} mm, next-step lower bound {bound * 1000:.4f} mm"
    )


def cameras(movie, scale, readings, plan):
    # Return both panels to native sensor size. Leave the gap between them
    # intact during subsampling. There are only 3 sensor pixels of gutter.
    n = C.END - C.FEED
    dims = [1804 // scale, 640 // scale, 58 // scale, 198 // scale]
    fg = (
        "crop="
        + ":".join(map(str, dims))
        + ":exact=1,scale=451:160:flags=area:in_color_matrix=bt709,format=rgb24"
    )
    panels = extract(movie, (C.FEED, n, fg)).reshape(n, 160, 451, 3)
    times = readings["times"]
    errors = []
    locations = []
    for frame, pair in enumerate(panels, C.FEED):
        tick = C.visit(frame)
        require(abs(times[tick, 0] - times[tick, 1] - 0.020) < 1e-8, "Camera lag")
        for v, at in enumerate([0, 227]):
            image = pair[:, at : at + 224]
            eye = readings["eyes"][tick, v]
            diff = np.abs(image.astype(np.int16) - eye)
            # Before ink is added, compare each view separately, including
            # smaller moving reflections. Allow for compression and 4:2:0.
            if frame < C.PREDICT:
                errors.append(float(diff.mean()))
                require(errors[-1] < 3.5, f"Altered diagram at {frame}/{v}")
            elif frame >= C.GATE + 12:
                u, top, bottom = plan["projections"][v]["aperture"]
                # Search the gold strokes outside the live green sensors.
                for y in (top, bottom):
                    region = image[int(y) - 1 : int(y) + 3, 97:105]
                    require(region[:, :, 0].mean(1).max() > 148, f"No forecast at {frame}/{v}")
            # Find the large orange object in each sensor frame. The
            # centroid and the window cannot be substituted by their targets.
            orange = (eye[:, :, 0] > 207) & (eye[:, :, 1] < 199) & (eye[:, :, 2] < 107)
            if not orange.any():
                continue
            core = orange.copy()
            for axis in (0, 1):
                core &= np.roll(orange, 2, axis=axis) & np.roll(orange, -2, axis=axis)
            if core.sum() < 3:
                continue
            locations.append(float(image[core, 0].mean()))
            require(locations[-1] > 148, f"Missing observed ball at {frame}/{v}")
    require(len(locations) > 0.94 * 2 * n, "Insufficient detected ball samples")
    require(C.visit(C.PREDICT) == plan["command_index"] and C.visit(C.TOUCH) == 62, "Cue drift")
    print(f"{2 * n} camera views. Maximum mean error before annotations {max(errors):.2f}/255.")


def impacts(pcm, events):
    # The last section is a single real-time take. Check the sharp onset
    # near each measured hit against the local music and rain level.
    t0 = C.END / C.FPS - 0.0075
    times = [t0 + e["time"] for e in events if e["kind"] == "hit" and t0 + e["time"] < C.TOTAL / C.FPS]
    require(len(times) == 18, "Monitor the real-time segment")
    mono = pcm.mean(1)
    high = np.abs(np.diff(mono))
    offsets = attacks(pcm, times)
    for t in times:
        i = round(t * 48000)
        attack = high[i - 1056 : i + 1344].max()
        prior = np.sqrt((high[i - 6560 : i - 2500] ** 2).mean())
        ratio = attack / max(prior, 1e-7)
        require(ratio > 6.0, f"Inaudible or displaced beat near {t}")
    print(len(times), "real-time hit cues checked. Peak offsets (ms)", offsets)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--path", default=ROOT / "media/one-shot.mp4", type=Path)
    p.add_argument("--proxy", action="store_true", help="Expect a 960 × 540 working print")
    args = p.parse_args()
    scale = 2 if args.proxy else 1
    C.verify()
    pcm = video(args.path, (C.WIDTH // scale, C.HEIGHT // scale), C.TOTAL)
    lamps(args.path, scale)
    readings = {}
    plan = vision.measure(output=readings)
    require(plan == json.loads(vision.PLAN.read_bytes()), "Plan discrepancy")
    cameras(args.path, scale, readings, plan)
    impacts(pcm, readings["events"])
    gap(*take.build(None))
    from .first_pair import build

    build()


if __name__ == "__main__":
    main()
