"""Build a self-contained browser for all eight flights per new layout."""

import argparse
import json
from pathlib import Path

from rally.duel import NAMES, example
from rally.follow_study import GOAL, LIMITS, MODES, OUT, POLICIES, records, summary
from study import ROOT, load

HERE = Path(__file__).parent
DEST = ROOT / "media/follow.html"


def thousandths(x):
    n = round(x * 1000)
    if x != n / 1000:
        raise ValueError("Unexpected precision")
    return n


def compress(row):
    return {
        "t": list(map(thousandths, row["return_s"])),
        "m": list(map(thousandths, row["window_mm"])),
        "end": thousandths(row["seconds"]),
        "reason": row["reason"],
    }


def assemble(folder):
    report = summary(folder)
    if report != load(folder / "summary.json"):
        raise ValueError("Different archive or recomputed summary")
    groups = {m: [] for m in MODES}
    for (mode, seed, key, flip), row in records(folder):
        pairs = groups[mode]
        if key == "player" and not flip:
            pairs.append({"seed": seed, "runs": []})
        if pairs[-1]["seed"] != seed or len(pairs[-1]["runs"]) != 2 * list(POLICIES).index(key) + flip:
            raise ValueError("Missing wind or unexpected pair order")
        pairs[-1]["runs"].append(compress(row))
    for mode, pairs in groups.items():
        for k, key in enumerate(POLICIES):
            scores = report["groups"][mode]["controls"][key]
            for limit in LIMITS:
                count = sum(
                    all(
                        len(r["t"]) == GOAL and min(r["m"]) >= limit * 1000
                        for r in p["runs"][2 * k : 2 * k + 2]
                    )
                    for p in pairs
                )
                if count != scores["both_at_least_mm"][str(limit)]:
                    raise ValueError("Compressed data changed the paired result")
    featured = None
    if folder.resolve() == OUT.resolve():
        index, case, _ = example()
        featured = [index, int(case.flip)]
        if groups["shift"][index - 1]["seed"] != case.seed:
            raise ValueError("Different example")
    return {
        "groups": groups,
        "names": [NAMES[k] for k in POLICIES],
        "ids": list(POLICIES),
        "limits": LIMITS,
        "goal": GOAL,
        "featured": featured,
        "total": report["total"],
    }


def build(folder):
    data = assemble(folder)
    src = (HERE / "follow.html").read_text(encoding="utf-8")
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    for marker, value in [
        ("/*CSS*/", (HERE / "follow.css").read_text(encoding="utf-8")),
        ("/*DATA*/", raw),
        ("/*SCRIPT*/", (HERE / "follow.js").read_text(encoding="utf-8")),
    ]:
        if src.count(marker) != 1:
            raise ValueError("Template marker missing")
        src = src.replace(marker, value)
    return src.encode("utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=OUT)
    p.add_argument("--out", type=Path, default=DEST)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    if args.source.resolve() != OUT.resolve() and args.out.resolve() == DEST.resolve():
        p.error("Use a separate --out file for other data")
    if args.out.suffix.lower() != ".html":
        p.error("Expected an HTML output")
    page = build(args.source)
    if args.check:
        if args.out.read_bytes() != page:
            raise ValueError("Comparison page does not match the archived flights")
        print("Matched every flight, clearance and result in", args.out)
    else:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        args.out.write_bytes(page)
        print("Wrote", args.out)


if __name__ == "__main__":
    main()
