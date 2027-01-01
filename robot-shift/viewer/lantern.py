"""Photograph the locked shop for the fictional encore, with fixed geometry.

Use the same environment and completed motion records as cinema.shoot.
The two lamps light the arms at rest. No new action is simulated.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np

from cinema import shoot, weather
from cinema.finish import polish
from cinema.studio import develop, lens

from .knock import VIEWS


def arrange(s, light):
    s.reset()
    sh = shoot.SHOTS["title"]
    j = sh.offset + 18.5
    shoot.case(s, sh, j, j, j, "dark", None)
    settings, _ = shoot.street(s, sh, j, j, j, None, False)
    s.power("canopy", 0.59, "5a858a")
    s.power("shopMercury", 0.047, "fc7a3c")
    s.lit("openTom", 0.136, "98eeef")
    s.lit("makers", 0.19)
    s.lit("gatetube", 0.001)
    # Move a bounce light just outside the grille. This is the only light
    # that responds to the viewer on this side of the shutter.
    p = s.lamps[s.practicals["signBack"]]
    p[:6] = -0.124, -1.212, 0.108, 0.109, -1.213, 0.14
    p[9:12] = 0.063, 0.455, 0.38
    s.power("signBack", 0.042 if light == "tap" else 0.00182, "ffad5d")
    for i, side in enumerate("LR"):
        active = light == side
        colour = ("28feea", "ff5820")[i]
        s.lit(side + "rim", 1.812 if active else 0.065, colour)
        s.lit(side + "pilot", 0.784 if active else 0.018, colour)
        s.lit("strike" + side, 4.35 if active else 0.062, colour)
        key = ("rim1", "rim2")[i]
        p = s.lamps[s.practicals[key]]
        x = (-0.182, 0.182)[i]
        p[:6] = x - 0.061, -0.269, 0.074, x + 0.061, -0.269, 0.077
        p[9:12] = 0.031, 0.56, 0.38
        s.power(key, 0.077 if active else 0.00077, colour)
    settings.update(vign=0.465, exposure=0.953, sat=1.061, glow=1.391, streaks=0.016)
    return settings


def photograph(stage, light):
    cam = lens((0.025, -1.69, 0.055), (0, -0.028, 0.153), 54.0, 6.6)
    settings = arrange(stage, light)
    linear, _ = stage.expose(np.stack([cam, cam]), 1536, 686, 16, 3, seq=6463)
    picture = polish(linear, 0.876)
    picture = weather.volume(stage, picture, cam, weather.indoor_lights("dark"))
    return develop(picture, **settings, grain=0.0043, seed=45671)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    s = shoot.ready("road", threads=args.threads, production=True)
    args.folder.mkdir(exist_ok=True, parents=True)
    for key in VIEWS:
        path = args.folder / (key + ".jpg")
        if path.exists():
            raise FileExistsError(path)
        rgb = photograph(s, key)
        params = [
            cv2.IMWRITE_JPEG_QUALITY,
            96,
            cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
            cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444,
        ]
        if not cv2.imwrite(str(path), rgb[:, :, ::-1], params):
            raise OSError(path)
        print(path, flush=True)
