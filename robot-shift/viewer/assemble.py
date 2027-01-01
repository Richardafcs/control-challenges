"""Verify and encode Robot Shift using only local files and FFmpeg.

The default path reuses the released AAC stream without re-encoding it.
Use --master to prepare a new stereo mix after running mix.py, or --audio
with a replacement WAV. Use --point38 for the 34-second portrait cut. The output is always under work/.
"""

import argparse
import json
import math
import re
import struct
import subprocess
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
MEDIA = ROOT / "media"
FPS = 30


@dataclass(frozen=True)
class Cut:
    name: str
    title: str
    comment: str
    frames: str
    size: tuple[int, int]
    seconds: int
    chapters: tuple
    prefix: str = ""
    additional_keys: tuple = ()

    @property
    def subtitles(self):
        return MEDIA / (self.name + ".en.srt")

    @property
    def released(self):
        return MEDIA / (self.name + ".mp4")


FEATURE = Cut(
    "robot-shift",
    "Robot Shift · 风向反了，还接得住吗？",
    "MuJoCo simulation | 4 paired robotics tasks | Robot Shift",
    "features",
    (1920, 1080),
    88,
    (
        (0, "风向反了，还接得住吗？"),
        (4, "盲盒称重与弹簧闸门"),
        (10, "七次撞挡"),
        (19.5, "换一批场景"),
        (24, "双拍穿窗"),
        (32, "控制器看到的画面"),
        (36, "两种风向"),
        (44, "同一阵风，两种结果"),
        (56, "改变窗口频率"),
        (64, "一镜到底"),
        (80, "从 8 次到 64 次"),
    ),
    additional_keys=(12, 68),
)
POINT38 = Cut(
    "point38",
    "Robot Shift · 第 38 次穿窗",
    "MuJoCo simulation | Two strategies, same wind | Robot Shift",
    "point38",
    (1080, 1920),
    34,
    (
        (0, "第 38 次穿窗"),
        (3.4, "倒回第一次接球"),
        (5.3, "看相同画面，发不同指令"),
        (9.2, "同一阵风，两种策略"),
        (14.2, "两条球路再过窗"),
        (20.2, "最后几拍"),
        (23.5, "128 对变频布局"),
        (29, "1,024 对独立复测"),
    ),
    prefix="point38-",
    additional_keys=(2, 7.3, 12.3, 17.2, 19.2),
)


def info(path):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-show_chapters",
                "-of",
                "json",
                path,
            ]
        )
    )


def master(cut=FEATURE):
    path = WORK / (cut.prefix + "premix.wav")
    new = WORK / (cut.prefix + "master.wav")
    audio = info(path)["streams"][0]
    assert (
        int(audio["sample_rate"]) == 48000
        and audio["channels"] == 2
        and float(audio["duration"]) == cut.seconds
    )
    params = "loudnorm=I=-15.6:TP=-4.0:LRA=9:print_format=json"
    call = ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af"]
    log = subprocess.run(
        call + [params, "-f", "null", "-"], capture_output=True, check=True, text=True
    ).stderr
    stats = json.loads(re.findall(r"{[^{}]*}", log)[-1])
    apply = (
        params
        + f":measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
        + f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}"
        + f":offset={stats['target_offset']}:linear=true"
    )
    result = subprocess.run(
        call + [apply, "-ar", "48000", "-c:a", "pcm_s24le", "-y", new],
        capture_output=True,
        check=True,
        text=True,
    )
    stats = json.loads(re.findall(r"{[^{}]*}", result.stderr)[-1])
    print("Mastered", new, stats["output_i"], "LUFS", stats["output_tp"], "dBTP")
    return new


def chapter_file(cut):
    path = WORK / (cut.name + ".ffmeta")
    items = [
        ";FFMETADATA1",
        "title=" + cut.title,
        "comment=" + cut.comment,
    ]
    for (begin, name), end in zip(cut.chapters, [t[0] for t in cut.chapters[1:]] + [cut.seconds]):
        items.extend(
            [
                "[CHAPTER]",
                "TIMEBASE=1/1000",
                f"START={round(1000 * begin)}",
                f"END={round(1000 * end)}",
                "title=" + name,
            ]
        )
    path.write_text("\n".join(items) + "\n", encoding="utf-8")
    return path


def optional_subtitles(path, expected=1):
    """Keep timed text selectable, even on FFmpeg builds that force a subtitle on.

    In these short MP4s any chapter track is separate. Change only the
    Track_enabled bit in each sbtl track we just muxed (ISO BMFF tkhd).
    Do not search through the encoded media or change any sample offsets.
    """
    subtitles = [s for s in info(path)["streams"] if s["codec_type"] == "subtitle"]
    if len(subtitles) != expected:
        raise ValueError(f"Expected {expected} timed text tracks")
    if not any(s["disposition"]["default"] for s in subtitles):
        return
    movie = bytearray(path.read_bytes())

    def boxes(start, limit):
        while start + 8 <= limit:
            size, name = struct.unpack_from(">I4s", movie, start)
            if size < 8 or start + size > limit:
                raise ValueError("Unexpected MP4 box size")
            yield name, start + 8, start + size
            start += size
        if start != limit:
            raise ValueError("Unexpected MP4 padding")

    tracks = [
        (a, b)
        for n, x, y in boxes(0, len(movie))
        if n == b"moov"
        for name, a, b in boxes(x, y)
        if name == b"trak"
    ]
    found = 0
    for a, b in tracks:
        fields = {n: (x, y) for n, x, y in boxes(a, b)}
        handler = next(x for n, x, y in boxes(*fields[b"mdia"]) if n == b"hdlr")
        if movie[handler + 8 : handler + 12] == b"sbtl":
            movie[fields[b"tkhd"][0] + 3] &= 0xFE
            found += 1
    if found != expected:
        raise ValueError(f"Expected {expected} timed text tracks")
    path.write_bytes(movie)


def check(path, cut=FEATURE):
    data = info(path)
    (v,) = [s for s in data["streams"] if s["codec_type"] == "video"]
    (a,) = [s for s in data["streams"] if s["codec_type"] == "audio"]
    (sub,) = [s for s in data["streams"] if s["codec_type"] == "subtitle"]
    assert sub["codec_name"] == "mov_text" and sub["tags"]["language"] == "eng"
    assert sub["disposition"]["default"] == 0
    decoded = subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-map", "0:s:0", "-f", "srt", "-"], text=True
    )
    assert decoded.strip() == cut.subtitles.read_text(encoding="utf-8").strip()
    assert (
        v["codec_name"],
        v["pix_fmt"],
        v["width"],
        v["height"],
        v["avg_frame_rate"],
        int(v["nb_frames"]),
    ) == ("h264", "yuv420p", *cut.size, "30/1", FPS * cut.seconds)
    assert (a["codec_name"], a["channels"], int(a["sample_rate"])) == ("aac", 2, 48000)
    assert all(
        abs(float(s["duration"]) - cut.seconds) < 0.023 and abs(float(s["start_time"])) < 0.0001
        for s in [v, a]
    )
    assert v.get("color_range") == "tv"
    assert all(v[k] == "bt709" for k in ("color_primaries", "color_transfer", "color_space"))
    assert [(float(k["start_time"]), k["tags"]["title"]) for k in data["chapters"]] == list(
        cut.chapters
    )
    assert path.stat().st_size < 50 * 1024**2
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
    print(
        path,
        path.stat().st_size,
        "bytes,",
        v["nb_frames"],
        "frames,",
        len(data["chapters"]),
        "chapters, complete A/V decode OK",
    )


def encode(sound, cut=FEATURE):
    folder = WORK / cut.frames
    for n in range(FPS * cut.seconds):
        path = folder / f"{n:05d}.jpg"
        with path.open("rb") as handle:
            assert handle.read(2) == b"\xff\xd8", path
            handle.seek(-2, 2)
            assert handle.read() == b"\xff\xd9", path
    (a,) = [s for s in info(sound)["streams"] if s["codec_type"] == "audio"]
    if (
        not math.isclose(float(a["duration"]), cut.seconds, abs_tol=0.01)
        or a["channels"] != 2
        or int(a["sample_rate"]) != 48000
    ):
        raise ValueError(f"Use exactly {cut.seconds} seconds of 48 kHz stereo audio")
    out = WORK / (cut.name + ".mp4")
    if sound.resolve() == out.resolve():
        raise ValueError("Input and output are the same file")
    copy = a["codec_name"] == "aac"
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-stats",
        "-xerror",
        "-y",
        "-framerate",
        str(FPS),
        "-start_number",
        "0",
        "-i",
        folder / "%05d.jpg",
        "-i",
        sound,
        "-f",
        "ffmetadata",
        "-i",
        chapter_file(cut),
        "-i",
        cut.subtitles,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map",
        "3:s:0",
        "-c:s",
        "mov_text",
        "-metadata:s:s:0",
        "language=eng",
        "-metadata:s:s:0",
        "handler_name=English",
        "-disposition:s:0",
        "0",
        "-map_metadata",
        "2",
        "-map_chapters",
        "2",
        "-t",
        str(cut.seconds),
        "-vf",
        # FFmpeg 7 can inherit unspecified colour tags from Motion JPEG
        # unless the frame properties are set as well as the codec options.
        (
            "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,"
            "format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
        ),
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "17",
        "-profile:v",
        "high",
        "-level:v",
        "4.1",
        "-maxrate",
        "4250k",
        "-bufsize",
        "8200k",
        "-g",
        "60",
        "-force_key_frames",
        ",".join(str(t) for t in sorted(set([r[0] for r in cut.chapters] + list(cut.additional_keys)))),
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-x264-params",
        "colorprim=bt709:transfer=bt709:colormatrix=bt709",
        "-c:a",
        "copy" if copy else "aac",
    ]
    if not copy:
        cmd += ["-b:a", "192k", "-ar", "48000"]
    subprocess.run(cmd + ["-movflags", "+faststart+write_colr", out], check=True)
    optional_subtitles(out)
    check(out, cut)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--point38", action="store_true", help="Work on the 34-second portrait film")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--audio", type=Path)
    group.add_argument(
        "--master", action="store_true", help="Master the selected film premix under work/"
    )
    group.add_argument("--check", type=Path, help="Verify a finished video, including full decode")
    args = parser.parse_args()
    cut = POINT38 if args.point38 else FEATURE
    if args.master:
        master(cut)
    elif args.check:
        check(args.check, cut)
    else:
        encode(args.audio or cut.released, cut)
