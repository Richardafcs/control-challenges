"""Build a standalone post-hoc clearance explorer using only archived measurements."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("margins.html")
OUT = ROOT / "media/clearance.html"


def available(experiment):
    folder = ROOT / "results" / experiment
    report = json.loads((folder / "summary.json").read_bytes())
    for name, suffix in (("plan", ".json"), ("trials", ".jsonl")):
        path = folder / (name + suffix)
        if hashlib.sha256(path.read_bytes()).hexdigest() != report[name + "_sha256"]:
            raise ValueError(f"Source digest mismatch: {path}")
    seeds = json.loads((folder / "plan.json").read_bytes())["sets"]
    groups = defaultdict(dict)
    with (folder / "trials.jsonl").open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row.get("control", "player") != "player":
                continue
            seed, flip = row["seed"], row["flip"]
            group = groups[row["goal"], row["mode"]]
            if (seed, flip) in group or not isinstance(flip, bool) or not 0 <= seed < 2**53:
                raise ValueError("Invalid seed, wind or duplicate episode")
            if row["passed"] != (row["completed"] == row["goal"]) or row["passed"] != (
                row["reason"] == "pass"
            ):
                raise ValueError("Inconsistent completion flag")
            # Keep the integer precision of the archive (0.001 mm). No new physics.
            um = round(row["gate_mm"] * 1000)
            if row["gate_mm"] != um / 1000 or (row["passed"] and um < 0):
                raise ValueError("Invalid clearance")
            group[seed, flip] = [row["completed"], um, row["reason"]]

    for g in report["groups"]:
        if g.get("control", "player") != "player":
            continue
        mode, goal = g["mode"], g.get("goal", 64)
        score = g.get("full", g)
        trials = groups.pop((goal, mode))
        pairs = []
        for seed in seeds[mode][: score["pairs"]]:
            pairs.append([seed, trials.pop((seed, False)), trials.pop((seed, True))])
        both = sum(a[0] == b[0] == goal for _, a, b in pairs)
        if trials or len(pairs) != score["pairs"] or both != score["both"]:
            raise ValueError(f"Inconsistent pairs for {mode}, goal {goal}")
        yield goal, mode, pairs
    if groups:
        raise ValueError("Missing group in summary")


def attach(data, trace_path):
    """Join by episode identity and reject geometrically inconsistent sections."""
    episodes = {
        (seed, mode, goal, flip): row
        for goal, modes in data.items()
        for mode, pairs in modes.items()
        for seed, a, b in pairs
        for flip, row in ((False, a), (True, b))
    }
    with trace_path.open(encoding="utf-8") as stream:
        for e in map(json.loads, stream):
            key = e["seed"], e["mode"], e["goal"], e["flip"]
            row = episodes.pop(key)
            done, minimum, reason = row
            half, pts = e["half"], e["points"]
            if half != ([65000, 71000] if key[1] == "standard" else [57000, 61000]):
                raise ValueError(f"Wrong aperture for {key}")
            if len(pts) != done + (reason != "pass") or min(p[1] for p in pts) != minimum:
                raise ValueError(f"Missing section or mismatched minimum for {key}")
            last = -1
            for j, (ms, um, y, z, r, ry, rz, side) in enumerate(pts):
                if ms <= last or ms % 2 or not (0 < r <= 16000 and r <= min(ry, rz)):
                    raise ValueError(f"Invalid time, section or sweep for {key}")
                last = ms
                # Allow independent rounding of midpoint, bound and extent.
                distances = (half[0] + y - ry, half[0] - y - ry, half[1] + z - rz, half[1] - z - rz)
                if (
                    side not in range(4)
                    or abs(min(distances) - um) > 2
                    or abs(distances[side] - um) > 2
                ):
                    raise ValueError(f"Inconsistent side for {key}")
                if (um < 0) != (j == len(pts) - 1 and reason == "window") and um != 0:
                    raise ValueError(f"Wrong stopping point for {key}")
            row.extend((half, pts))
    if episodes:
        raise ValueError("Missing episodes from the crossing record")


def render(data):
    template = TEMPLATE.read_text(encoding="utf-8")
    inserts = {
        "__TRIALS__": json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c"),
        "/* section style */": TEMPLATE.with_name("section.css").read_text(encoding="utf-8"),
        "/* section script */": TEMPLATE.with_name("section.js").read_text(encoding="utf-8"),
    }
    for mark, value in inserts.items():
        if template.count(mark) != 1:
            raise ValueError("Missing placeholder " + mark)
        template = template.replace(mark, value)
    return template.encode("utf-8")


def build():
    data = defaultdict(dict)
    for experiment in ("rally", "endurance"):
        for goal, mode, pairs in available(experiment):
            if mode in data[goal]:
                raise ValueError("Ambiguous experiment")
            data[goal][mode] = pairs
    attach(data, TEMPLATE.with_name("crossings.jsonl"))
    return render(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify the published page without changing it"
    )
    args = parser.parse_args()
    content = build()
    if args.check:
        if OUT.read_bytes() != content:
            raise SystemExit("Page differs from the archived measurements")
        print("Clearance page matches both archived experiments.")
    else:
        OUT.write_bytes(content)
        print(OUT)


if __name__ == "__main__":
    main()
