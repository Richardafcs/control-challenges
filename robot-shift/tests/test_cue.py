"""Check the two short films' clocks without a renderer or FFmpeg."""

import json
import unittest
from pathlib import Path

import numpy as np

from breakdown import cue
from cinema import echo
from cinema.verify import attacks


class ClockTests(unittest.TestCase):
    def test_contiguous_text(self):
        cue.verify()
        frames = [i for first, stop, _ in cue.CAPTIONS for i in range(first, stop)]
        self.assertEqual(frames, list(range(80 * 24)))
        self.assertEqual(cue.TOTAL - cue.END, 200)

    def test_original_camera_delivery(self):
        snapshot = Path(__file__).resolve().parents[1] / "docs" / "first-aim.json"
        p = json.loads(snapshot.read_bytes())
        indices = [cue.visit(i) for i in range(cue.FEED, cue.END)]
        self.assertEqual(sorted(set(indices)), list(range(26, 87)))
        self.assertEqual(sorted(indices), indices)
        decision = cue.visit(cue.PREDICT)
        self.assertEqual(p["command_index"], decision)
        self.assertAlmostEqual(decision / 100 - p["exposure_s"], 0.020)
        self.assertLess(p["command_s"], p["landing_s"])
        self.assertLess(p["landing_s"], p["hit_registered_s"])
        self.assertLess(p["hit_registered_s"], p["crossing_s"])
        self.assertLess(p["crossing_s"], p["trailing_edge_clear_s"])
        self.assertLessEqual(p["hit_registered_s"], (cue.visit(cue.TOUCH) - 2) / 100)
        self.assertLessEqual(p["trailing_edge_clear_s"], (cue.visit(cue.PASS) - 2) / 100)

    def test_echo_positions(self):
        self.assertEqual(echo.SIDES, (1, 0, 1, 0, 1))
        for row in (*echo.times(), *echo.cues()):
            ms = [round(1000 * t) for t in row]
            self.assertEqual([b - a for a, b in zip(ms, ms[1:])], [506, 464, 390, 498])

    def test_detect_late_foley(self):
        # A valid time tag on the clip cannot make up for a late sound.
        pcm = np.zeros((echo.RATE, 2), dtype=np.float32)
        t = 0.5
        with self.assertRaises(ValueError):
            attacks(pcm, [t])
        pcm[echo.RATE // 2 + 10] = 0.5
        self.assertEqual(attacks(pcm, [t]), [0])
        with self.assertRaises(ValueError):
            attacks(np.roll(pcm, 48 * 53, axis=0), [t])


if __name__ == "__main__":
    unittest.main()
