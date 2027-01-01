"""Checks for post-hoc sections, pairing and clearance sensitivity."""

import json
import tempfile
import unittest
from pathlib import Path

from viewer.crossings import OUT, extract, trials
from viewer.margins import attach, available


class CrossingTests(unittest.TestCase):
    def test_archive_matches_on_both_winds(self):
        data = {}
        # Only the real-time controller enters the visualization.
        for name in ("rally", "endurance"):
            for goal, mode, pairs in available(name):
                data.setdefault(goal, {})[mode] = pairs
        attach(data, OUT)
        expected = {
            (8, "standard"): (256, 256, 256),
            (8, "stress"): (255, 251, 242),
            (8, "shift"): (233, 211, 171),
            (24, "stress"): (126, 119, 108),
            (64, "stress"): (121, 109, 81),
            (64, "shift"): (76, 42, 20),
        }
        total = 0
        for goal, by_mode in data.items():
            for mode, pairs in by_mode.items():
                actual = tuple(
                    sum(a[0] == b[0] == goal and min(a[1], b[1]) >= cut for _, a, b in pairs)
                    for cut in (0, 5000, 10000)
                )
                self.assertEqual(expected.pop((goal, mode)), actual)
                total += sum(len(r[4]) for _, a, b in pairs for r in (a, b))
        self.assertFalse(expected)
        self.assertEqual(total, 48046)
        seed, a, b = data[64]["shift"][118]
        self.assertEqual(seed, 168765382599365)
        self.assertEqual(a[0], b[0])
        self.assertEqual(b[4][30][:2], [13726, 84])
        self.assertEqual(b[4][30][-1], 1)

    def test_replay_an_early_rejection(self):
        # Finite-step check on the first window failure in the archive.
        records = list(trials())
        j = next(i for i, row in enumerate(records) if row["reason"] == "window")
        replay = json.loads(extract(records[j]))
        with OUT.open(encoding="utf-8") as f:
            item = next(json.loads(s) for i, s in enumerate(f) if i == j)
        self.assertEqual(item, replay)
        self.assertEqual(round(records[j]["seconds"] * 1000), item["points"][-1][0])
        self.assertLess(item["points"][-1][1], 0)

    def test_corrupted_geometry_is_rejected(self):
        with OUT.open(encoding="utf-8") as f:
            e = json.loads(next(f))
        row = [8, min(p[1] for p in e["points"]), "pass"]
        for col in (0, 2, 5):
            with self.subTest(col=col):
                point = e["points"][0]
                saved = point[col]
                point[col] = 1 if col != 2 else 999999
                with tempfile.TemporaryDirectory() as d:
                    path = Path(d) / "one.jsonl"
                    path.write_text(json.dumps(e), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "Invalid time|Inconsistent side"):
                        attach({8: {"standard": [[e["seed"], row, row]]}}, path)
                point[col] = saved
