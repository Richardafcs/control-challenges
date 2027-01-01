"""Post-study sensitivity check. Change only the beam sensor delay on selected cases.

The whole episode runs again at each latency. This also changes the pre-push
trajectory. No run here contributes to the denominator of the paired studies.
"""

import argparse
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import run
from adaptive import AdaptiveBrake
from reserve import ExtraReserve
from scenes import Test, trial
from study import load, write_data
from viewer.guard_export import OUT, Clearance, lines

DELAYS = (20, 30, 40, 50, 60, 70)


def probe(source, delay, policy=AdaptiveBrake):
    case = Test("beam", source["seed"], source["flip"], True)
    sampler = Clearance()

    def shifted(c):
        layout, hidden, model, data, home = trial(c)
        hidden["lag"] = delay // 10
        return layout, hidden, model, data, home

    def watch(k, layout, m, d, controller, read, h):
        if k == h["kick_tick"]:
            before.append(
                {
                    "x_mm": round(float(d.qpos[17]) * 1000, 4),
                    "vx_mm_s": round(float(d.qvel[17]) * 1000, 4),
                }
            )

    before = []
    with patch.object(run, "trial", shifted), patch.object(run, "mj", sampler):
        r = run.simulate(case, controller=policy, observe=watch)
    if delay == 50 and policy is AdaptiveBrake and any(v != source[k] for k, v in r.items()):
        raise ValueError("Nominal run did not match its archived outcome")
    offset = round(500 * r["kick_s"])
    return {
        "delay_ms": delay,
        "reason": r["reason"],
        "event_s": r["events"].get("end_stop"),
        "minimum_mm": None
        if "end_stop" in r["events"]
        else round(float(min(sampler.samples[offset:])) * 1000, 4),
        "at_kick": before[0],
    }


def experiment():
    archive = OUT / "trials.jsonl"
    digest = sha256(archive.read_bytes()).hexdigest()
    if load(OUT / "summary.json")["trials_sha256"] != digest:
        raise ValueError("Trial archive mismatch")
    data = [r for r in lines(archive) if r["mode"] == "adaptive"]
    known = [
        r
        for r in lines(OUT.parent / "confirmation/trials.jsonl")
        if r["mode"] == "braking" and r["stress"] and not r["passed"]
    ]
    index = {(r["seed"], r["flip"]): r for r in data if r["set"] == "replay/old_stress"}
    selected = [index[r["seed"], r["flip"]] for r in known]
    selected.extend(r for r in data if r["set"] == "stress" and not r["passed"])
    return {
        "trials_sha256": digest,
        "audit_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "cases": [
            {
                "seed": r["seed"],
                "flip": r["flip"],
                "source": r["set"],
                "kick_s": r["kick_s"],
                "observations": [probe(r, ms) for ms in DELAYS],
                "extra_reserve_50ms": probe(r, 50, ExtraReserve),
            }
            for r in selected
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify", action="store_true")
    p.add_argument("--out", type=Path, default=OUT / "delays.json")
    a = p.parse_args()
    if not a.verify and a.out.exists():
        p.error("Choose a new output or use --verify")
    result = experiment()
    if a.verify:
        if result != load(a.out):
            raise ValueError("Delay sensitivity changed")
    else:
        a.out.parent.mkdir(exist_ok=True, parents=True)
        write_data(a.out, result)
    print("Seed / side, then minimum post-push clearance (mm) or failure at each delay", DELAYS)
    for r in result["cases"]:
        print(
            r["seed"],
            "B" if r["flip"] else "A",
            *(v["minimum_mm"] if v["reason"] == "pass" else v["reason"] for v in r["observations"]),
        )


if __name__ == "__main__":
    main()
