"""Paired scoring, precision, experimental isolation and the same-wind replay."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rally.duel import compare
from rally.follow_study import OUT, POLICIES, contrast, jobs, paired
from rally.scene import Case
from viewer.follow_report import compress, thousandths


class FollowTests(unittest.TestCase):
    def test_both_winds_required_and_threshold_inclusive(self):
        def flight(passed, gap):
            return {"passed": passed, "gate_mm": gap}

        self.assertEqual(
            paired([flight(True, 15), flight(False, 7), flight(True, 9), flight(True, 5)]),
            [None, 5],
        )
        with self.assertRaises(ValueError):
            paired([flight(True, 10)])
        result = contrast([None, 3, 5, 7, None], [0, 5, 5, None, 6], 5)
        self.assertEqual(
            [result[k] for k in ("both_pass", "gained", "lost", "neither", "difference_pp")],
            [1, 2, 1, 1, 20.0],
        )

    def test_exact_two_sided_probability(self):
        self.assertEqual(contrast([0], [0], 0)["exact_two_sided"], 1)
        self.assertEqual(contrast([None] * 6, [0] * 6, 0)["exact_two_sided"], 2 / 64)
        x, y = [None] * 9 + [1], [1] * 9 + [None]
        for a, b in ((x, y), (y, x)):
            self.assertEqual(contrast(a, b, 0)["exact_two_sided"], 22 / 1024)
        with self.assertRaises(ValueError):
            contrast([1], [2, 3], 0)

    def test_draws_complete_fresh_and_ordered(self):
        order = list(jobs(OUT))
        self.assertEqual(len(order), 2048)
        self.assertEqual(len(set(order)), len(order))
        self.assertEqual(len({job[1] for job in order}), 256)
        for offset in range(0, len(order), 8):
            mode, seed, _, _ = order[offset]
            self.assertEqual(mode, "stress" if offset < 1024 else "shift")
            self.assertEqual(
                order[offset : offset + 8],
                [(mode, seed, key, flip) for key in POLICIES for flip in (False, True)],
            )

    def test_duplicate_or_invalid_layout_rejected(self):
        plan = json.loads((OUT / "plan.json").read_bytes())
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for bad in (plan["sets"]["stress"][0], 2**53, -1):
                plan["sets"]["shift"][0] = bad
                (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
                with self.assertRaises(ValueError):
                    list(jobs(folder))

    def test_explorer_keeps_submillimetre_failures(self):
        row = {
            "return_s": [0.624, 1.026],
            "window_mm": [10.111, 5.0, -0.001],
            "seconds": 1.272,
            "reason": "window",
        }
        self.assertEqual(
            compress(row), {"t": [624, 1026], "m": [10111, 5000, -1], "end": 1272, "reason": "window"}
        )
        with self.assertRaises(ValueError):
            thousandths(0.0005)

    def test_same_wind_roll_sees_identical_images_at_decision(self):
        case = Case(8300406382957, "stress", False, 3)
        a, b = compare(case, "player", "roll")
        marks = dict(a["duel"]["marks"])
        t = marks["指令首次不同"]
        self.assertLess(marks["上一阵风"], t)
        self.assertLess(t, marks["随后触拍"])
        i = round(100 * t)
        self.assertTrue(all(a["series"][j]["rgb"] == b["series"][j]["rgb"] for j in range(i + 1)))
        self.assertNotEqual(a["series"][i]["tilt"], b["series"][i]["tilt"])

        def first(clip):
            return next(e for e in clip["events"] if e["kind"] == "clear")

        self.assertEqual(first(a), first(b))
        with self.assertRaises(ValueError):
            compare(case, "roll", "roll")
        with self.assertRaises(ValueError):
            compare(Case(2**53), "player", "serve")


if __name__ == "__main__":
    unittest.main()
