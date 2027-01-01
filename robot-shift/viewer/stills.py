"""New fixed-camera photographs of one recorded ball. No temporal sampling.

Each file represents a single physics boundary. Both panels of the
delay viewer use this same set. Controller images are stored separately.
"""

import argparse
import time
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np

from cinema import shoot, weather
from cinema.edit import SHOTS
from cinema.finish import polish
from cinema.studio import develop, lens

WIDTH, HEIGHT = 624, 728
FIRST, LAST, STEP = 500, 660, 2
FRAMES = range(FIRST, LAST + 1, STEP)


def camera():
    return lens(
        (0.117, -0.145, 0.066),
        (-0.131, -0.093, 0.174),
        43.6,
        6.4,
        focus=(-0.165, -0.093, 0.154),
    )


def exposure(stage, track, ms):
    if ms not in FRAMES:
        raise ValueError(ms)
    t = ms / 1000
    # Use the paid game and the original lighting. Do not use the retimed
    # motion-picture shutter. A static clock is exact at the 2 ms boundary.
    original = SHOTS["adapt" if ms <= 627 else "ascend"]
    frame = original.frame(t)
    still = replace(original, name="still", start=t, end=t)
    if abs(original.at(frame) - t) > 1e-9 or still.at(frame) != t:
        raise ValueError("Clock mismatch")
    pose, gate = track.at(t)
    other = track.pose[ms // STEP]
    if not np.allclose(
        pose[:, :3, 3], other[:, :3], atol=1e-12, rtol=0
    ) or not np.allclose(gate, track.gate[ms // STEP], atol=1e-12, rtol=0):
        raise ValueError("Position mismatch")
    stage.reset()
    params = shoot.case(stage, still, frame, frame, frame, "play", track)
    cam = np.stack((camera(), camera()))
    # Fixed sample sequence to keep stationary surfaces quiet when scrubbing.
    img, _ = stage.expose(cam, WIDTH, HEIGHT, 12, 3, seq=4067)
    img = polish(img, 0.892)
    img = weather.volume(stage, img, cam, weather.indoor_lights("play"))
    return develop(img, **params, grain=0.0028, seed=4067)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument(
        "--times", type=int, nargs="+", default=list(FRAMES), choices=FRAMES
    )
    args = ap.parse_args()
    args.folder.mkdir(exist_ok=True, parents=True)
    stage = shoot.ready("room", threads=args.threads, production=True)
    track = shoot.roll("b")
    if track.record["score"]["seed"] != 8300406382957 or track.dt * 1000 != STEP:
        ap.error("Unexpected input")
    for ms in args.times:
        path = args.folder / f"{ms}.webp"
        if path.exists():
            continue
        before = time.perf_counter()
        neg = exposure(stage, track, ms)
        ok, coded = cv2.imencode(
            ".webp", neg[:, :, ::-1], [cv2.IMWRITE_WEBP_QUALITY, 94]
        )
        if not ok:
            raise OSError(path)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(coded.tobytes())
        tmp.replace(path)
        print(
            ms, path.stat().st_size, round(time.perf_counter() - before, 2), flush=True
        )


if __name__ == "__main__":
    main()
