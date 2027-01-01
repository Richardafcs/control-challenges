"""余光 • a twelve-second rental in one go.

The lower pair are emissive meshes in the same set, fed from the saved
input arrays before any ray tracing. The panel and countdown are props.
The table and the two eyes are all clocked from one recording of B.
"""

import argparse
import subprocess
import time
from itertools import pairwise
from math import cos, radians, sin
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from cinema import after, air, booth, district, shoot, telltales, weather
from cinema.edit import Shot, edge
from cinema.enamel import bat_stamp, bolt, disk, fit, sign, swallow
from cinema.studio import I, Stage, develop, lens, v

RATE = 50
WIDTH = 1080
HEIGHT = 1440
N = 13 * RATE
START = 46  # shutter centre at 0.930 s
END = 12 * RATE
HALF = 0.005  # 180 degrees
SEED = 1034


def watch():
    a, z, f, centre, aperture = 21, 0.138, 48, 0.289, 44
    theta = radians(a)
    p = (0.978 * sin(theta), -0.115 - 0.978 * cos(theta), z)
    y0 = 413
    return lens(
        p, (0, -0.115, centre), f, aperture, 0.492, offset=(0, 2 * y0 / 1440 - 1)
    )


def origin(cam, d):
    x = I.copy()
    x[:3, :3] = np.array([cam[3:6], cam[6:9], -cam[9:12]]).T
    x[:3, 3] = cam[:3] + cam[9:12] * d
    return x


def write(s, mat, w, h, fn):
    im = Image.new("RGB", (int(w * 4), int(h * 4)), "#121c20")
    d = ImageDraw.Draw(im)
    fn(d)
    return sign(
        s, mat, im, radiance=(0.52, 0.44, 0.30), rough=0.45, metal=0.2, wear=0.5
    )


def console(s, cam):
    # Etch the dimensions in master-picture pixels at the panel plane.
    # The glass stands 12.1 units proud. Under perspective its active
    # image is very slightly larger than exactly 2:1 camera texels.
    d = 0.419
    p = cam[12] * 2 * d / 1080
    y = 413

    def size(w, h):
        return w * p, h * p

    def xyz(x, sy, z=0):
        return (p * (x - 540), p * (y - sy), p * z)

    def rect(x, sy, z, w, h, b, mat, k=0, R=I):
        s.box(xyz(x, sy, z), v(w, h, b) * p, mat, p * k, R, 3)

    def rivet(x, y, z, r=6, m="nickel"):
        bolt(s, xyz(x, y, z), r * p, m, I, 18)

    def plaque(x, y, z, w, h, material):
        s.panel(xyz(x, y, z), size(w, h), material, I)

    with s.group(xform=origin(cam, d)):
        rect(540, 1166, -72, 1280, 640, 50, "steel", 8)
        rect(540, 1156, -41, 1199, 621, 45, "panel", 14)
        rect(540, 838, -21, 1170, 39, 17, "iron", 5)
        rect(540, 834, -10, 1188, 19, 13, "peacock", 6)
        rect(540, 833, -3, 1186, 4, 5, "nickel", 1.8)
        rect(540, 892, -26, 1170, 82, 20, "case", 6)
        rect(540, 892, -12, 792, 70, 20, "iron", 5)
        rect(540, 892, -4, 776, 58, 10, "lever", 4)
        rect(540, 892, 1, 771, 54, 6, "boot", 2)
        for i in range(12):
            x = 540 + (i - 5.5) * 63
            key = f"balance{i}"
            s.coat(
                key,
                "714127",
                glow=(5.0, 2.2, 0.34),
                metal=0.14,
                rough=0.24,
                spec=0.46,
                age=0.64,
            )
            rect(x, 892, 3, 60, 47, 6, "wire", 2)
            rect(x, 892, 6.5, 53, 39, 8, key, 4)
            for j in range(-4, 5):
                rect(x + j * 5.25, 892, 10.3, 0.8, 37, 0.68, key, 0.29)
        for x, tag, content in [(81, "period", "余光"), (999, "unit", "一格一秒")]:
            rect(x, 892, -11, 143, 69, 14, "steel", 5)
            rect(x, 892, -4, 137, 62, 5, "wire", 2)

            def letter(d, content=content):
                fit(d, (16, 12, 458, 163), content, "ming", "#ffd990", space=6)

            plaque(x, 892, -1, 124, 48, write(s, tag, 124, 48, letter))
        for i, x in enumerate((272, 808)):
            key = f"tube{i}"
            s.tex(key, np.zeros((160, 224, 3), "B"))
            s.coat(
                key,
                0,
                glow=(2.15, 1.94, 1.89),
                rough=0.4,
                metal=0,
                tex=key,
                kind=1,
                spec=0,
            )
            rect(x, 1164, -33, 552, 463, 26, "black", 10)
            rect(x, 1156, -21, 536, 444, 17, "peacock", 8)
            rect(x, 1153, -13, 519, 431, 16, "case", 7)
            rect(x, 1181, -8, 496, 371, 15, "wire", 14)
            rect(x, 1181, 0, 480, 352, 12, "steel", 6)
            rect(x, 1181, 7, 470, 341, 10, "boot", 5)
            plaque(x, 1181, 12.1, 448, 320, key)
            for a in (-1, 1):
                for b in (-1, 1):
                    rivet(x + a * 243, 1154 + b * 196, -4, 7)
            rect(x, 973, -2, 430, 55, 12, "wheat", 5)
            rect(x, 973, 3, 424, 50, 4, "wire", 2)

            def label(d, i=i):
                txt = ["正视", "俯视"][i]
                e = ["FRONT", "TOP"][i]
                for side in (-1, 1):
                    for j in range(7):
                        a = 804 + side * (558 + 25 * j)
                        d.rectangle((a - 6, 29, a + 6, 129), fill="#c89855")
                fit(d, (360, 9, 390, 146), txt, "han", "#ffe3b6", space=22)
                fit(d, (812, 33, 425, 100), e, "press", "#d3daca", space=9)

            plaque(x, 973, 5.1, 402, 40, write(s, f"label{i}", 402, 40, label))
        rect(540, 1398, -21, 985, 57, 22, "steel", 4)
        rect(540, 1396, -8, 974, 53, 13, "boot", 4)

        def seal(d):
            c = "#edc581"
            for off in (0, 1):
                swallow(
                    d, 286 + off * 224, 79, 88, ["#9de5ca", "#fb765b"][off], 1 - 2 * off
                )
            disk(d, (398, 66), 18, c)
            fit(d, (632, 5, 794, 140), "双燕球社", "brush", "#fff1c2", space=16)
            d.rectangle((1583, 23, 1590, 124), fill=c)
            fit(d, (1654, 7, 1065, 133), "球手收到的画面", "han", "#fff2d6", space=15)
            d.rectangle((2785, 23, 2792, 124), fill=c)
            fit(d, (2901, 12, 344, 123), "仿真", "han", "#dbcca5", space=12)
            fit(d, (3320, 29, 352, 95), "SIM", "press", "#dbcca5", space=18)

        plaque(540, 1396, 0, 950, 38, write(s, "footage", 950, 38, seal))
        for x in (31, 1049):
            rivet(x, 1395, -16, 8)
        s.light(
            "stick",
            xyz(340, 457, 944),
            "c9ebe9",
            0.033,
            xyz(921, 438, 951),
            0.035,
            reach=0.54,
            shadow=0.75,
        )
        s.light(
            "slot",
            xyz(-50, 812, 230),
            "68b8ed",
            0.0029,
            xyz(-160, 1410, 280),
            0.029,
            reach=0.29,
        )
        s.light(
            "bank",
            xyz(927, 803, 328),
            "ffa550",
            0.0028,
            xyz(1190, 1300, 242),
            0.036,
            reach=0.32,
        )


def load(cam, jobs=2):
    s = Stage(jobs=jobs, production=True)
    booth.body(s)
    booth.install(s)
    after.install(s)
    weather.sky(s)
    telltales.install(s)
    s.styles[s.coats["ball"]][9] = 13
    district.foyer(s)
    for i, k in enumerate("LR"):
        ix = s.tex(k + "varnish", bat_stamp(i))
        s.styles[s.coats[k + "rubber"]][8:10] = ix, 11
    console(s, cam)
    s.build()
    return s


def check(q):
    score = q.record["score"]
    if (score["seed"], score["reason"], q.end, len(q.hits)) != (
        8300406382957,
        "pass",
        11.07,
        25,
    ):
        raise ValueError("Requires the original 24-return B take")
    if q.hits[-1] != (11.07, 1) or q.src["eyes"].shape != (1107, 2, 160, 224, 3):
        raise ValueError("Incomplete recording")
    decide, exposure = q.src["clocks"].T
    for array, expected in [
        (decide, np.arange(1107) * 0.01),
        (exposure, np.maximum(0, decide - 0.02)),
    ]:
        np.testing.assert_allclose(array, expected, atol=1.0e-9, rtol=0)


def intervals(q, frame):
    if frame < START:
        return [(0.0, 0.0, 1.0)]
    if frame >= END:
        return [(q.end, q.end, 1.0)]
    t = (frame - START) / RATE
    a, b = max(0.0, t - HALF), min(q.end, t + HALF)
    # As in the feature, separate exposure segments on either side
    # of each impulse. Air is a force spread over eight integrator steps.
    cuts = [a, *[u - q.dt for u, _ in q.hits if a < u - q.dt < b], b]
    return [(l, r, (r - l) / (b - a)) for l, r in pairwise(cuts)]


def mist(q, start, end):
    """Backlight the near jet as the cloud disperses.

    Seen from this fixed angle the dense core of that jet is between the
    lens and the ball. Let the airborne flecks pick up the light farther
    along the jet. This changes only the light from the decorative spray.
    """
    for _, time, dv in air.active(q, start, end):
        age = 0.5 * (start + end) - time
        if dv[1] > 0 and end > time and age < 0.042:
            return 0.083 + (0.91 - 0.083) * edge(age, 0.018, 0.024)
    return 0.91


def subframe(s, cam, q, frame, a, b, spp, quality):
    clock = (frame + 0.5) / RATE
    sh = Shot("booth", 1, "room", "b", a, b, 0)
    s.reset()
    params = shoot.case(s, sh, 0.5, 0.0, 1.0, "play", q)
    # During startup only the parked arms are visible. End on the exact
    # final sample. Do not integrate an unrecorded flight after that hit.
    if frame < START:
        q.place(s, 0.0, ball=False)
        s.power("atball", 0)
    charge = 0.035 + 0.965 * edge(clock, 0.096, 0.74)
    cut = 1.0 - edge(clock, 12.033, 0.36)
    for name, j in s.practicals.items():
        if name not in ("stick", "slot", "bank"):
            s.lamps[j, 6:9] *= charge * cut
    for name in (
        "dream",
        "cold",
        "juice",
        "gatetube",
        "pilot",
        "Lrim",
        "Rrim",
        "Lpilot",
        "Rpilot",
        "ball",
    ):
        if name in s.coats:
            s.paints[s.coats[name], 3:6] *= charge * cut
    # Only centre samples reach the monitor phosphors, including on
    # split shutters. At 50 fps we present alternate 100 Hz commands.
    persistence = 1.0 - edge(clock, 12.035, 0.15)
    if frame < START:
        feeds = np.zeros((2, 160, 224, 3), np.uint8)
    else:
        feeds = q.read(min(q.end, (frame - START) / RATE))
    for j, pixels in enumerate(feeds):
        key = "tube" + str(j)
        s.tex(key, pixels)
        s.lit(key, persistence)
    for j in range(12):
        on = edge(clock, 0.055 + 0.033 * j, 0.11)
        off = edge(clock, 12.0 - j - 0.03, 0.06)
        s.lit(f"balance{j}", 0.003 + 0.54 * on * (1.0 - off))
    # Keep the sampling pattern anchored to the static glazing. Bodies
    # and the ball still move through the entire physical shutter.
    img, _ = s.expose(cam, WIDTH, HEIGHT, spp, quality, seq=SEED)
    if quality >= 2:
        img = shoot.polish(img, 0.902)
        img = weather.volume(s, img, cam, weather.indoor_lights("play"))
    if START <= frame < END:
        img = air.vapour(s, img, cam, q, a, b, mist(q, a, b))
    return img, params


def render(s, cam, q, i, spp=8, quality=3):
    picture = 0.0
    for a, b, w in intervals(q, i):
        image, params = subframe(s, cam, q, i, a, b, spp, quality)
        picture += image * w
    rgb = develop(picture, **params, grain=0.0034, seed=800 + i)
    if i >= END:
        # Fade the held glass, not time in the simulator.
        rgb = np.rint(rgb * (1.0 - edge((i + 0.5) / RATE, 12.33, 0.656))).astype(
            "uint8"
        )
    return rgb


def conform(folder, path, audio):
    for i in range(N):
        with Image.open(folder / f"{i:04}.png") as im:
            if im.size != (WIDTH, HEIGHT):
                raise ValueError(i)
            im.verify()
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-xerror",
        "-loglevel",
        "error",
        "-n",
        "-framerate",
        str(RATE),
        "-start_number",
        "0",
        "-i",
        str(folder / "%04d.png"),
        "-i",
        str(audio),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-t",
        str(N / RATE),
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "14",
        "-g",
        "100",
        "-threads",
        "4",
    ]
    if audio.suffix.lower() == ".mp4":
        cmd += ["-c:a", "copy"]
    else:
        cmd += ["-c:a", "aac", "-b:a", "256k", "-ar", "48000"]
    cmd += [
        "-metadata",
        "title=余光  |  Twelve Seconds  •  Robot Shift",
        "-movflags",
        "+faststart",
        str(path),
    ]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--frames", type=int, nargs="+")
    ap.add_argument(
        "--conform", type=Path, help="Encode existing PNGs instead of rendering"
    )
    ap.add_argument("--audio", type=Path, default=Path("media/twelve.mp4"))
    args = ap.parse_args()
    if args.conform:
        conform(args.folder, args.conform, args.audio)
        return
    cv2.setNumThreads(1)
    q = shoot.roll("b")
    check(q)
    camera = watch()
    cam = np.stack([camera, camera])
    s = load(camera, args.jobs)
    start = time.monotonic()
    count = 0
    for i in args.frames or range(N):
        if not 0 <= i < N:
            raise ValueError(i)
        out = args.folder / f"{i:04}.png"
        if out.exists():
            with Image.open(out) as im:
                if im.size != (WIDTH, HEIGHT):
                    raise ValueError(out)
                im.verify()
            continue
        t = time.monotonic()
        image = render(s, cam, q, i)
        shoot.store_frame(out, image, "png")
        count += 1
        print(
            out,
            f"{time.monotonic() - t:.2f}s / mean {(time.monotonic() - start) / count:.2f}s",
            flush=True,
        )


if __name__ == "__main__":
    main()
