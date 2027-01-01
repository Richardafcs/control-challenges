"""Turn one paired study into two aligned contact sheets of lights.

Every position is the same (condition, layout, wind) on both sheets.
These are counts at a return number, never synchronous wall-clock frames.
Only the full eight-return trial set for the original study is used.
"""

import argparse
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("standard", "stress", "shift")
CONTROLS = ("transfer", "player")


DATA = ROOT / "results/rally/trials.jsonl"
PAGE = ROOT / "media/eight.html"
REASONS = ("pass", "window", "rim", "drop", "unintended_contact")


def study(path=DATA):
    sides = {c: {} for c in CONTROLS}
    with path.open(encoding="utf8") as data:
        for row in map(json.loads, data):
            if row["control"] not in sides or row["goal"] != 8:
                continue
            key = (GROUPS.index(row["mode"]), row["seed"], row["flip"])
            n = row["completed"]
            side = sides[row["control"]]
            if key in side or not (0 <= n <= 8) or (n == 8) != row["passed"]:
                raise ValueError(f"Unexpected result for {key}")
            side[key] = (n, row["reason"], round(1000 * row["seconds"]))
    # Both winds for a layout occupy adjacent lamps. Keep the three
    # conditions separate, one pair of 32 by 16 boards per condition.
    order = sorted(sides["player"])
    if set(order) != set(sides["transfer"]):
        raise ValueError("The two policies did not play exactly the same games.")
    counts = Counter((g, f) for g, _, f in order)
    if counts != Counter({(g, f): 256 for g in range(3) for f in (True, False)}):
        raise ValueError("Unexpected trial population")
    if any((g, s, not f) not in sides["player"] for g, s, f in order):
        raise ValueError("Missing opposite wind")
    # Count a game when return n has occurred, not when it is attempted.
    # This retrospective description is separate from the paired estimand.
    table = {}
    for idx, group in enumerate(GROUPS):
        keys = [k for k in order if k[0] == idx]
        table[group] = {
            name: [sum(side[k][0] >= n for k in keys) for n in range(1, 9)] for name, side in sides.items()
        }
        window = sum(sides["transfer"][k][:2] == (1, "window") for k in keys)
        if window != (326, 434, 407)[idx]:
            raise ValueError("Check the explanation of the second attempt.")
    if table != {
        "standard": {"transfer": [512, 56, 6, 0, 0, 0, 0, 0], "player": [512] * 8},
        "stress": {"transfer": [434, 0, 0, 0, 0, 0, 0, 0], "player": [512, 512] + [511] * 6},
        "shift": {
            "transfer": [409, 0, 0, 0, 0, 0, 0, 0],
            "player": [504, 499, 495, 492, 489, 485, 484, 482],
        },
    }:
        raise ValueError("Return totals have changed. Check the article.")

    def record(who, key):
        n, reason, ms = sides[who][key]
        return [n, REASONS.index(reason), ms]

    # Display names for groups and wind signs use this exact order. The
    # eight-return study contains a short version of the film's layout.
    if not all(w == bool(i % 2) and g == i // 512 for i, (g, _, w) in enumerate(order)):
        raise ValueError("Expected paired winds")
    if {r for n, r, _ in sides["player"].values() if n != 8} != {"window"}:
        raise ValueError("The explanation of missed trials needs revision.")
    entries = [[k[1], *record("transfer", k), *record("player", k)] for k in order]
    if len({k[1] for k in order}) != 768:
        raise ValueError("Unexpected layout count")
    return table, entries


def html():
    entries = study()[1]
    template = Path(__file__).with_name("survival.html").read_text(encoding="utf-8")
    assert template.count("__GAMES__") == 1
    raw = json.dumps(entries, separators=(",", ":"))
    return template.replace("__GAMES__", raw).encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    table, _ = study()
    if args.write:
        PAGE.write_bytes(html())
    if args.check and PAGE.read_bytes() != html():
        raise SystemExit("Regenerate media/eight.html with python -m viewer.survival --write")
    print("Games completing each successive return (512 trials per condition)")
    for group, rows in table.items():
        for key, values in rows.items():
            print(f"{group:<10}{key:<11}", *values)
