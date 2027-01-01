"""Paired validation of the endpoint controller. Sampling and scoring stay separate."""

import argparse
import json
import random
import secrets
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from statistics import median

import run
from braking import BrakingPolicy
from confirm import digest, snapshot
from guard import Guard
from scenes import Test, trial
from study import ROOT, interval, load, write_data

TARGET = ROOT / "results/guard"
SIZES = {"stress": 2048, "standard": 512, "edge": 512, "shift": 512}
METHODS = {"braking": BrakingPolicy, "guard": Guard}
ARCHIVE = "legacy"


def contract():
    return {
        **snapshot(),
        **{
            k: digest(ROOT / k)
            for k in (
                "guard.py",
                "validate_guard.py",
                "docs/guard-plan.md",
                "results/confirmation/plan.json",
                "results/confirmation/trials.jsonl",
                "results/plan.json",
            )
        },
    }


def edge(seed):
    """Cheap rejection prefilter. Retained seeds are checked against MuJoCo records too."""
    rng = random.Random(seed)
    rng.getrandbits(1)
    rng.getrandbits(1)
    rng.random()
    rng.getrandbits(1)
    rng.random()
    return rng.uniform(0.042, 0.098) > 0.094 and rng.uniform(0.29, 0.46) > 0.449


def archive():
    """Run both policies in both directions and levels on every previous beam layout."""
    prior = load(ROOT / "results/plan.json")["seeds"]["beam"]
    return prior + load(ROOT / "results/confirmation/plan.json")["seeds"]


def freeze(folder, small):
    folder.mkdir(parents=True, exist_ok=True)
    if any((folder / name).exists() for name in ("plan.json", "trials.jsonl", "summary.json")):
        raise FileExistsError("Select a new --out")
    hashes = contract()
    if snapshot() != load(ROOT / "results/confirmation/plan.json")["sha256"]:
        raise ValueError("Original controllers or simulator changed")
    rng = secrets.SystemRandom()
    # Rejection is on geometry and impulse magnitude only. The draw has no access to outcomes.
    plans = {}
    used = set()
    for name, n in SIZES.items():
        chosen = []
        while len(chosen) < (small or n):
            seed = rng.randrange(2**48, 2**51)
            if seed in used or (name == "edge" and not edge(seed)):
                continue
            used.add(seed)
            chosen.append(seed)
        plans[name] = chosen
    write_data(folder / "plan.json", {"version": 1, "smoke": small, "sha256": hashes, "sets": plans})
    print("New layouts", sum(map(len, plans.values())), "in", folder)


def cases(folder):
    p = load(folder / "plan.json")
    if p["version"] != 1 or p["sha256"] != contract():
        raise ValueError("Controller, generator, protocol or earlier data changed")
    used = set()
    samples = p["sets"]
    for name, n in SIZES.items():
        if len(samples[name]) != (p["smoke"] or n):
            raise ValueError("Unexpected sample count")
        for s in samples[name]:
            if s in used or not 2**48 <= s < 2**51 or (name == "edge" and not edge(s)):
                raise ValueError("Duplicate or nonconforming layout")
            used.add(s)
    legacy = archive()
    if p["smoke"]:
        legacy = legacy[: p["smoke"]]
    for name, seeds in [(ARCHIVE, legacy), *samples.items()]:
        for s in seeds:
            for stress in (False, True) if name == ARCHIVE else (name != "standard",):
                for flip in (False, True):
                    for mode in METHODS:
                        yield (name, Test("beam", s, flip, stress), mode)


def shifted_trial(c):
    layout, h, m, d, home = trial(c)
    rng = random.Random(c.seed ^ 0x6F4A1)
    h["kick_tick"] = rng.choice((*range(215, 238), *range(287, 310)))
    h["lag"] = 6
    h["noise"] = 0.002
    return layout, h, m, d, home


@contextmanager
def generator(name):
    """Change only the generator binding. Each worker runs one case at a time."""
    if name != "shift":
        yield
        return
    original = run.trial
    run.trial = shifted_trial
    try:
        yield
    finally:
        run.trial = original


def score(job):
    name, c, mode = job
    with generator(name):
        return {"set": name, "mode": mode, **run.simulate(c, controller=METHODS[mode])}


def compare(folder):
    by_group = {}
    old = {}
    for line in (ROOT / "results/confirmation/trials.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["mode"] == "braking":
            old[r["seed"], r["stress"], r["flip"]] = r
    previous = set()
    with (folder / "trials.jsonl").open() as handle:
        for name, c, mode in cases(folder):
            r = json.loads(next(handle))
            if (
                r["set"],
                r["mode"],
                r["seed"],
                r["task"],
                r["stress"],
                r["flip"],
                r["passed"],
                r["masked"],
            ) != (name, mode, c.seed, "beam", c.stress, c.flip, r["reason"] == "pass", False):
                raise ValueError("Row alignment or score mismatch")
            if name == "edge" and (abs(r["goal_mm"]) < 94 or abs(r["nominal_dv_mm_s"]) < 449):
                raise ValueError("Edge prefilter does not match generated scenario")
            if name == "shift" and 2.38 <= r["kick_s"] <= 2.86:
                raise ValueError("Push time overlaps original window")
            key = (c.seed, c.stress, c.flip)
            if name == ARCHIVE and mode == "braking" and key in old:
                if r != {"set": ARCHIVE, **old[key]}:
                    raise ValueError("Could not reproduce archived score")
                previous.add(key)
            name2 = ("old_stress" if c.stress else "old_standard") if name == ARCHIVE else name
            by_group.setdefault(name2, []).append(r)
        if handle.read().strip():
            raise ValueError("Unexpected trailing data")
    if not load(folder / "plan.json")["smoke"] and previous != old.keys():
        raise ValueError("Incomplete regression coverage")
    groups = []
    for name, rows in by_group.items():
        a, b = rows[::2], rows[1::2]
        for x, y in zip(a, b):
            if any(x[k] != y[k] for k in ("seed", "flip", "nominal_dv_mm_s", "kick_s", "goal_mm")):
                raise ValueError("Mismatched treatment conditions")
        for x, y in zip(a[::2], a[1::2]):
            if (
                x["nominal_dv_mm_s"] != -y["nominal_dv_mm_s"]
                or x["goal_mm"] != y["goal_mm"]
                or x["kick_s"] != y["kick_s"]
            ):
                raise ValueError("Mismatched twins")

        def counts(series):
            return [x["passed"] and y["passed"] for x, y in zip(series[::2], series[1::2])]

        ca, cb = counts(a), counts(b)
        group = {
            "set": name,
            "pairs": len(ca),
            "trials_per_policy": len(a),
            "gained": sum(y and not x for x, y in zip(ca, cb)),
            "lost": sum(x and not y for x, y in zip(ca, cb)),
            "trials_gained": sum(y["passed"] and not x["passed"] for x, y in zip(a, b)),
            "trials_lost": sum(x["passed"] and not y["passed"] for x, y in zip(a, b)),
        }
        for mode, series, pair in (("braking", a, ca), ("guard", b, cb)):
            times = [z["settled_s"] for z in series if z["passed"]]
            group[mode] = {
                "passed": len(times),
                "both": sum(pair),
                "wilson95": interval(sum(pair), len(pair)),
                "failures": dict(Counter(z["reason"] for z in series if not z["passed"])),
                "success_recovery_s": median(times) if times else None,
                "max_tilt_deg": max(z["tilt_deg"] for z in series),
            }
        groups.append(group)
    return {
        "total": sum(map(len, by_group.values())),
        "archived_matched": len(previous),
        "plan_sha256": digest(folder / "plan.json"),
        "trials_sha256": digest(folder / "trials.jsonl"),
        "groups": groups,
    }


def execute(folder, jobs):
    final = folder / "trials.jsonl"
    if final.exists() or (folder / "summary.json").exists():
        raise FileExistsError("Use verify instead or choose a new --out")
    queue = list(cases(folder))
    tmp = folder / "trials.partial"
    with tmp.open("w", newline="\n") as handle, ProcessPoolExecutor(jobs) as pool:
        for i, r in enumerate(pool.map(score, queue, chunksize=4), 1):
            handle.write(json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n")
            if i % 512 == 0 or i == len(queue):
                print(f"{i}/{len(queue)} {r['set']}", flush=True)
                handle.flush()
    tmp.replace(final)
    write_data(folder / "summary.json", compare(folder))


def verify(folder, jobs, full, sample):
    if compare(folder) != load(folder / "summary.json"):
        raise ValueError("Summary mismatch")
    print("Verified file hashes, archived scores, pairing, ordering and aggregate results.")
    if not full and not sample:
        return
    queue = []
    expected = []
    with (folder / "trials.jsonl").open() as handle:
        for job in cases(folder):
            row = json.loads(next(handle))
            if full or not row["passed"] or row["seed"] % 101 == 0:
                queue.append(job)
                expected.append(row)
    with ProcessPoolExecutor(jobs) as pool:
        for x, y in zip(pool.map(score, queue, chunksize=4), expected, strict=True):
            if x != y:
                raise ValueError(f"Rerun mismatch for {y['set']} {y['seed']} {y['mode']}")
    print("Matched independent reruns", len(queue))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "run", "verify"))
    p.add_argument("--out", type=Path, default=TARGET)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument(
        "--smoke", type=int, default=0, help="use N layouts per set for a quick separate dry run"
    )
    p.add_argument("--all", action="store_true")
    p.add_argument(
        "--sample", action="store_true", help="rerun failures plus a deterministic subset of layouts"
    )
    a = p.parse_args()
    if not 0 <= a.smoke <= 512:
        p.error("Use 0 for the published design or 1–512 for a smoke test")
    if a.action == "freeze":
        freeze(a.out, a.smoke)
    elif a.action == "run":
        execute(a.out, a.jobs)
    else:
        verify(a.out, a.jobs, a.all, a.sample)


if __name__ == "__main__":
    main()
