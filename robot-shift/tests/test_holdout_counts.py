"""Independent, standard-library-only recount of the fixed confirmation.

Intentionally avoid importing the simulator, the study scoring routines and the
browser exporter. Each seed counts once even when both winds fail on one ball.
"""

import hashlib
import json
import math
import unittest
from collections import Counter
from pathlib import Path
from statistics import NormalDist, median

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/holdout"


def interval(n, total):
    z = NormalDist().inv_cdf(0.975)
    mid = (n + z**2 / 2) / (total + z**2)
    half = z * math.sqrt(n * (1 - n / total) + z**2 / 4) / (total + z**2)
    return mid - half, mid + half


def result(i, r):
    return {
        "number": i // 2 + 1,
        "seed": r["seed"],
        "wind": "AB"[i % 2],
        "completed": len(r["return_s"]),
        "reason": r["reason"],
        "seconds": r["seconds"],
        "gate_mm": min(r["window_mm"], default=None),
    }


class Confirmation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads((BASE / "plan.json").read_bytes())
        cls.official = json.loads((BASE / "summary.json").read_bytes())
        cls.rows = [json.loads(line) for line in (BASE / "trials.jsonl").read_bytes().splitlines()]

    def test_draw(self):
        seeds = self.plan["seeds"]
        self.assertEqual(len(set(seeds)), 1024)
        self.assertTrue(all(2**38 <= n < 2**39 for n in seeds))
        self.assertEqual(len(seeds), 1024)
        self.assertEqual(len(self.rows), 2048)
        self.assertEqual(self.official["total"], len(self.rows))
        self.assertEqual(
            [(r["seed"], r["flip"]) for r in self.rows],
            [(seed, sign) for seed in seeds for sign in (False, True)],
        )
        for key, filename in (("plan", "plan.json"), ("trials", "trials.jsonl")):
            digest = hashlib.sha256((BASE / filename).read_bytes()).hexdigest()
            self.assertEqual(digest, self.official[key + "_sha256"])
        frozen = json.loads((ROOT / "results/follow/plan.json").read_bytes())["sha256"]
        for file, value in frozen.items():
            self.assertEqual(value, self.plan["sha256"][file])
        for file, value in self.plan["sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / file).read_bytes()).hexdigest(), value, file)

    def test_terminal_events(self):
        good, bad = [], []
        for i, r in enumerate(self.rows):
            self.assertEqual((r["mode"], r["control"], r["goal"]), ("shift", "follow", 64))
            ts, margins = r["return_s"], r["window_mm"]
            self.assertEqual(len(ts), r["completed"])
            self.assertEqual(ts, sorted(set(ts)))
            self.assertTrue(all(0 < t <= r["seconds"] for t in ts))
            self.assertEqual(r["cleared"], len(margins) - int(r["reason"] == "window"))
            self.assertTrue(all(m >= 0 for m in margins[: r["cleared"]]))
            if r["reason"] == "window":
                self.assertLessEqual(margins[-1], 0)
            if i % 2:
                self.assertEqual(self.rows[i - 1]["window_mm"][:1], margins[:1])
            event = result(i, r)
            if margins:
                self.assertEqual(event["gate_mm"], r["gate_mm"])
            won = len(ts) == 64
            self.assertIs(r["passed"], won)
            self.assertEqual(r["reason"] == "pass", won)
            if won:
                self.assertEqual(ts[-1], r["seconds"])
                self.assertEqual(len(margins), 64)
            (good if won else bad).append(event)
        report = self.official
        self.assertEqual(bad, report["failed_episodes"])
        self.assertEqual(Counter(x["reason"] for x in bad), report["full"]["failures"])
        self.assertEqual(len(good), report["full"]["passed"])
        self.assertEqual(sum(r["cleared"] == 0 for r in self.rows), report["failed_before_wind"])
        self.assertEqual(min(good, key=lambda x: x["gate_mm"], default=None), report["closest_success"])

    def test_pair_counts(self):
        pairs = list(zip(self.rows[::2], self.rows[1::2], strict=True))
        counts = {}
        for gap in (0, 5, 10):
            counts[str(gap)] = sum(
                all(len(r["return_s"]) == 64 and min(r["window_mm"]) >= gap for r in pair)
                for pair in pairs
            )
        self.assertEqual(counts, self.official["both_at_least_mm"])
        report = self.official["full"]
        self.assertEqual((1024, counts["0"]), (report["pairs"], report["both"]))
        checks = self.official["checkpoints"]
        self.assertEqual([c["goal"] for c in checks], [8, 16, 24, 32, 48, 64])
        for c in checks:
            k = c["goal"]
            ok, times = [], []
            for r in self.rows:
                ts = r["return_s"]
                reached = len(ts) >= k and r["reason"] != "solver" and ts[k - 1] <= (80 + 65 * k) / 100
                ok.append(reached)
                if reached:
                    times.append(ts[k - 1])
            both = sum(a and b for a, b in zip(ok[::2], ok[1::2], strict=True))
            self.assertEqual((both, len(times), len(pairs)), (c["both"], c["passed"], c["pairs"]))
            self.assertEqual(median(times) if times else None, c["median_s"])
            for actual, stored in zip(interval(both, len(pairs)), c["wilson95"], strict=True):
                self.assertAlmostEqual(actual, stored, delta=0.00000051)
        self.assertEqual(checks[-1]["wilson95"], report["wilson95"])
        self.assertEqual(checks[-1]["both"], report["both"])


if __name__ == "__main__":
    unittest.main()
