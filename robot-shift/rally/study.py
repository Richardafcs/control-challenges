"""Freeze, run and audit paired closed-loop and cross-replay experiments."""

import argparse
import json
import secrets
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

import numpy as np

from study import ROOT, interval, load, write_data

from .player import FixedPeriod, FixedWindow, OpeningOnly, Player, UniformFlight
from .run import simulate
from .scene import Case
from .spec import CONTROL_HZ, GOAL

TARGET = ROOT / "results/rally"
N = 256
LONG = 24
MODES = ("standard", "stress", "shift")
BROKEN = {
    "fixed_window": FixedWindow,
    "fixed_period": FixedPeriod,
    "uniform": UniformFlight,
    "opening": OpeningOnly,
}
CONTROLS = ("player", "transfer", *BROKEN)


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def signature():
    files = ["piper.py", "assets/piper.xml", "requirements.txt", "study.py", "docs/rally-plan.md"]
    files += [
        f"rally/{f}.py"
        for f in ("__init__", "spec", "scene", "plant", "camera", "run", "player", "study")
    ]
    return {k: digest(ROOT / k) for k in files}


def freeze(folder, small):
    folder.mkdir(exist_ok=True, parents=True)
    if any((folder / f).exists() for f in ("plan.json", "trials.jsonl", "summary.json")):
        raise FileExistsError("Use an empty directory for new samples")
    sig = signature()
    n = small or N
    seeds = secrets.SystemRandom().sample(range(2**39, 2**46), n * 3)
    plan = {
        "version": 1,
        "smoke": small,
        "sha256": sig,
        "sets": {name: seeds[i * n : (i + 1) * n] for i, name in enumerate(MODES)},
    }
    write_data(folder / "plan.json", plan)
    print("Frozen", len(seeds), "unique layouts")


def jobs(folder):
    plan = load(folder / "plan.json")
    if plan["version"] != 1 or plan["sha256"] != signature():
        raise ValueError("Source files changed")
    n = plan["smoke"] or N
    used = set()
    for mode in MODES:
        seeds = plan["sets"][mode]
        if len(seeds) != n:
            raise ValueError("Wrong batch size")
        for i, seed in enumerate(seeds):
            if seed in used or not 2**39 <= seed < 2**46:
                raise ValueError("Wrong seed")
            used.add(seed)
            yield mode, seed, (mode == "stress" and i < (n + 1) // 2)


class Playback:
    """Feed in a different twin's recorded requests. Stop moving at tape end."""

    def __init__(self, tape):
        self.tape = tape
        self.k = 0

    def step(self, view):
        k = self.k
        self.k += 1
        if k >= len(self.tape):
            return np.zeros((2, 5))
        return self.tape[k]


class Recorded(Player):
    def __init__(self):
        super().__init__()
        self.tape = []

    def step(self, view):
        a = super().step(view)
        self.tape.append(np.array(a, copy=True))
        return a


def match(job):
    mode, seed, extend = job
    cases = [Case(seed, mode, flip) for flip in (False, True)]
    policies = [Recorded(), Recorded()]
    rows = []
    logs = [[], []]
    for c, p, log in zip(cases, policies, logs):
        rows.append({"control": "player", **simulate(c, lambda p=p: p, log=log)})
    # The two twins must receive the same pre-gust history and commands.
    pivot = [next((e["time"] for e in log if e["kind"] == "wind"), None) for log in logs]
    if pivot[0] != pivot[1]:
        raise ValueError("First aperture changed before the gust")
    count = len(policies[0].tape) if pivot[0] is None else int(pivot[0] * CONTROL_HZ + 1e-6) + 1
    if not np.array_equal(policies[0].tape[:count], policies[1].tape[:count]):
        raise ValueError("Action changed before the gust")
    for c, opposite in zip(cases, reversed(policies)):
        rows.append(
            {"control": "transfer", **simulate(c, lambda opposite=opposite: Playback(opposite.tape))}
        )
    for label, cls in BROKEN.items():
        for c in cases:
            rows.append({"control": label, **simulate(c, cls)})
    if extend:
        for i, c in enumerate(cases):
            log = []
            long = simulate(Case(seed, mode, c.flip, LONG), Player, log=log)
            prefix = [e for e in logs[i] if e["kind"] != "end"]
            if log[: len(prefix)] != prefix or rows[i]["passed"] != (long["completed"] >= GOAL):
                raise ValueError("Extending the goal altered the short rally")
            rows.append({"control": "player", **long})
    return rows


def scores(rows):
    paired = [a["passed"] and b["passed"] for a, b in zip(rows[::2], rows[1::2])]
    wins = [r for r in rows if r["passed"]]
    return {
        "pairs": len(paired),
        "both": sum(paired),
        "wilson95": interval(sum(paired), len(paired)),
        "episodes": len(rows),
        "passed": len(wins),
        "mean_completed": round(mean(r["completed"] for r in rows), 4),
        "median_s": median(r["seconds"] for r in wins) if wins else None,
        "min_win_clearance_mm": min((r["gate_mm"] for r in wins), default=None),
        "max_contact_offset_mm": max(r["radial_mm"] for r in rows),
        "max_plane_error_mm": max(r["max_gap_mm"] for r in rows),
        "failures": dict(Counter(r["reason"] for r in rows if not r["passed"])),
    }


def records(folder):
    with (folder / "trials.jsonl").open(encoding="utf-8") as stream:
        for job in jobs(folder):
            mode, seed, extend = job
            rows = []
            sequence = [(c, GOAL) for c in CONTROLS] + ([("player", LONG)] if extend else [])
            for ctrl, goal in sequence:
                for flip in (False, True):
                    r = json.loads(next(stream))
                    if (r["mode"], r["seed"], r["flip"], r["control"], r["goal"]) != (
                        mode,
                        seed,
                        flip,
                        ctrl,
                        goal,
                    ):
                        raise ValueError("Misaligned records")
                    if (
                        r["passed"] != (r["reason"] == "pass")
                        or r["passed"] != (r["completed"] == goal)
                        or not 0 <= r["completed"] <= r["cleared"] <= r["returns"] <= goal + 1
                        or r["completed"] != max(0, r["returns"] - 1)
                        or r["radial_mm"] > 52
                        or r["max_gap_mm"] > 6
                    ):
                        raise ValueError("Impossible score")
                    if goal == LONG and rows[int(flip)]["passed"] != (r["completed"] >= GOAL):
                        raise ValueError("Long and short results disagree")
                    rows.append(r)
            yield job, rows
        if stream.read().strip():
            raise ValueError("Unexpected extra records")


def summary(folder):
    groups = {}
    n = 0
    for _, rows in records(folder):
        for row in rows:
            key = (row["mode"], row["goal"], row["control"])
            groups.setdefault(key, []).append(row)
            n += 1
    report = []
    for (mode, goal, control), rs in groups.items():
        report.append({"mode": mode, "goal": goal, "control": control, **scores(rs)})
    # Compare duration on precisely the same twin layouts.
    long = groups["stress", LONG, "player"]
    short = groups["stress", GOAL, "player"][: len(long)]
    return {
        "plan_sha256": digest(folder / "plan.json"),
        "trials_sha256": digest(folder / "trials.jsonl"),
        "total": n,
        "groups": report,
        "long_prefix": scores(short),
    }


def run(folder, n):
    path = folder / "trials.jsonl"
    if path.exists() or (folder / "summary.json").exists():
        raise FileExistsError("Use verify or a new --out directory")
    temp = folder / "trials.partial"
    queue = list(jobs(folder))
    with temp.open("w", encoding="utf-8", newline="\n") as stream, ProcessPoolExecutor(n) as pool:
        for i, rows in enumerate(pool.map(match, queue), 1):
            for r in rows:
                stream.write(json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n")
            if i % 16 == 0 or i == len(queue):
                stream.flush()
                print(f"{i}/{len(queue)} layouts", flush=True)
    temp.replace(path)
    write_data(folder / "summary.json", summary(folder))


def verify(folder, n, full, sample):
    if summary(folder) != load(folder / "summary.json"):
        raise ValueError("Score or file digest changed")
    print("Source, ordering, paired outcomes, long prefixes and totals verified.")
    if not full and not sample:
        return
    checks = [
        (job, rows)
        for i, (job, rows) in enumerate(records(folder))
        if full or i % 61 == 0 or any(not r["passed"] for r in rows if r["control"] == "player")
    ]
    with ProcessPoolExecutor(n) as pool:
        for actual, (job, expected) in zip(
            pool.map(match, [j for j, r in checks]), checks, strict=True
        ):
            if actual != expected:
                raise ValueError(f"Rerun mismatch on {job}")
    print("Reproduced", sum(len(r) for j, r in checks), "episodes on", len(checks), "layouts.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "run", "verify"))
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--out", type=Path, default=TARGET)
    p.add_argument("--smoke", type=int, default=0)
    p.add_argument("--all", action="store_true")
    p.add_argument("--sample", action="store_true")
    a = p.parse_args()
    if not 0 <= a.smoke <= N or a.jobs < 1:
        p.error("Use 1–256 test pairs per level and at least one worker")
    if a.action == "freeze":
        freeze(a.out, a.smoke)
    elif a.action == "run":
        run(a.out, a.jobs)
    else:
        verify(a.out, a.jobs, a.all, a.sample)


if __name__ == "__main__":
    main()
