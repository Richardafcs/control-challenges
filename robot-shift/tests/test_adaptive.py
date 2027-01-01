"""Recorded end-stop failures, recovered controls and shifted sensors."""

import unittest
from pathlib import Path

from adaptive import AdaptiveBrake
from braking import BrakingPolicy
from guard import Guard
from run import simulate
from scenes import Test as Case
from validate_guard import generator
from viewer.guard_export import lines, take

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results"


class AdaptiveTests(unittest.TestCase):
    def test_all_seven_recovered_without_changing_the_scorer(self):
        failures = [
            r
            for r in lines(DATA / "confirmation/trials.jsonl")
            if r["mode"] == "braking" and not r["passed"]
        ]
        self.assertEqual(len(failures), 7)
        for row in failures:
            case = Case("beam", row["seed"], row["flip"], True)
            self.assertEqual(row["reason"], "end_stop")
            self.assertEqual({**simulate(case, controller=BrakingPolicy), "mode": "braking"}, row)
            self.assertTrue(simulate(case, controller=Guard)["passed"])
            final = simulate(case, controller=AdaptiveBrake)
            self.assertTrue(final["passed"])
            self.assertEqual(final, simulate(case, permuted=True, controller=AdaptiveBrake))
            self.assertEqual(final["events"], {})
            self.assertGreaterEqual(final["post_ms"], 500)
            self.assertLessEqual(final["final_max_mm"], 12.0)
            self.assertGreaterEqual(final["pre_ms"], 350)

    def test_extra_failures_and_clearance(self):
        rescued = [
            r
            for r in lines(DATA / "guard/trials.jsonl")
            if r["mode"] == "guard" and not r["passed"] and r["set"] == "stress"
        ]
        self.assertEqual(len(rescued), 2)
        for old in rescued:
            case = Case("beam", old["seed"], old["flip"], True)
            result = simulate(case, controller=AdaptiveBrake)
            self.assertTrue(result["passed"])
            replay = take({"mode": "adaptive", "set": "replay/stress", **result})
            self.assertGreater(replay["min_mm"], 0)
            self.assertEqual(len(replay["gap"]), 2626)
            self.assertEqual(replay["min_mm"], min(replay["gap"][round(result["kick_s"] * 500) :]))
            self.assertEqual(replay["gap"][round(replay["nearest"] * 500)], replay["min_mm"])

    def test_actions_cannot_anticipate_direction(self):
        case = Case("beam", 2788790333, False, True)
        a, b = [], []

        def observe(out):
            def sample(k, layout, m, d, p, read, hidden):
                out.append((read, p.theta, p.armed, p.released))

            return sample

        row = simulate(case, controller=AdaptiveBrake, observe=observe(a))
        simulate(Case("beam", case.seed, True, True), controller=AdaptiveBrake, observe=observe(b))
        index = round(row["kick_s"] * 100) + 6
        self.assertEqual(a[:index], b[:index])
        self.assertTrue(any(u != v for u, v in zip(a[index:], b[index:])))

    def test_changed_generator_restores_original(self):
        c = Case("beam", 1256692231, True, True)
        before = simulate(c, controller=AdaptiveBrake)
        with generator("shift"):
            changed = simulate(c, controller=AdaptiveBrake)
        self.assertNotEqual(before["kick_s"], changed["kick_s"])
        self.assertFalse(2.38 <= changed["kick_s"] <= 2.86)
        self.assertEqual(before["nominal_dv_mm_s"], changed["nominal_dv_mm_s"])
        self.assertEqual(before, simulate(c, controller=AdaptiveBrake))
        self.assertTrue(before["passed"])


if __name__ == "__main__":
    unittest.main()
