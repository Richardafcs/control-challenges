"""The explanatory split-screen short, using the same capture as the feature.

Left: transfer of the other wind direction's commands. Right: feedback.
Both use the same camera transform, shutter and lighting. The virtual clock
holds at the start of the impulse step, then again at the logged end time
of the left run. Its final exposure is reused without extrapolation.
"""

import argparse
from functools import lru_cache
import time
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw
from .enamel import fit
from .shoot import WORK, ready, store_frame, roll, air, weather, booth, polish, develop
from .studio import lens
from .optics import arc, blend
from .edit import smooth, clip


def eye(t, i):
    if i == 0:
        return lens((0.405, -0.139, 0.342), (0.0, -0.096, 0.318), 55, 8.5, focus=(0, -0.1, 0.315))
    if i in (1, 2):
        a = clip((t - 0.483) / 0.113) if i == 1 else clip((0.677 - t) / 0.081)
        k = smooth(a)
        p = arc((0.128, -0.081, 0.164), (0.071, -0.076, 0.168), (-0.067, -0.074, 0.256), k)
        from scipy.interpolate import PchipInterpolator

        ts = np.r_[np.linspace(0.483, 0.596, 13), np.linspace(0.6041, 0.677, 10), 0.698, 0.721]
        th = PchipInterpolator(
            ts,
            [
                0.109,
                0.086,
                0.061,
                0.03,
                -0.01,
                -0.069,
                -0.152,
                -0.268,
                -0.423,
                -0.605,
                -0.782,
                -0.888,
                -0.906,
                -0.848,
                -0.687,
                -0.45,
                -0.236,
                -0.08,
                0.025,
                0.092,
                0.136,
                0.167,
                0.195,
                0.344,
                0.552,
            ],
        )(t)
        f = PchipInterpolator(
            ts,
            [
                21,
                21.8,
                22.4,
                22.9,
                23.4,
                23.9,
                24.4,
                25.5,
                27.4,
                30.5,
                34.6,
                37.5,
                38.5,
                37.7,
                36,
                34.1,
                32.8,
                31.5,
                30.6,
                29.8,
                28.8,
                28,
                27.3,
                28.0,
                30.0,
            ],
        )(t)
        return lens(
            p,
            p + np.array([-np.cos(th), 0.012, np.sin(th)]),
            float(f),
            13.0,
            focus=np.interp(
                t, [0.483, 0.575, 0.596, 0.63, 0.677, 0.721], [0.249, 0.182, 0.171, 0.22, 0.274, 0.242]
            ),
        )
    if i == 3:
        k = clip((t - 0.721) / 0.085)
        p = blend((0.327, -0.095, 0.356), (0.314, -0.102, 0.389), k)
        a = blend((0, -0.112, 0.357), (0, -0.106, 0.394), k)
        return lens(p, a, 47, 13, focus=(0, -0.101, a[2]))


def view(s, q, t, i, w=382, h=268, spp=1, step=0.002, seed=9):
    c = eye(t, i)
    r = min(q.end, t)
    r0 = min(q.end, t - 0.21 * step)
    r1 = min(q.end, t + 0.21 * step)
    s.reset()
    q.place(s, r0, r1)
    booth.relight(s, "work")
    booth.ball_light(s, q, r)
    air.illuminate(s, q, r0, r1)
    s.power("key", 0.104, "fff7da")
    if i == 0:
        s.power("blue", 0.013)
        s.power("rail", 0.027)
        s.power("key", 0.34)
    weather.ambient(s, 0.02, 0.07)
    raw, dt = s.expose(c, w, h, spp, 2 if spp > 1 else 1, seq=seed)
    pic = polish(raw, 0.817) if spp > 1 else raw
    pic = air.vapour(s, pic, c, q, r0, r1, 1.4)
    return develop(pic, exposure=0.051, glow=1.125, vign=0.22, grain=0.0041, streaks=0.009, seed=seed)


# Time map, measured in film frames and experiment seconds
timing = [
    (0, 0.387, 0),
    (57, 0.483, 1),
    (132, 0.596, 1),
    (167, 0.596, 2),
    (224, 0.721, 3),
    (271, 0.806, 3),
    (299, 0.806, 3),
    (320, 0.867, 3),
    (357, 0.867, 3),
]


def screen(n):
    for j, ((i, t, k), (b, y, _)) in enumerate(zip(timing, timing[1:])):
        if i <= n < b:
            return round(t + (n - i) / (b - i) * (y - t), 7), k
    raise IndexError(n)


def keyname(n, p):
    t, k = screen(n)
    if p == 0:
        t = min(0.806, t)
    if t < 0.45:
        p = 0
    return WORK / "paired" / f"{p}-{k}-{t:.7f}.png"


def make(w=606, h=424, spp=3):
    s = ready("room", printed=False)
    q = [roll("tape"), roll("b")]
    total = 0
    start = time.perf_counter()
    for n in range(timing[-1][0]):
        t, k = screen(n)
        for m in (0, 1):
            dest = keyname(n, m)
            if dest.exists():
                continue
            img = view(s, q[m], t, k, w, h, spp, 0.0017, seed=511 + n)
            store_frame(dest, img, "png")
            total += 1
            if total % 24 == 0:
                print(
                    n, round(t, 4), total, "frames", round(time.perf_counter() - start, 1), "s", flush=True
                )
    print("All done", total, round(time.perf_counter() - start, 1), "s", flush=True)


@lru_cache(24)
def art(j, mark):
    a = Image.new("RGB", (1280, 720), "#081318")
    d = ImageDraw.Draw(a)
    off = "#fff3da"
    l = "#f3b965"
    r = "#68e5d4"
    for i, x in enumerate((29, 645)):
        c = r if i else l
        d.rounded_rectangle((x + 4, 44, x + 15, 86), 5, fill=c)
        fit(d, (x + 34, 42, 574, 45), ["照搬上一局的动作", "看着球，随时调整"][i], "han", off, align=0)
    captions = [
        "同一颗来球，遇到同一阵风。",
        "看青色的球拍。右边那块往左挪了。",
        "两边都接住了。左边靠近拍边，右边靠近拍心。",
        "右边还改了拍面倾角。看球往哪儿飞。",
        "再看这两颗球，哪颗能过窗？",
        "左边停在窗前。",
        "右边过窗了，这一局连续回击了 24 次。",
    ]
    fit(d, (58, 590, 1164, 43), captions[j], "han", off)
    if mark:
        for i, x in enumerate((29, 645)):
            c = r if i else l
            if i and mark < 2:
                continue
            d.rounded_rectangle((x + 20, 145, x + 154, 193), 8, fill="#06191f")
            fit(d, (x + 23, 154, 128, 29), "已过窗" if i else "已停帧", "han", c)
    fit(
        d,
        (245, 663, 790, 23),
        "ROBOT SHIFT    /    双拍穿窗    ·    同机位仿真慢放",
        "thin",
        "#99b4b9",
        space=2,
    )
    return np.array(a)


def build(n, printing=False):
    card = sum(n >= x for x in (56, 123, 177, 230, 271, 312))
    mark = int(n >= 271) + int(n >= 311)
    out = art(card, mark).copy()
    for i, x in enumerate((29, 645)):
        f = keyname(n, i)
        if printing:
            print(n, f)
        im = cv2.imread(str(f))
        if im is None:
            raise ValueError(f)
        part = out[126:550, x : x + 606, :]
        part[:] = im[:, :, ::-1]
        if mark and (not i or mark > 1):
            part[19:68, 20:155] = art(card, mark)[145:194, x + 20 : x + 155]
    return out


def render(out, track, copy=False):
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-s",
        "1280x720",
        "-pix_fmt",
        "rgb24",
        "-r",
        "24",
        "-i",
        "-",
    ]
    if track:
        cmd += ["-i", track, "-map", "0:v:0", "-map", "1:a:0"]
        cmd += ["-c:a", "copy"] if copy else ["-c:a", "aac", "-b:a", "192k"]
    cmd += [
        "-codec:v",
        "libx264",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-vf",
        (
            "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,"
            "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
        ),
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-x264-params",
        "colorprim=bt709:transfer=bt709:colormatrix=bt709",
        "-metadata",
        "title=借光 · 同一球",
        "-metadata",
        "comment=ROBOT SHIFT. Simulated rallies in MuJoCo. Sound effects via Sound.",
        "-crf",
        "14",
        "-preset",
        "slow",
        "-g",
        "24",
        "-movflags",
        "+faststart+write_colr",
        out,
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for n in range(timing[-1][0]):
            proc.stdin.write(build(n).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", help="New path for a 1280 by 720 MP4")
    p.add_argument("--audio", help="Optional 14.875 s mix or original MP4 to supply the audio")
    p.add_argument("--copy-audio", action="store_true", help="Copy the supplied AAC without re-encoding")
    p.add_argument("--spp", type=int, default=3)
    args = p.parse_args()
    if args.spp < 1:
        p.error("Expected positive spp")
    if args.copy_audio and not args.audio:
        p.error("Specify an AAC source with --audio")
    make(spp=args.spp)
    render(args.output, args.audio, args.copy_audio)
