"""A second, non-overlapping draw for comparing beam controllers."""

import argparse
import json
import secrets
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import median

from braking import VIEWS
from run import simulate
from scenes import Test
from study import ROOT, fingerprint, interval, load, write_data

BASE = ROOT / "results"
TARGET = BASE / "confirmation"
EXTRA = ("braking.py", "confirm.py", "docs/confirmation.md")
TWO = ("reference", "braking")


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def snapshot():
    return {**fingerprint(), **{k: digest(ROOT / k) for k in EXTRA}}


def freeze(folder, n):
    if not 1 <= n <= 100000:
        raise ValueError("Use 1..100000 pairs")
    folder.mkdir(exist_ok=True, parents=True)
    if any((folder / k).exists() for k in ("plan.json", "trials.jsonl", "summary.json")):
        raise FileExistsError("Choose an empty --out for a fresh draw")
    hashes = snapshot()
    if fingerprint() != load(BASE / "plan.json")["sha256"]:
        raise ValueError("Original contract has changed")
    write_data(
        folder / "plan.json",
        {"sha256": hashes, "count": n, "seeds": secrets.SystemRandom().sample(range(2**31, 2**32), n)},
    )
    print("Frozen new paired layouts", n)


def cases(folder):
    p = load(folder / "plan.json")
    if p["sha256"] != snapshot() or p["count"] != len(p["seeds"]) or len(set(p["seeds"])) != p["count"]:
        raise ValueError("Plan or controller mismatch")
    if any(not 2**31 <= s < 2**32 for s in p["seeds"]):
        raise ValueError("Unexpected seed range")
    for seed in p["seeds"]:
        for hard in (False, True):
            for flip in (False, True):
                for mode in VIEWS if hard else TWO:
                    yield (Test("beam", seed, flip, hard), mode)


def row(pair):
    case, mode = pair
    return {"mode": mode, **simulate(case, controller=VIEWS[mode])}


def summary(folder):
    records = {}
    with (folder / "trials.jsonl").open() as f:
        for c, mode in cases(folder):
            r = json.loads(next(f))
            if (r["mode"], r["task"], r["seed"], r["flip"], r["stress"], r["masked"], r["passed"]) != (
                mode,
                "beam",
                c.seed,
                c.flip,
                c.stress,
                False,
                r["reason"] == "pass",
            ):
                raise ValueError("Unexpected row or ordering")
            records.setdefault((c.stress, mode), []).append(r)
        if f.read().strip():
            raise ValueError("Trailing rows")
    report = []
    for (hard, mode), rs in records.items():
        ref = records[hard, "reference"]

        def paired(seq):
            return [a["passed"] and b["passed"] for a, b in zip(seq[::2], seq[1::2])]

        ab = list(zip(paired(ref), paired(rs)))
        n = len(ab)
        both = sum(b for a, b in ab)
        times = [r["settled_s"] for r in rs if r["passed"]]
        report.append(
            {
                "level": "stress" if hard else "standard",
                "mode": mode,
                "trials": len(rs),
                "passed": len(times),
                "pairs": n,
                "both": both,
                "both_wilson95": interval(both, n),
                "pairs_gained": sum(not a and b for a, b in ab),
                "pairs_lost": sum(a and not b for a, b in ab),
                "trials_gained": sum(not a["passed"] and b["passed"] for a, b in zip(ref, rs)),
                "trials_lost": sum(a["passed"] and not b["passed"] for a, b in zip(ref, rs)),
                "failures": dict(Counter(r["reason"] for r in rs if not r["passed"])),
                "successful_recovery_median_s": round(median(times), 3) if times else None,
            }
        )
    return {
        "total": sum(map(len, records.values())),
        "plan_sha256": digest(folder / "plan.json"),
        "trials_sha256": digest(folder / "trials.jsonl"),
        "groups": report,
    }


def execute(folder, jobs):
    final = folder / "trials.jsonl"
    if final.exists() or (folder / "summary.json").exists():
        raise FileExistsError("Choose a new --out or use verify --all")
    queue = list(cases(folder))
    temp = folder / "trials.partial"
    with ProcessPoolExecutor(jobs) as pool, temp.open("w", newline="\n") as f:
        for i, r in enumerate(pool.map(row, queue, chunksize=4), 1):
            f.write(json.dumps(r, allow_nan=False, separators=(",", ":")) + "\n")
            if i % 224 == 0 or i == len(queue):
                print(f"{i}/{len(queue)}", flush=True)
    temp.replace(final)
    write_data(folder / "summary.json", summary(folder))


def verify(folder, jobs, full, sample):
    expected = summary(folder)
    if load(folder / "summary.json") != expected:
        raise ValueError("Summary or file digest mismatch")
    print("Confirmation plan, file digests, rows and paired metrics verified.")
    if full or sample:
        queue = []
        results = []
        seeds = load(folder / "plan.json")["seeds"][:sample]
        with (folder / "trials.jsonl").open() as f:
            for pair in cases(folder):
                r = json.loads(next(f))
                if full or pair[0].seed in seeds or not r["passed"]:
                    queue.append(pair)
                    results.append(r)
        with ProcessPoolExecutor(jobs) as pool:
            observed = list(pool.map(row, queue, chunksize=4))
        mismatch = [p for p, a, b in zip(queue, results, observed) if a != b]
        if mismatch:
            raise ValueError(f"{len(mismatch)} physics mismatches, first {mismatch[0]}")
        print(f"Matched {len(observed)} simulations including all failures.")


def regress(jobs):
    """Deliberately reuse the first study as development data, never pool it."""
    with (BASE / "trials.jsonl").open() as f:
        ref = [
            r for line in f if (r := json.loads(line))["mode"] == "reference" and r["task"] == "beam"
        ]
    queue = [(Test("beam", r["seed"], r["flip"], r["stress"]), "braking") for r in ref]
    with ProcessPoolExecutor(jobs) as pool:
        new = list(pool.map(row, queue, chunksize=4))
    for a, b in zip(ref, new):
        if not b["passed"]:
            print(b)
    print(
        "Development only. Recovered",
        sum(not a["passed"] and b["passed"] for a, b in zip(ref, new)),
        "regressions",
        sum(a["passed"] and not b["passed"] for a, b in zip(ref, new)),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["freeze", "run", "verify", "regress"])
    p.add_argument("--pairs", type=int, default=512)
    p.add_argument("--out", type=Path, default=TARGET)
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--sample", type=int, default=0)
    p.add_argument("--all", action="store_true")
    a = p.parse_args()
    if a.action == "freeze":
        freeze(a.out, a.pairs)
    elif a.action == "run":
        execute(a.out, a.jobs)
    elif a.action == "regress":
        regress(a.jobs)
    else:
        verify(a.out, a.jobs, a.all, a.sample)


if __name__ == "__main__":
    main()
