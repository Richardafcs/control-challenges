"""Recount the first-return channel swaps without invoking the study module."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/aim"
WINDS = False, True
TAPES = "move", "tilt", "both", "old", "player"


def read(name):
    return json.loads((BASE / name).read_bytes())


class AimTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read("summary.json")
        cls.plan = read("plan.json")
        cls.ids = set(cls.plan["seeds"])
        rows = list(map(json.loads, (BASE / "trials.jsonl").read_bytes().splitlines()))
        cls.number = len(rows)
        cls.r = {(r["condition"], r["seed"], r["flip"]): r for r in rows}

    def test_sample(self):
        self.assertEqual(len(self.ids), len(self.plan["seeds"]))
        self.assertEqual(len(self.ids), 256)
        self.assertEqual(self.number, 2560)
        self.assertEqual(self.number, len(self.r))
        self.assertEqual(set(self.r), set(product(TAPES, self.ids, WINDS)))
        prior = set()
        for path in (ROOT / "results").rglob("plan.json"):
            if path.parent == BASE:
                continue
            data = json.loads(path.read_bytes())
            seeds = data.get("seeds", data.get("sets"))
            if isinstance(seeds, dict):
                seeds = [s for values in seeds.values() for s in values]
            self.assertFalse(set(seeds).intersection(prior))
            prior.update(seeds)
        self.assertEqual(len(prior), 15616)
        self.assertFalse(self.ids & prior)
        for f, digest in self.plan["sha256"].items():
            self.assertEqual(sha256((ROOT / f).read_bytes()).hexdigest(), digest)
        for name, f in {"plan": "plan.json", "trials": "trials.jsonl"}.items():
            self.assertEqual(sha256((BASE / f).read_bytes()).hexdigest(), self.report["sha256"][name])

    @staticmethod
    def count_pairs(singles):
        return {s for s, wind in singles if (s, not wind) in singles}

    def test_first_return(self):
        clear = {}
        for key in TAPES:
            hits, crosses, safe = [set() for _ in range(3)]
            for s, wind in product(self.ids, WINDS):
                row = self.r[key, s, wind]
                self.assertEqual(row["wind_ms"], self.r["player", s, False]["wind_ms"])
                if row["hit_ms"] is not None:
                    self.assertLess(row["wind_ms"], row["hit_ms"])
                    self.assertGreaterEqual(row["radial_mm"], 0)
                    hits.add((s, wind))
                if row["stop"] is None:
                    self.assertIn((s, wind), hits)
                    self.assertLess(row["hit_ms"], row["clear_ms"])
                    self.assertGreater(row["bound_mm"], 0.0)
                    crosses.add((s, wind))
                    if row["bound_mm"] >= 5.0:
                        safe.add((s, wind))
                else:
                    self.assertNotIn(row["stop"], {"solver", "timeout"})
                    self.assertIsNone(row["bound_mm"])
                    self.assertIsNone(row["clear_ms"])
            clear[key] = self.count_pairs(crosses)
            self.assertEqual(
                self.report["conditions"][key],
                dict(
                    hit_pairs=len(self.count_pairs(hits)),
                    clear_pairs=len(clear[key]),
                    safe5_pairs=len(self.count_pairs(safe)),
                    hits=len(hits),
                    clears=len(crosses),
                ),
            )
        m, t = clear["move"], clear["tilt"]
        self.assertEqual(
            self.report["tilt_vs_move"],
            dict(
                tilt_only=len(t - m), move_only=len(m - t), both=len(t & m), neither=len(self.ids - t - m)
            ),
        )
        self.assertEqual(self.report["difference_pairs"], len(t) - len(m))

    def test_reversals(self):
        eligible = {
            (s, w)
            for s, w in product(self.ids, WINDS)
            if all(self.r[k, s, w]["hit_ms"] is not None for k in ("move", "tilt"))
        }
        nearer = {}
        for a, b in (("move", "tilt"), ("tilt", "move")):
            nearer[a] = {
                (s, w) for s, w in eligible if self.r[a, s, w]["radial_mm"] < self.r[b, s, w]["radial_mm"]
            }

        def reversed_pair(a, b):
            return {
                (s, w)
                for s, w in nearer[a]
                if self.r[a, s, w]["clear_ms"] is None and self.r[b, s, w]["clear_ms"] is not None
            }

        wins = reversed_pair("move", "tilt")
        self.assertEqual(
            self.report["reversals"],
            dict(
                both_hit=len(eligible),
                move_closer=len(nearer["move"]),
                tilt_closer=len(nearer["tilt"]),
                move_nearer_tilt_pass=len(wins),
                tilt_nearer_move_pass=len(reversed_pair("tilt", "move")),
                repeated_in_both=len(self.count_pairs(wins)),
            ),
        )


if __name__ == "__main__":
    unittest.main()
