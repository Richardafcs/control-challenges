"""Audit the nine Robot Shift studies and two additional first-return experiments.

With no arguments, check the inventory, source digests, scores, pairing,
and the offline measurement pages. Use --all to also repeat every scored
episode. --traces separately verifies supplementary measurements.
"""

import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Group, invocation, new seeds, number of rows including development replays.
STUDIES = (
    ("first", ("study.py",), 768, 9216),
    ("confirmation", ("confirm.py",), 512, 7168),
    ("guard", ("validate_guard.py",), 3584, 20480),
    ("adaptive", ("validate_adaptive.py",), 7168, 53248),
    ("reserve", ("reserve.py",), 1024, 4096),
    ("rally", ("-m", "rally.study"), 768, 9472),
    ("endurance", ("-m", "rally.endurance"), 256, 512),
    ("follow", ("-m", "rally.follow_study"), 256, 2048),
    ("holdout", ("-m", "rally.holdout"), 1024, 2048),
)


def inventory(root=ROOT):
    """Count rows and unique plan IDs separately, without loading a simulator."""
    seen = set()
    rows_total = 0
    print(f"{'study':14} {'new seeds':>10} {'all seeds':>10} {'all rows':>10}")
    for name, _, expected_seeds, expected_rows in STUDIES:
        folder = root / "results" / ("" if name == "first" else name)
        plan = json.loads((folder / "plan.json").read_bytes())
        raw = plan["seeds"] if "seeds" in plan else plan["sets"]
        ids = raw if isinstance(raw, list) else [n for group in raw.values() for n in group]
        seeds = set(ids)
        if len(seeds) != len(ids) or len(ids) != expected_seeds or seeds & seen:
            raise ValueError(f"{name}: expected a disjoint plan with {expected_seeds} new seeds")
        with (folder / "trials.jsonl").open(encoding="utf-8") as f:
            counts = Counter((r["seed"], r["flip"]) for r in map(json.loads, f))
        all_ids = {seed for seed, _ in counts}
        if all_ids - seen != seeds:
            raise ValueError(f"{name}: new seed IDs disagree between plan and trials")
        if any(counts[seed, False] != counts[seed, True] for seed in all_ids):
            raise ValueError(f"{name}: unmatched number of A and B episodes")
        n = sum(counts.values())
        if n != expected_rows:
            raise ValueError(f"{name}: expected {expected_rows} rows, got {n}")
        print(f"{name:14} {len(seeds):10,d} {len(all_ids):10,d} {n:10,d}")
        seen.update(seeds)
        rows_total += n
    print(f"{len(seen):,} distinct plan seeds, {rows_total:,} trials including controls and replays.")

    covered = seen.copy()
    for tag, levels in (
        ("look", [str(i) for i in range(9)] + ["full", "tape"]),
        ("aim", ["old", "move", "tilt", "both", "player"]),
    ):
        folder = root / "results" / tag
        extra = json.loads((folder / "plan.json").read_bytes())["seeds"]
        if len(set(extra)) != 256 or len(extra) != 256 or set(extra) & covered:
            raise ValueError(f"{tag}: expected a separate sample of 256 layouts")
        with (folder / "trials.jsonl").open(encoding="utf-8") as f:
            keys = Counter((r["seed"], r["flip"], r["condition"]) for r in map(json.loads, f))
        if keys != Counter((s, f, k) for s in extra for f in (False, True) for k in levels):
            raise ValueError(f"{tag}: expected one episode for each layout, wind and condition")
        covered.update(extra)
        print(f"Supplemental study {tag}: {len(extra)} new layouts and {sum(keys.values()):,} trials.")
    return len(seen), rows_total


def run(*command):
    print("\n>", "python", *command, flush=True)
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
    subprocess.run([sys.executable, *command], cwd=ROOT, env=env, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--inventory", action="store_true", help="only count layouts and rows (standard library)"
    )
    p.add_argument("--jobs", type=int, default=2, help="parallel simulation workers")
    p.add_argument(
        "--all",
        action="store_true",
        help="rerun the nine studies and both supplemental experiments, including controls",
    )
    p.add_argument(
        "--traces", action="store_true", help="rerun timing, margin and perception measurements"
    )
    p.add_argument(
        "--video",
        action="store_true",
        help="decode and check the films and sound excerpt (requires ffmpeg and ffprobe)",
    )
    args = p.parse_args()
    if args.inventory and (args.all or args.video or args.traces):
        p.error("Use --inventory alone to run just the inventory")
    if args.jobs < 1:
        p.error("Use at least one worker")
    inventory()
    if args.inventory:
        return
    jobs = ("--jobs", str(args.jobs))
    flags = ("--all", *jobs) if args.all else ()
    for _, command, _, _ in STUDIES:
        run(*command, "verify", *flags)
    run("-m", "rally.look", "verify", *(("--repeat", *jobs) if args.all else ()))
    run("tests/test_look.py")
    run("-m", "rally.aim", "verify", *(("--repeat", *jobs) if args.all else ()))
    run("tests/test_aim.py")
    run("viewer/margins.py", "--check")
    run("-m", "viewer.follow_report", "--check")
    run("-m", "viewer.postscript", "--check")
    run("-m", "viewer.survival", "--check")
    run("-m", "viewer.screen", "--check")
    run("-m", "viewer.book", "--check")
    run("-m", "viewer.turn", "--check")
    run("-m", "viewer.knock", "--check")
    run("-m", "viewer.delay", "--check")
    run("-m", "viewer.subtitles", "--check")
    if args.traces:
        run("latency.py", "--verify")
        run("viewer/guard_export.py", "--verify")
        run("-m", "rally.audit", "--verify", *jobs)
        run("-m", "viewer.crossings", *jobs)
        run("-m", "viewer.last_step")
        run("-m", "rally.duel", "--example", "--check")
        run("-m", "viewer.postscript", "--check", "--replay")
        run("-m", "cinema.capture")
        run("-m", "cinema.hands")
        run("-m", "viewer.switches", "--check")
        run("-m", "viewer.look", "--check")
        run("-m", "breakdown.take")
        run("-m", "breakdown.first_pair")
        run("-m", "breakdown.vision", "--check")
        run("-m", "breakdown.lamp", "--check")
        run("-m", "rally.refit", *jobs)
        run("-m", "rally.short_memory", *jobs)
    if args.video:
        run("viewer/assemble.py", "--check", "media/robot-shift.mp4")
        run("viewer/assemble.py", "--point38", "--check", "media/point38.mp4")
        run("viewer/check_tiles.py")
        run("-m", "cinema.verify")
        run("-m", "cinema.verify_twelve")
        run("-m", "viewer.knock", "--check", "--audio")
        run("-m", "breakdown.verify")
    print("\nAll requested checks passed.")


if __name__ == "__main__":
    main()
