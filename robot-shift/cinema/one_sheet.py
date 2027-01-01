"""Borrowed Light. Photograph a title on the reader beside the curved glass.

This is a separate publicity still. The live film uses this screen for the
unaltered front camera image, never the artwork used here.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .shoot import ready, roll, telltales, booth, after, iris, weather, set_play, store_frame
from .studio import lens, point, develop
from .finish import polish
from .enamel import fit


def invitation(s):
    # The left reader has a 90.3 mm by 64.5 mm active area.
    paper = Image.new("RGB", (1400, 1000), "#071216")
    d = ImageDraw.Draw(paper)
    warm, red = "#ffd597", "#ff3918"
    x = 933
    fit(d, (x - 496, 203, 525, 503), "借", "brush", warm)
    fit(d, (x - 66, 288, 479, 502), "光", "brush", warm)
    d.rounded_rectangle((x + 340, 244, x + 445, 393), 11, fill="#c02010", outline=red, width=5)
    fit(d, (x + 349, 253, 87, 62), "双", "ming", warm)
    fit(d, (x + 349, 323, 87, 62), "燕", "ming", warm)
    fit(d, (x - 498, 834, 960, 63), "BORROWED LIGHT", "press", "#ffd69c", space=12)
    fit(d, (x - 493, 97, 959, 41), "ROBOT SHIFT", "num", "#a8eadc", space=22)
    phosphor = Image.new("RGB", paper.size, "#071216")
    phosphor.paste(paper.resize((1232, 880), Image.Resampling.LANCZOS), (108, 61))
    m = np.arange(paper.height, dtype="f")[:, None, None] + 0.5
    im = np.array(phosphor, dtype="f") * (1.0 - 0.21 * (0.5 + 0.5 * np.cos(m * np.pi * 2 / 9.6)))
    s.tex("raster0", np.uint8(im))
    s.lit("raster0", 0.84)
    s.lit("encoder0", 0.012)
    s.lit("temporal0", 0.011)
    # Blanking plates over the technical specifications for the publicity shot.
    s.tex("temporal0", Image.new("RGB", (32, 8), "#141c21"))
    s.tex("encoder0", Image.new("RGB", (32, 8), "#182325"))


def photograph(width, samples):
    height = 2 * round(width * 804 / 1920 / 2)
    s = ready("eye", production=True)
    q, t = roll("b"), 0.448
    q.place(s, t, t)
    telltales.animate(s, q, t, t)
    booth.relight(s, "play")
    after.hush(s)
    iris.opening(s, 1.0, rent=11.07 - t)
    iris.feed(s, q, t, 0.0)
    set_play(s, 5.0, 11.07 - t)
    invitation(s)
    for name, level in (("alley", 0), ("rail", 0.148), ("fill", 0.048), ("subjekt", 0.61), ("bluek", 1.42)):
        s.power(name, level)
    s.lit("blink", 0.584)
    s.lit("ringprint", 0.893)
    s.lit("ball", 3.02)
    s.paints[s.coats["lensblue"], :3] *= 1.62
    weather.ambient(s, 0.052, 0.186)
    c = lens(
        point(iris.FRONT, (-0.026, 0.011, 0.346)),
        point(iris.FRONT, (0, 0, 0.020)),
        54,
        39,
        bank=-0.026,
        offset=(-0.551, 0.0),
    )
    img, _ = s.expose(c, width, height, samples, 3, seq=2791)
    return develop(
        polish(img, 0.82), exposure=0.352, glow=1.18, streaks=0.043, sat=1.118, vign=0.26, grain=0.0056
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination", type=Path, help="Poster (.jpg or .png)")
    p.add_argument("--width", type=int, default=2560)
    p.add_argument("--spp", type=int, choices=range(4, 17), default=16)
    args = p.parse_args()
    ext = args.destination.suffix.lower().lstrip(".")
    if ext not in ("jpg", "png") or args.width < 32:
        p.error("Specify a JPEG (.jpg) or PNG (.png) and positive rendering options")
    store_frame(args.destination, photograph(args.width, args.spp), ext)
