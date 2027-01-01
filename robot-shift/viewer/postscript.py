"""Reproduce the portrait film's 1,024-pair map and its predeclared example."""

import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from rally.duel import unpack
from rally.holdout import OUT, records, summary
from rally.replay import record_pair, write
from study import ROOT, load
from viewer.follow_report import compress

HERE = Path(__file__).parent
MEDIA = ROOT / "media"
REPLAY = MEDIA / "limit.html"
PAGE = MEDIA / "point38.html"


def captions():
    def seconds(tc):
        h, m, s = tc.split(":")
        return int(h) * 3600 + int(m) * 60 + float(s.replace(",", "."))

    cues = []
    for i, block in enumerate(
        re.split(r"\n\n+", (MEDIA / "point38.en.srt").read_text(encoding="utf-8").strip()), 1
    ):
        n, timing, body = block.split("\n", 2)
        start, end = map(seconds, timing.split(" --> "))
        if int(n) != i or not 0 <= start < end <= 34 or (cues and start < cues[-1][1]):
            raise ValueError("Invalid English subtitle timing")
        cues.append([start, end, body])
    return cues


def archive():
    stats = summary(OUT)
    if stats != load(OUT / "summary.json"):
        raise ValueError("Holdout summary has changed")
    items = [r for _, r in records(OUT)]
    pair = stats["failed_episodes"][0] if stats["failed_episodes"] else stats["closest_success"]
    i = 2 * (pair["number"] - 1)
    twins = items[i : i + 2]
    if [r["seed"] for r in twins] != [pair["seed"]] * 2:
        raise ValueError("Different example layout")
    return stats, items, pair, twins


def replays(twins):
    clips = record_pair(twins[0]["seed"], "shift", 64, "rally.follow:Follow", False)
    for clip, expected in zip(clips, twins, strict=True):
        hits = [e["time"] for e in clip["events"] if e["kind"] == "hit"]
        gaps = [round(1000 * e["margin"], 3) for e in clip["events"] if e["kind"] == "clear"]
        if clip["score"]["reason"] == "window":
            gaps.append(clip["score"]["gate_mm"])
        if expected != {**clip["score"], "control": "follow", "return_s": hits[1:], "window_mm": gaps}:
            raise ValueError("Recomputed traces differ from the archive")
    return clips


def timestamp(clips, twins, pair):
    """Pick the failed attempt, or the actual clear event on a near miss."""
    for clip, original in zip(clips, twins, strict=True):
        if clip["score"] != {
            k: v for k, v in original.items() if k not in ("control", "window_mm", "return_s")
        }:
            raise ValueError("The selected movie does not match this layout")
    side = "AB".index(pair["wind"])
    row = twins[side]
    if row["reason"] != "pass":
        return round(row["seconds"] * 1000)
    clears = [event for event in clips[side]["events"] if event["kind"] == "clear"]
    event = clears[row["window_mm"].index(row["gate_mm"])]
    if round(1000 * event["margin"], 3) != row["gate_mm"]:
        raise ValueError("The closest crossing differs from the scored event")
    return round(event["time"] * 1000)


def build(stats, items, pair, moment):
    rows = []
    for a, b in zip(items[::2], items[1::2], strict=True):
        if a["seed"] != b["seed"] or a["flip"] or not b["flip"]:
            raise ValueError("Unexpected layout or wind")
        rows.append([a["seed"], compress(a), compress(b)])
    total = {
        k: sum(all(len(r["t"]) == 64 and min(r["m"]) >= int(k) * 1000 for r in p[1:]) for p in rows)
        for k in ("0", "5", "10")
    }
    if (
        total != stats["both_at_least_mm"]
        or total["0"] != stats["full"]["both"]
        or len(rows) != stats["full"]["pairs"]
    ):
        raise ValueError("Map would change the report")
    info = {
        "rows": rows,
        "index": pair["number"],
        "side": pair["wind"],
        "moment": moment,
        "ci": stats["full"]["wilson95"],
        "cues": captions(),
    }
    src = (HERE / "postscript.html").read_text(encoding="utf8")
    encoded = json.dumps(info, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", r"\u003c"
    )
    for key, repl in [
        ("/*STYLE*/", (HERE / "postscript.css").read_text(encoding="utf8")),
        ("/*JSON*/", encoded),
        ("/*JS*/", (HERE / "postscript.js").read_text(encoding="utf8")),
    ]:
        if src.count(key) != 1:
            raise ValueError("Incorrect template marker")
        src = src.replace(key, repl)
    return src.encode("utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    p.add_argument(
        "--replay", action="store_true", help="also re-simulate the selected example in both winds"
    )
    p.add_argument("--out", type=Path, default=PAGE)
    p.add_argument("--movie", type=Path, default=REPLAY, help="3D episode HTML")
    a = p.parse_args()
    if (
        a.out.suffix.lower() != ".html"
        or a.movie.suffix.lower() != ".html"
        or a.out.resolve() == a.movie.resolve()
    ):
        p.error("Use separate HTML paths")
    s, items, pair, twins = archive()
    if a.replay and not a.check and a.movie.exists():
        p.error("Choose a new --movie path or use --check")
    if not a.replay and not a.movie.exists():
        p.error("Build both the example replay and the page with --replay first")
    clips = replays(twins) if a.replay else json.loads(unpack(a.movie)[1])["clips"]
    page = build(s, items, pair, timestamp(clips, twins, pair))
    print("Selected", pair)
    if a.check:
        if page != a.out.read_bytes():
            raise ValueError("Portrait map differs from archived data")
        print(
            "Matched the map, times, subtitles and both wind directions for", len(items) // 2, "pairs."
        )
    else:
        a.out.parent.mkdir(exist_ok=True, parents=True)
        a.out.write_bytes(page)
        print("Wrote", a.out)
    if a.replay:
        if a.check:
            with TemporaryDirectory() as tmp:
                fresh = Path(tmp) / "check.html"
                write(clips, fresh)
                if unpack(fresh) != unpack(a.movie):
                    raise ValueError("Limit replay mismatch")
            print("Matched the limit replay with both re-simulations.")
        else:
            write(clips, a.movie)
            print("Wrote", a.movie)


if __name__ == "__main__":
    main()
