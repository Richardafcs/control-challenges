"""Public-controller interface, paired data and independent release checks."""

import json
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from braking import BrakingPolicy
from challenge import aggregate, draw, evaluate
from replay_case import build
from run import simulate
from scenes import TASKS
from scenes import Test as Case

ROOT = Path(__file__).resolve().parents[1]


class EntryTests(unittest.TestCase):
    def test_distinct_random_batches(self):
        first = draw(8, TASKS, 4)
        self.assertEqual(first, draw(8, TASKS, 4))
        self.assertEqual(len({s for t, s in first}), 12)
        self.assertTrue(all(2**32 <= s < 2**48 for t, s in first))

    def test_starter_order_and_score(self):
        group = [evaluate(("starter:Entry", Case("gate", 4, f, True), True)) for f in (False, True)]
        out = aggregate(group)
        self.assertEqual((out["both"], out["order_differences"]), (1, 0))
        for bad in (group[:1], group[::-1], group * 0):
            with self.assertRaises(ValueError):
                aggregate(bad)

    def test_braking_rescue_and_counterexample(self):
        for seed, final in [(1338953140, "pass"), (1256692231, "end_stop")]:
            c = Case("beam", seed, True, True)
            self.assertEqual(simulate(c)["reason"], "end_stop")
            new = simulate(c, controller=BrakingPolicy)
            self.assertEqual(new["reason"], final)
            self.assertEqual(new, simulate(c, controller=BrakingPolicy, permuted=True))

    def test_replay_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "release.html"
            path.write_text("keep")
            with self.assertRaises(FileExistsError):
                build("weigh", 0, False, "starter:Entry", path)
            self.assertEqual(path.read_text(), "keep")


class RecordsTests(unittest.TestCase):
    def test_counts_recomputed_from_rows(self):
        all_seeds = set()
        for bundle in (ROOT / "results", ROOT / "results/confirmation"):
            report = json.loads((bundle / "summary.json").read_text())
            pairs = defaultdict(dict)
            counts = Counter()
            with (bundle / "trials.jsonl").open() as log:
                for line in log:
                    row = json.loads(line)
                    group = (row["task"], "stress" if row["stress"] else "standard", row["mode"])
                    counts[group] += int(row["passed"])
                    pair = pairs[group, row["seed"]]
                    self.assertNotIn(row["flip"], pair)
                    self.assertEqual(row["passed"], row["reason"] == "pass")
                    pair[row["flip"]] = row
            self.assertEqual(2 * len(pairs), report["total"])
            used = {seed for g, seed in pairs}
            self.assertFalse(used & all_seeds)
            all_seeds.update(used)
            wins = Counter()
            for (g, seed), pair in pairs.items():
                a, b = pair[False], pair[True]
                wins[g] += int(a["passed"] and b["passed"])
                if a["task"] == "weigh":
                    self.assertNotEqual(a["heavier"], b["heavier"])
                    self.assertEqual(a["mass_gap_g"], b["mass_gap_g"])
                elif a["task"] == "gate":
                    self.assertLess((a["ratio"] - 1) * (b["ratio"] - 1), 0)
                    self.assertEqual(a["pedal"], b["pedal"])
                else:
                    self.assertEqual(a["nominal_dv_mm_s"], -b["nominal_dv_mm_s"])
                    self.assertEqual((a["kick_s"], a["goal_mm"]), (b["kick_s"], b["goal_mm"]))
                for row in pair.values():
                    if not row["passed"]:
                        continue
                    self.assertFalse(row["events"])
                    if row["task"] == "weigh":
                        self.assertEqual(row["heavier"], row["nearer"])
                        self.assertGreaterEqual(row["shared_ms"], 220)
                        self.assertLessEqual(max(row["error_mm"]), 9)
                    elif row["task"] == "gate":
                        self.assertGreaterEqual(row["gate_min_mm"], 4)
                        self.assertEqual(row["held_ms"], row["crossing_ms"])
                        self.assertGreaterEqual(row["held_ms"], 50)
                        self.assertLessEqual(row["error_mm"], 9)
                    else:
                        self.assertGreaterEqual(row["pre_ms"], 350)
                        self.assertGreaterEqual(row["post_ms"], 500)
                        self.assertLessEqual(row["peak_mm"], 118)
                        self.assertLessEqual(row["final_max_mm"], 12)
            for row in report["groups"]:
                g = (row.get("task", "beam"), row["level"], row["mode"])
                self.assertEqual(wins[g], row["both"])
                self.assertEqual(counts[g], row["passed"])
        self.assertEqual(len(all_seeds), 1280)


if __name__ == "__main__":
    unittest.main()
