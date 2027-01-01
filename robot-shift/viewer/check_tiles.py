"""Read both result grids back from the encoded portrait movie.

The comparison is against the plan and trial log. This deliberately shares
neither display data nor the renderer that produced the movie. Requires FFmpeg
but no image library. The measurement coordinates are specific to this edit.
"""

import argparse
import json
import subprocess
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
W, H = 1080, 1920
MINT, CORAL, AMBER = (115, 255, 203), (255, 136, 117), (255, 179, 76)
BLUE, GREY = (138, 202, 255), (42, 67, 82)


def decode(movie, second):
    rgb = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "2",
            "-ss",
            str(second),
            "-i",
            movie,
            "-map",
            "0:v:0",
            "-frames:v",
            "1",
            "-filter_threads",
            "1",
            "-vf",
            "scale=iw:ih:in_color_matrix=bt709",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    if len(rgb) != W * H * 3:
        raise ValueError("Expected a 1080 × 1920 portrait video")
    return rgb


def check_color(frame, palette, at, target):
    # The middle of each tile stays clear of antialiased, rounded edges.
    x, y = map(int, at)
    offsets = [(W * j + i) * 3 for i in range(x - 2, x + 3) for j in range(y - 2, y + 3)]
    value = tuple(median(frame[o + c] for o in offsets) for c in range(3))

    def distance(color):
        return sum((a - b) ** 2 for a, b in zip(color, value, strict=True))

    found = min(palette, key=lambda name: distance(palette[name]))
    if found != target or distance(palette[target]) > 35**2:
        raise ValueError(f"Grid at {at}: expected {target}, got {value} (nearest to {found})")


def records(name):
    folder = ROOT / "results" / name
    plan = json.loads((folder / "plan.json").read_bytes())
    ids = plan["seeds"] if "seeds" in plan else plan["sets"]["shift"]
    pairs = {}
    with (folder / "trials.jsonl").open(encoding="utf-8") as f:
        for r in map(json.loads, f):
            if r["mode"] == "shift":
                k = r["seed"], r["control"], r["flip"]
                if k in pairs:
                    raise ValueError("Duplicate row")
                pairs[k] = (
                    min(r["window_mm"]) if len(r["return_s"]) == 64 and r["reason"] == "pass" else None
                )

    def gap(seed, key):
        a, b = pairs[seed, key, False], pairs[seed, key, True]
        return min(a, b) if None not in (a, b) else None

    return ids, gap


def comparison(frame):
    ids, gap = records("follow")
    if len(set(ids)) != 128 or len(ids) != 128:
        raise ValueError("Expected the 128-pair trial")
    colors = {"retained": BLUE, "gained": MINT, "lost": CORAL, "neither": GREY}
    result = {}
    for j, key in enumerate(("player", "serve", "roll", "follow")):
        counts = Counter()
        for i, seed in enumerate(ids):
            before = gap(seed, "player") is not None
            after = gap(seed, key) is not None
            target = (
                ("gained" if after else "neither") if not before else ("retained" if after else "lost")
            )
            check_color(frame, colors, (89 + 29 * (i % 32), 623 + 273 * j + 29 * (i // 32)), target)
            counts[target] += 1
        result[key] = dict(counts)
    return result


def confirmation(frame):
    ids, gap = records("holdout")
    if len(set(ids)) != 1024 or len(ids) != 1024:
        raise ValueError("Expected the 1,024-pair confirmation")
    colors = {"failed": CORAL, "under5": AMBER, "atLeast5": MINT}
    counts = Counter()
    for i, seed in enumerate(ids):
        value = gap(seed, "follow")
        target = "failed" if value is None else "under5" if value < 5 else "atLeast5"
        check_color(frame, colors, (83.5 + 14.48 * (i % 64), 706.5 + 19.25 * (i // 64)), target)
        counts[target] += 1
    return dict(counts)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", nargs="?", type=Path, default=ROOT / "media/point38.mp4")
    args = p.parse_args()
    print("Compared 4 × 128 tiles at 27 s", comparison(decode(args.file, 27)))
    print("Compared 1,024 tiles at 32 s", confirmation(decode(args.file, 32)))


if __name__ == "__main__":
    main()
