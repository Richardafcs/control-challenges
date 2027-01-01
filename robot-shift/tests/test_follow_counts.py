"""Recount the eight policy/condition groups without simulator or scoring imports."""

import json
import math
import unittest
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist

BASE = Path(__file__).resolve().parents[1] / "results/follow"


def score_interval(k, n):
    # Invert the two-sided binomial score test at the observed count.
    z = NormalDist().inv_cdf(0.975)
    midpoint = (k + z * z / 2) / (n + z * z)
    radius = z * math.sqrt(k * (1 - k / n) + z * z / 4) / (n + z * z)
    return midpoint - radius, midpoint + radius


def exact(plus, minus):
    # Sum both tails including the observed absolute difference, with
    # equal-probability signs on each discordant layout.
    n = plus + minus
    return float(
        sum(
            Fraction(math.comb(n, j), 2**n) for j in range(n + 1) if abs(2 * j - n) >= abs(plus - minus)
        )
    )


class FollowCounts(unittest.TestCase):
    def test_all_conditions_from_seed_sets(self):
        report = json.loads((BASE / "summary.json").read_bytes())
        rows = list(map(json.loads, (BASE / "trials.jsonl").read_bytes().splitlines()))
        self.assertEqual(len(rows), 2048)
        lookup = {(r["mode"], r["seed"], r["control"], r["flip"]): r for r in rows}
        self.assertEqual(len(lookup), len(rows))
        plan = json.loads((BASE / "plan.json").read_bytes())
        for mode, seeds in plan["sets"].items():
            section = report["groups"][mode]
            self.assertEqual(len(set(seeds)), 128)
            for mm in (0, 5, 10):
                for key in ("player", "serve", "roll", "follow"):
                    with self.subTest(mode=mode, limit=mm, controller=key):
                        wins = set()
                        for seed in seeds:
                            pair = [lookup[mode, seed, key, wind] for wind in (True, False)]
                            if all(
                                len(r["return_s"]) == 64 and min(r["window_mm"]) >= mm for r in pair
                            ):
                                wins.add(seed)
                        result = section["controls"][key]
                        self.assertEqual(len(wins), result["both_at_least_mm"][str(mm)])
                        if mm == 0:
                            self.assertEqual(len(wins), result["full"]["both"])
                            bounds = score_interval(len(wins), len(seeds))
                            for x, y in zip(bounds, result["full"]["wilson95"], strict=True):
                                self.assertAlmostEqual(x, y, delta=0.00000051)
                        if key == "player":
                            original = wins
                            continue
                        diff = next(x for x in section["versus_player"][key] if x["min_mm"] == mm)
                        gain, loss = len(wins - original), len(original - wins)
                        self.assertEqual((gain, loss), (diff["gained"], diff["lost"]))
                        self.assertEqual(len(wins & original), diff["both_pass"])
                        self.assertEqual(len(set(seeds) - wins - original), diff["neither"])
                        self.assertEqual(exact(gain, loss), diff["exact_two_sided"])
                        self.assertAlmostEqual(
                            100 * (gain - loss) / len(seeds), diff["difference_pp"], delta=0.000051
                        )


if __name__ == "__main__":
    unittest.main()
