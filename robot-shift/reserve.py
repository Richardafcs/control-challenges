"""Check the cost of 0.6 mm more reserve on new, paired near-end layouts."""

import argparse
import json
import secrets
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import validate_adaptive as main_study
from adaptive import AdaptiveBrake
from confirm import digest
from run import simulate
from scenes import Test
from study import ROOT, load, write_data
from validate_adaptive import conditions, paired, stats
from validate_guard import edge, generator

TARGET = ROOT / "results/reserve"
N = 512
GROUPS = ("edge", "shift_edge")


class ExtraReserve(AdaptiveBrake):
    def prepare(self, x, goal, direction):
        history = super().prepare(x, goal, direction)
        if not self.released:
            risk = max(0.0, min(1.0, (abs(goal) - 0.082) / 0.013))
            self.reserve += 0.0006 * risk * self.charge
        return history


METHODS = {"adaptive": AdaptiveBrake, "extra": ExtraReserve}


def files():
    names = ("docs/reserve-plan.md", "reserve.py", "results/adaptive/plan.json")
    return {**main_study.signature(), **{s: digest(ROOT / s) for s in names}}


def draw(folder, smoke):
    folder.mkdir(exist_ok=True, parents=True)
    if any(folder.iterdir()):
        raise FileExistsError("Use an empty directory for a new plan")
    if not 0 <= smoke < N:
        raise ValueError("Use zero for the formal comparison")
    sig = files()
    seen = set()
    source = secrets.SystemRandom()
    sets = {}
    for label in GROUPS:
        found = []
        while len(found) < (smoke or N):
            seed = source.randrange(2**48, 2**49)
            if seed not in seen and edge(seed):
                seen.add(seed)
                found.append(seed)
        sets[label] = found
    write_data(folder / "plan.json", {"version": 1, "sha256": sig, "smoke": smoke, "sets": sets})
    print("Frozen", len(seen), "new paired near-end layouts.")


def jobs(folder):
    plan = load(folder / "plan.json")
    if plan["version"] != 1 or plan["sha256"] != files():
        raise ValueError("Study files changed")
    seen = set()
    for label in GROUPS:
        seeds = plan["sets"][label]
        if len(seeds) != (plan["smoke"] or N):
            raise ValueError("Size mismatch")
        for seed in seeds:
            if not 2**48 <= seed < 2**49 or seed in seen or not edge(seed):
                raise ValueError("Invalid draw")
            seen.add(seed)
            yield label, seed


def evaluate(job):
    label, seed = job
    with generator("shift" if label == "shift_edge" else "normal"):
        return [
            {"set": label, "mode": mode, **simulate(Test("beam", seed, flip, True), controller=cls)}
            for mode, cls in METHODS.items()
            for flip in (False, True)
        ]


def read(folder):
    with (folder / "trials.jsonl").open(encoding="utf-8") as f:
        for job in jobs(folder):
            label, seed = job
            items = []
            for method in METHODS:
                for flip in (False, True):
                    row = json.loads(f.readline())
                    if (row["set"], row["mode"], row["seed"], row["flip"]) != (
                        label,
                        method,
                        seed,
                        flip,
                    ):
                        raise ValueError("Order mismatch")
                    items.append(row)
            a, b, x, y = items
            if (
                conditions(a) != conditions(x)
                or conditions(b) != conditions(y)
                or a["goal_mm"] != b["goal_mm"]
                or a["kick_s"] != b["kick_s"]
                or a["nominal_dv_mm_s"] != -b["nominal_dv_mm_s"]
                or abs(a["goal_mm"]) < 94
                or abs(a["nominal_dv_mm_s"]) < 449
            ):
                raise ValueError("Conditions changed")
            yield job, items
        if f.read():
            raise ValueError("Trailing data")


def summary(folder):
    rows = [r for _, data in read(folder) for r in data]
    groups = []
    for tag in GROUPS:
        a, b = [stats([r for r in rows if r["set"] == tag and r["mode"] == mode]) for mode in METHODS]
        groups.append(
            {
                "set": tag,
                "pairs": len(a[0]),
                "adaptive": a[1],
                "extra": b[1],
                "delta": paired(a[0], b[0]),
            }
        )
    return {
        "plan_sha256": digest(folder / "plan.json"),
        "trials_sha256": digest(folder / "trials.jsonl"),
        "total": len(rows),
        "groups": groups,
    }


def run(folder, n):
    final = folder / "trials.jsonl"
    if final.exists() or (folder / "summary.json").exists():
        raise FileExistsError("Use verify")
    tasks = list(jobs(folder))
    tmp = folder / "trials.partial"
    with tmp.open("x", encoding="utf-8", newline="\n") as f, ProcessPoolExecutor(n) as pool:
        for i, items in enumerate(pool.map(evaluate, tasks), 1):
            for r in items:
                f.write(json.dumps(r, allow_nan=False, separators=(",", ":")) + "\n")
            if i % 32 == 0 or i == len(tasks):
                f.flush()
                print(f"{i}/{len(tasks)}", items[0]["set"], flush=True)
    tmp.replace(final)
    write_data(folder / "summary.json", summary(folder))


def verify(folder, n, full):
    if summary(folder) != load(folder / "summary.json"):
        raise ValueError("Digest or score changed")
    print("Verified source, outcome, condition and pair checks.")
    if full:
        queue = list(read(folder))
        with ProcessPoolExecutor(n) as pool:
            for actual, (job, expected) in zip(
                pool.map(evaluate, [a for a, b in queue]), queue, strict=True
            ):
                if actual != expected:
                    raise ValueError(f"Resimulation mismatch on {job}")
        print("Matched", len(queue) * 4, "reruns.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "run", "verify"))
    p.add_argument("--out", type=Path, default=TARGET)
    p.add_argument("--smoke", type=int, default=0)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--all", action="store_true")
    a = p.parse_args()
    if a.action == "freeze":
        draw(a.out, a.smoke)
    elif a.action == "run":
        run(a.out, a.jobs)
    else:
        verify(a.out, a.jobs, a.all)


if __name__ == "__main__":
    main()
