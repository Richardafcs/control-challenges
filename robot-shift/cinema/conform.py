"""Conform the rendered takes, fade, add the original titles, and mux an optional mix."""

import argparse
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

import cv2
import numpy as np

from .edit import CUT, TOTAL, FPS
from .lettering import roll
from .optical import process
from .shoot import picture_path


def load(path):
    img = cv2.imread(str(path)) if path.is_file() else None
    if img is None:
        raise FileNotFoundError(path)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def frames(folder, fmt, style, do_title=True, window=None, graded=False):
    blank = None
    for s in CUT:
        for j in range(s.offset, s.stop):
            if window and not window[0] <= j < window[1]:
                continue
            if s.stage == "credit":
                if blank is None:
                    blank = np.zeros_like(load(picture_path(folder, CUT[0], 0, fmt)))
                img = blank
            else:
                path = picture_path(folder, s, j, fmt)
                img = load(path)
                if blank is None:
                    blank = np.zeros_like(img)
                if img.shape != blank.shape:
                    raise ValueError(str(path) + " wrong size")
                if not graded:
                    img = process(img, s, j)
            yield roll(img, j, style) if do_title else img


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--fmt", default="jpg", choices=["jpg", "png"])
    p.add_argument("--style", default="brush")
    p.add_argument(
        "--range",
        type=int,
        nargs=2,
        metavar=("FIRST", "END"),
        help="Half-open interval of picture frames. Audio must be a complete mix.",
    )
    quality = p.add_mutually_exclusive_group()
    quality.add_argument("--crf", type=float, default=15)
    quality.add_argument("--kbps", type=int, help="Two-pass rate control in kbit/s for a size-limited copy")
    p.add_argument("--preset", default="medium")
    p.add_argument("--strip", action="store_true", help="Omit fades and all titles")
    p.add_argument("--audio", type=Path, help="A stereo mix or the release MP4")
    p.add_argument("--copy-audio", action="store_true", help="Keep the original AAC packets")
    p.add_argument("--graded", action="store_true", help="Read frames already processed by cinema.optical")
    p.add_argument("--captions", action="store_true", help="Mux optional Chinese and English subtitles")
    args = p.parse_args()
    if args.kbps is not None and args.kbps < 1:
        p.error("Supply a positive target video bitrate")
    if args.captions and (args.range or args.strip or not args.audio):
        p.error("Captions require the full cut with its sound")
    if args.range and not 0 <= args.range[0] < args.range[1] <= TOTAL:
        p.error("The range must be nonempty and inside [0, %d)" % TOTAL)
    if args.copy_audio and (args.audio is None or args.range):
        p.error("Use --copy-audio only with a complete AAC mix and the full cut")
    if args.audio is not None and not args.audio.is_file():
        p.error("Missing audio file")
    if args.output.exists():
        p.error("Choose a new output file")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    if args.kbps:
        with TemporaryDirectory(prefix="robot-shift-") as work:
            for index in (1, 2):
                rate = [
                    "-passlogfile",
                    str(Path(work) / "encode"),
                    "-pass",
                    str(index),
                    "-b:v",
                    f"{args.kbps}k",
                ]
                encode(args, rate, first_pass=index == 1)
    else:
        encode(args, ["-crf", str(args.crf)])
    if args.captions:
        from viewer.assemble import optional_subtitles

        optional_subtitles(args.output, expected=2)
    print(args.output, args.output.stat().st_size)


def encode(args, rate, first_pass=False):
    stream = frames(args.folder, args.fmt, args.style, not args.strip, args.range, args.graded)
    pic = next(stream)
    h, w = pic.shape[:2]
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
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
    ]
    if args.audio and not first_pass:
        if args.range:
            first, end = args.range
            cmd += ["-ss", str(first / FPS), "-t", str((end - first) / FPS)]
        cmd += ["-i", str(args.audio)]
        if args.captions:
            root = Path(__file__).resolve().parents[1]
            for lang in ("zh", "en"):
                cmd += ["-i", str(root / "media" / f"borrowed-light.{lang}.srt")]
        cmd += ["-map", "0:v:0", "-map", "1:a:0"]
        if args.captions:
            cmd += [
                "-map",
                "2:0",
                "-map",
                "3:0",
                "-c:s",
                "mov_text",
                "-metadata:s:s:0",
                "language=zho",
                "-metadata:s:s:1",
                "language=eng",
                "-metadata:s:s:0",
                "handler_name=中文字幕",
                "-metadata:s:s:1",
                "handler_name=English CC",
                "-disposition:s:0",
                "0",
                "-disposition:s:1",
                "0",
            ]
        if args.copy_audio:
            cmd += ["-c:a", "copy"]
        else:
            cmd += ["-c:a", "aac", "-b:a", "256k", "-ar", "48000"]
    cmd += [
        "-vf",
        (
            "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,"
            "format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
        ),
        "-c:v",
        "libx264",
        *rate,
        "-preset",
        args.preset,
        "-threads",
        "4",
        "-g",
        "96",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_range",
        "tv",
        "-metadata",
        "title=ROBOT SHIFT · 借光 / Borrowed Light",
        "-metadata",
        "comment=Simulated rallies in MuJoCo. Fictional characters. Music and foley via Sound.",
        "-x264-params",
        "colorprim=bt709:transfer=bt709:colormatrix=bt709",
    ]
    if first_pass:
        cmd += ["-an", "-f", "null", "-"]
    else:
        cmd += ["-movflags", "+faststart+write_colr", str(args.output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as f:
        for img in chain([pic], stream):
            f.stdin.write(img.tobytes())
        f.stdin.close()
        if f.wait():
            raise OSError("mux failed")


if __name__ == "__main__":
    main()
