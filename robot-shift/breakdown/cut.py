"""The making of a single return. 1920 × 1080. One common clock for each pair."""

import argparse
from functools import lru_cache
from pathlib import Path
import subprocess
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw
from cinema import shoot
from cinema.edit import SHOTS, edge
from . import paper, cue as C, record, start, arena, example
from .paper import photo, MILK, BLUE, NW, NH, W, H
from .prism import ROOT


@lru_cache(32)
def panel(src):
    if not src.is_file():
        raise FileNotFoundError(src)
    with Image.open(src) as img:
        if img.size == (NW, NH):
            return img.convert("RGB")
        return img.resize((NW, NH), Image.Resampling.LANCZOS)


def full_frame(i, movie, tag, txt):
    pic = paper.paper().copy()
    d = ImageDraw.Draw(pic)
    img = movie.resize((W, 804), Image.Resampling.LANCZOS)
    pic.paste(img, (0, 105))
    paper.label(d, 74, 36, 645, 38, "双燕球社   /   这一拍", "ming", MILK, 0, 5)
    paper.label(d, 766, 37, 1080, 36, tag, "han", BLUE, 1, 3)
    paper.label(d, 56, 961, 1808, 60, txt, "han", MILK, space=2)
    return pic


class Timeline:
    def __init__(self, folder, movie, bridge, ext="png", graded=False):
        self.folder = folder
        self.feature = movie
        self.bridge = bridge
        self.fmt = ext
        self.graded = graded
        C.verify()

    def photo_at(self, key, name, j):
        return panel(record.dest(self.folder, key, name, j))

    def example_at(self, name, j):
        key = example.loc(self.bridge, name, j)
        with Image.open(key) as im:
            return im.convert("RGB")

    def movie(self, sh, k):
        folder = self.bridge if sh in (start.FIRST, arena.CUE) else self.feature
        i = k + sh.offset
        if i >= sh.stop or k < 0:
            raise ValueError(sh.name)
        src = shoot.picture_path(folder, sh, i, self.fmt)
        if not src.exists():
            raise FileNotFoundError(src)
        img = cv2.imread(str(src))[:, :, ::-1]
        if sh == arena.CUE:
            from cinema.optical import process

            img = process(img, sh, i, arena.entry)
        elif not self.graded and sh.name in ("gust", "same", "dance"):
            from cinema.optical import process

            img = process(img, sh, i)
        return photo(img)

    def frame(self, i):
        if not 0 <= i < C.TOTAL:
            raise IndexError(i)
        if i < C.QUIZ:
            if i < 58:
                sh, j = arena.CUE, i
            else:
                sh, j = SHOTS["same"], i - 58
            return full_frame(i, self.movie(sh, j), "双拍穿窗   ·   仿真慢放", C.line(i))
        if i < C.WIND:
            return paper.first(i, self.photo_at)
        if i < C.REVERSE:
            return paper.reverse_wind(i, self.movie(SHOTS["gust"], i - C.WIND + 4), self.photo_at)
        if i < C.DOUBLE:
            return paper.split(i)
        if i < C.BOARD:
            return paper.second(i, self.photo_at)
        if i < C.COMPARE:
            return paper.proof_light(i, self.example_at)
        if i < C.IDENTIFY:
            return paper.ledger(i)
        if i < C.FEED:
            # Go back to the feedback run, not a continuation of the swaps.
            sh = SHOTS["read"]
            j = min(sh.frames - 1, int((i - C.IDENTIFY) * sh.frames / (C.FEED - C.IDENTIFY)))
            return full_frame(i, self.movie(sh, j), "完整视觉反馈   ·   回到第一球", C.line(i))
        if i < C.END:
            return paper.sensors(i)
        j = i - C.END
        if j < 21:
            img = self.movie(start.FIRST, j)
        else:
            img = self.movie(start.SECOND, j - 21)
        tag = "完整视觉反馈   ·   仿真原速"
        txt = "手写视觉反馈控制    /    双拍穿窗"
        pic = full_frame(i, img, tag, txt)
        t = edge(i, C.TOTAL - 10, 10)
        if t:
            pic = Image.blend(pic, Image.new("RGB", pic.size, "#02070b"), t)
        return pic


def encode(args):
    t = Timeline(args.views, args.movie, args.bridge, "jpg" if args.proxy else "png", args.graded)
    if args.frames:
        args.output.mkdir(exist_ok=True, parents=True)
        for i in args.frames:
            im = t.frame(i)
            im.save(args.output / f"{i:04d}.jpg", quality=96, subsampling=0)
        return
    w, h = (960, 540) if args.proxy else (W, H)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        "24",
        "-i",
        "-",
    ]
    if args.audio:
        cmd += ["-i", str(args.audio), "-map", "0:v", "-map", "1:a:0"]
        cmd += ["-c:a", "copy"] if args.copy_audio else ["-c:a", "aac", "-b:a", "208k"]
    cmd += [
        "-vf",
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        str(args.threads),
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-x264-params",
        "colorprim=bt709:transfer=bt709:colormatrix=bt709",
        "-crf",
        str(17 if args.proxy else args.crf),
        "-g",
        "48",
        "-preset",
        "veryfast" if args.proxy else "slow",
        "-movflags",
        "+faststart+write_colr",
        "-metadata",
        "title=这一拍 · ROBOT SHIFT",
        "-metadata",
        "comment=MuJoCo simulation. Synthetic narration and sound design using Sound.",
        str(args.output),
    ]
    tic = time.perf_counter()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
        for i in range(C.TOTAL):
            arr = np.asarray(t.frame(i))
            if args.proxy:
                arr = cv2.resize(arr, (w, h), interpolation=cv2.INTER_AREA)
            ff.stdin.write(arr.tobytes())
            if i % 96 == 0:
                print(i, C.TOTAL, round(time.perf_counter() - tic, 1), flush=True)
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("Encode failed")
    print(C.TOTAL, args.output, round(time.perf_counter() - tic, 1))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--audio", type=Path)
    p.add_argument("--copy-audio", action="store_true")
    p.add_argument("--views", type=Path, default=record.WORK / "views")
    p.add_argument("--movie", type=Path, default=ROOT / "work/night/final")
    p.add_argument("--bridge", type=Path, default=record.WORK / "bridge")
    p.add_argument("--proxy", action="store_true")
    p.add_argument("--graded", action="store_true", help="Use pre-graded motion picture frames")
    p.add_argument("--crf", type=float, default=15.5)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--frames", type=int, nargs="+")
    args = p.parse_args()
    if args.copy_audio and not args.audio:
        p.error("No audio")
    if not args.frames and args.output.exists():
        p.error("Use a new output name")
    cv2.setNumThreads(1)
    encode(args)
