"""Independently recount the paired camera study with only the standard library."""

import json
import unittest
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/look"
WINDS = (False, True)
CONDITIONS = tuple(str(i) for i in range(9)) + ("full", "tape")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


class CameraStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads((BASE / "plan.json").read_bytes())
        cls.seeds = cls.plan["seeds"]
        cls.summary = json.loads((BASE / "summary.json").read_bytes())
        cls.rows = list(map(json.loads, (BASE / "trials.jsonl").read_bytes().splitlines()))
        cls.refit = json.loads((BASE / "refit.json").read_bytes())
        cls.short = json.loads((BASE / "short_memory.json").read_bytes())
        cls.index = {(r["seed"], r["flip"], r["condition"]): r for r in cls.rows}

    def test_design(self):
        self.assertEqual(len(set(self.seeds)), 256)
        self.assertEqual(len(self.seeds), 256)
        self.assertNotIn(8300406382957, self.seeds)
        self.assertTrue(all(2**39 <= s < 2**46 for s in self.seeds))
        earlier = set()
        for path in (ROOT / "results").rglob("plan.json"):
            if path.parent in (BASE, ROOT / "results/aim"):
                continue
            p = json.loads(path.read_bytes())
            vals = p.get("seeds") or p["sets"]
            if isinstance(vals, dict):
                vals = [seed for v in vals.values() for seed in v]
            earlier.update(vals)
        self.assertEqual(len(earlier), 15360)
        self.assertFalse(earlier.intersection(self.seeds))
        for rel, sha in self.plan["sha256"].items():
            self.assertEqual(digest(ROOT / rel), sha)
        files = {"plan": "plan.json", "trials": "trials.jsonl"}
        for k, path in files.items():
            self.assertEqual(self.summary["sha256"][k], digest(BASE / path))
        self.assertEqual(self.refit["source"], digest(ROOT / "rally/refit.py"))
        self.assertEqual(self.refit["archive"], digest(BASE / "trials.jsonl"))
        self.assertEqual(self.short["source"], digest(ROOT / "rally/short_memory.py"))
        self.assertEqual(self.short["refit"], digest(BASE / "refit.json"))
        self.assertEqual(len(self.index), len(self.rows))
        self.assertEqual(set(self.index), set(product(self.seeds, WINDS, CONDITIONS)))
        self.assertEqual((self.summary["episodes"], len(self.rows)), (5632, 5632))

    def successful(self, cond, field="clear_ms", minimum=None):
        def good(row):
            v = row[field]
            return v is not None and (minimum is None or v >= minimum)

        return {s for s in self.seeds if all(good(self.index[s, f, cond]) for f in WINDS)}

    def test_pairing_and_clocks(self):
        for s in self.seeds:
            onsets = {self.index[s, f, k]["wind_ms"] for f, k in product(WINDS, CONDITIONS)}
            self.assertEqual(len(onsets), 1)
        for row in self.rows:
            start, contact, complete = (row[k + "_ms"] for k in ("wind", "hit", "clear"))
            self.assertGreater(start, 0)
            if contact is not None:
                self.assertGreater(contact, start)
            if complete is not None:
                self.assertGreater(complete, contact)
                self.assertGreater(row["gap_mm"], 0)
                self.assertIsNone(row["stop"])
            else:
                self.assertIsNone(row["gap_mm"])
                self.assertEqual(row["stop"], "rim" if contact is None else "window")
        for key in CONDITIONS:
            d = self.summary["metrics"][key]
            self.assertEqual(d["paired_hit"], len(self.successful(key, "hit_ms")))
            self.assertEqual(d["paired_clear"], len(self.successful(key)))
            self.assertEqual(d["paired_clear_5mm"], len(self.successful(key, "gap_mm", 5.0)))
            singles = [r for r in self.rows if r["condition"] == key and r["clear_ms"] is not None]
            self.assertEqual(d["cleared_episodes"], len(singles))
        self.assertEqual(
            [len(self.successful(k)) for k in CONDITIONS],
            [30, 31, 39, 56, 87, 225, 249, 252, 255, 256, 0],
        )

    def test_matched_changes(self):
        before = self.successful("0")
        for key, name in (("1", "one"), ("5", "five")):
            after = self.successful(key)
            both = before & after
            expected = {
                "both": len(both),
                "new_only": len(after - before),
                "zero_only": len(before - after),
                "neither": 256 - len(before | after),
                "difference": (len(after) - len(before)) / 256,
            }
            self.assertEqual(expected, self.summary[name + "_vs_zero"])
        reversals = [
            [s, f]
            for s in self.seeds
            for f in WINDS
            if self.index[s, f, "0"]["clear_ms"] and not self.index[s, f, "1"]["clear_ms"]
        ]
        self.assertEqual(reversals, self.summary["single_episodes_zero_not_one"])
        self.assertEqual(len(reversals), 9)

    def test_post_hoc(self):
        both = self.refit["comparisons"]
        short = self.short["comparisons"]
        self.assertTrue(self.refit["post_hoc"] and self.short["post_hoc"])
        self.assertEqual((len(both), len(short)), (1024, 512))
        for n in (4, 5):
            sub = [r for r in both if r["frames"] == n]
            self.assertEqual(
                Counter((r["seed"], r["flip"]) for r in sub), Counter(product(self.seeds, WINDS))
            )
            for r in sub:
                goal = self.index[r["seed"], r["flip"], str(n)]
                self.assertEqual(r["segmented_clear"], goal["clear_ms"] is not None)
                self.assertEqual(r["one_slope_clear"], r["one_slope_gap_mm"] is not None)
                if r["different_at"] is None:
                    self.assertEqual(r["one_slope_clear"], r["segmented_clear"])
            y = {r["seed"] for r in sub if not r["one_slope_clear"]}
            x = set(self.seeds) - self.successful(str(n))
            t = self.refit["totals"][str(n)]
            self.assertEqual((len(y - x), len(x - y)), (t["split_only"], t["one_slope_only"]))
            self.assertEqual(
                t["episodes_by_first_changed_command"],
                dict(Counter(str(r["different_at"] or "unchanged") for r in sub)),
            )
        self.assertEqual(
            Counter((r["seed"], r["flip"]) for r in short), Counter(product(self.seeds, WINDS))
        )
        baseline = {(r["seed"], r["flip"]): r for r in both if r["frames"] == 5}
        for r in short:
            prior = baseline[r["seed"], r["flip"]]
            self.assertEqual(
                (r["line14"], r["split28"]), (prior["one_slope_clear"], prior["segmented_clear"])
            )
            self.assertEqual(r["split14"], r["short_split_gap_mm"] is not None)
        lin, a, b = (
            set(self.seeds) - {r["seed"] for r in short if not r[k]}
            for k in ("line14", "split14", "split28")
        )
        self.assertEqual((len(lin), len(a), len(b)), (121, 223, 225))
        self.assertTrue(lin < a < b)
        self.assertEqual(
            self.short["totals"],
            {
                "line14": len(lin),
                "split14": len(a),
                "split28": len(b),
                "gain_split14_vs_line14": len(a - lin),
                "loss_split14_vs_line14": len(lin - a),
                "gain_split28_vs_split14": len(b - a),
                "loss_split28_vs_split14": len(a - b),
            },
        )


if __name__ == "__main__":
    unittest.main()
