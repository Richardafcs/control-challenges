"""Inspect the published files without rerunning the renderer.

Check the streams, decode both films, compare the listening pair with the
appropriate portions of the feature, and check subtitles if embedded.
This is a delivery check. The scoring and motion checks run separately.
"""

import argparse
import json
from pathlib import Path
import subprocess
from fractions import Fraction

import numpy as np

from .echo import cues, times, RATE, LENGTH, LEAD, BREAK
from .edit import FPS, TOTAL, CUT
from viewer.screen import read_srt

MEDIA = Path(__file__).resolve().parents[1] / "media"


def require(test, reason):
    if not test:
        raise ValueError(reason)


def probe(path):
    data = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            path,
        ]
    )
    with path.open("rb") as f:
        sig = f.read(96)
    require(sig[4:8] == b"ftyp" and b"moov" in sig, f"{path} needs a front index")
    return json.loads(data)["streams"]


def decode(path, *args):
    return subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "2",
            "-i",
            path,
            *args,
            "-",
        ]
    )


def audio(path, info, duration):
    require((info["codec_name"], info["channels"], info["sample_rate"]) == ("aac", 2, str(RATE)), path)
    require(abs(float(info["duration"]) - duration) <= 0.0011 and float(info["start_time"]) == 0.0, path)
    pcm = np.frombuffer(decode(path, "-map", "0:a:0", "-f", "f32le"), "<f4").reshape(-1, 2)
    require(abs(len(pcm) - round(duration * RATE)) < 2048, f"{path} audio duration")
    require(
        np.isfinite(pcm).all() and np.linalg.norm(pcm[:, 0] - pcm[:, 1]) > 0.5, f"{path} invalid stereo"
    )
    peak = np.max(np.abs(pcm))
    require(0.1 < peak < 1.0, f"Peak sample in {path}: {peak}")
    return pcm


def check_cc(path, streams):
    require(len(streams) in (0, 2), f"{path} subtitle count")
    for i, (prefix, lang) in enumerate([("zh", "zho"), ("en", "eng")]):
        srt = MEDIA / f"borrowed-light.{prefix}.srt"
        read_srt(srt)
        if streams:
            sub = streams[i]
            require(sub["codec_name"] == "mov_text" and sub["tags"]["language"] == lang, lang)
            require(sub["disposition"]["default"] == 0, "Optional captions must start off")
            raw = decode(path, "-map", f"0:s:{i}", "-f", "srt").decode("utf-8")
            require(raw.strip() == srt.read_text(encoding="utf-8").strip(), f"{srt} drift")


def video(path, dims, frames, full=False, rate=FPS):
    stream = probe(path)
    v, a, *more = stream
    if full:
        check_cc(path, more)
    else:
        require(not more, f"Unexpected tracks in {path}")
    require((v["codec_name"], v["pix_fmt"], v["width"], v["height"]) == ("h264", "yuv420p", *dims), path)
    require(Fraction(v["avg_frame_rate"]) == rate and int(v["nb_frames"]) == frames, f"{path} cadence")
    require(float(v["start_time"]) == 0.0 and abs(float(v["duration"]) - frames / rate) < 1e-5, path)
    require(
        v["color_range"] == "tv"
        and all(v[k] == "bt709" for k in ("color_transfer", "color_primaries", "color_space")),
        f"{path} colour tags",
    )
    # Decode every picture. Excluding the two deliberate fades, a missing
    # or black take should fail even if the time stamps are all present.
    raw = decode(
        path,
        "-map",
        "0:v:0",
        "-vf",
        "scale=96:40:flags=area,format=gray",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
    )
    thumb = np.frombuffer(raw, np.uint8).reshape(-1, 40, 96)
    require(len(thumb) == frames, f"Failed to decode {path}")
    for take in CUT if full else [None]:
        clip = thumb[take.offset : take.stop] if take else thumb
        require(np.percentile(clip, 99.9) > 18, f"{path} blank take {take}")
    if full:
        require(thumb[0].max() <= 5 and thumb[-1].max() <= 5, "Expected initial and final black frames")
    pcm = audio(path, a, frames / rate)
    print(f"{path.name}: {frames} pictures, {dims[0]} x {dims[1]}, {rate} fps, stereo, Rec.709")
    return pcm


def attacks(pcm, stamps):
    """Check the sharpest 1 ms of each cue against the screen clock.

    Use the change between samples to reduce the influence of bass.
    Seek over a much longer span than the permitted onset error. This
    catches a take whose audible click trails its nominal start time.
    """
    edge = np.diff(pcm.mean(axis=1))
    step = RATE // 1000
    offsets = []
    for t in stamps:
        k = round(t * RATE)
        start, end = k - 44 * step, k + 86 * step
        require(0 <= start < end <= len(edge), f"Incomplete cue at {t}")
        samples = edge[start:end].reshape(-1, step)
        energy = np.mean(samples**2, axis=1)
        delta = int(energy.argmax()) - 44
        require(energy.max() > 1.0e-8 and abs(delta) <= 12, f"Inspect cue at {t:.4f}s ({delta:+d} ms)")
        offsets.append(delta)
    return offsets


def echo(mix):
    path = MEDIA / "five.m4a"
    (stream,) = probe(path)
    pair = audio(path, stream, LENGTH * 2 + BREAK)
    offsets = attacks(mix, [t for row in times() for t in row])
    attacks(pair, [t for row in cues() for t in row])
    print("Strongest 1 ms transients near the five hits and five key presses (ms)", offsets)
    correlations = []
    for i, row in enumerate(times()):
        a = round((row[0] - LEAD) * RATE)
        b = round(i * (LENGTH + BREAK) * RATE)
        n = round(LENGTH * RATE)
        x = mix[a : a + n][3000:-3000].astype("d").ravel()
        y = pair[b : b + n][3000:-3000].astype("d").ravel()
        c = (x @ y) / (np.linalg.norm(x) * np.linalg.norm(y))
        require(c > 0.97, f"Listening excerpt {i + 1} failed, r={c:.4f}")
        correlations.append(round(float(c), 5))
    print("Listening excerpts agree with the two film passages", correlations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feature", default=MEDIA / "borrowed-light.mp4", type=Path)
    args = parser.parse_args()
    video(MEDIA / "one-ball.mp4", (1280, 720), 357)
    echo(video(args.feature, (2048, 858), TOTAL, full=True))


if __name__ == "__main__":
    main()
