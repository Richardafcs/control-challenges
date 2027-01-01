"""End-to-end invariants for observation, dynamics, transfer and scoring."""

import itertools
import unittest
from dataclasses import fields

import numpy as np

from rally.audit import pair
from rally.camera import BACK, Camera
from rally.challenge import draw_pairs
from rally.plant import Plant
from rally.player import Player, see
from rally.run import margin, simulate
from rally.scene import Case, draw
from rally.spec import ACCEL, DT, GATE_HALF, HEIGHT, MASS, WIDTH, G, H, R, View
from rally.study import Playback, Recorded
from viewer.rally_export import compress, decode


class RallyTests(unittest.TestCase):
    def test_identical_opening_opposite_jets(self):
        a, b = [draw(Case(12, "shift", f)) for f in (False, True)]
        for k in fields(a):
            if k.name != "jets":
                self.assertEqual(getattr(a, k.name), getattr(b, k.name))
        np.testing.assert_array_equal(a.jets, -np.array(b.jets))
        self.assertEqual(a.jets, draw(Case(12, "shift", False, 24)).jets[:8])
        self.assertEqual(
            set(View.__annotations__), {"time", "stamp", "images", "reference", "velocity", "measured"}
        )

    def test_deterministic_batch_and_validation(self):
        sample = draw_pairs(3, 0, "stress", 8)
        self.assertEqual(sample, draw_pairs(3, 0, "stress", 8))
        self.assertEqual(len({c.seed for c in sample}), 3)
        for a, b in zip(sample[::2], sample[1::2]):
            self.assertEqual(a.seed, b.seed)
            self.assertTrue(b.flip and not a.flip)
            self.assertGreaterEqual(a.seed, 2**46)
        for goal in (0, 65):
            with self.assertRaises(ValueError):
                draw(Case(10, goal=goal))

    def test_command_divergence_follows_visible_wind(self):
        x, y = [simulate(Case(14, "stress", f), Player) for f in (False, True)]
        result = pair((x, y))
        self.assertIsNotNone(result["gust_s"])
        self.assertGreaterEqual(result["frame_ms"], 20)
        self.assertGreaterEqual(result["action_ms"], result["frame_ms"])
        self.assertLessEqual(result["action_ms"], 100)
        self.assertGreater(result["A"]["ball"]["n"], result["A"]["frames"] * 0.8)

    def test_camera_geometry_and_lossless_replay(self):
        env = draw(Case(3))
        eye = Camera(env)
        p = Plant(env.start)
        loc = (*p.p, *env.gate(0))
        img = eye.frame(0, loc, p.measure())
        self.assertEqual(img.shape, (2, HEIGHT, WIDTH, 3))
        self.assertFalse(img.flags.writeable)
        for channel in img:
            np.testing.assert_array_equal(channel, decode(compress(channel)))
        pos, gate = see(img)
        np.testing.assert_allclose(pos, loc[:3], atol=0.004)
        np.testing.assert_allclose(gate, loc[3:], atol=0.004)
        self.assertEqual(see(np.zeros_like(img)), (None, None))

    def test_sparse_images_include_empty_and_long_spans(self):
        rng = np.random.default_rng(24)
        for pixels in (
            BACK,
            np.full_like(BACK, 255),
            rng.integers(0, 256, size=BACK.shape, dtype=np.uint8),
        ):
            np.testing.assert_array_equal(decode(compress(pixels)), pixels)
        self.assertEqual(compress(BACK), "")

    def test_motor_bounds_and_invalid_values(self):
        r = Plant(draw(Case(11)).start)
        for command in (np.zeros(4), [[np.inf] * 5] * 2, [[0] * 5, [0] * 4]):
            with self.assertRaises(ValueError):
                r.command(command)
        r.command(np.full((2, 5), 100.0))
        np.testing.assert_allclose(r.vel, np.tile(np.multiply(ACCEL, DT), (2, 1)))
        np.testing.assert_allclose(np.linalg.norm(r.measure()[:, 3:], axis=1), 1.0, atol=1e-7)

    def test_swept_finite_radius_gate(self):
        scene = draw(Case(11))
        t = 0.42
        y, z = scene.gate(t)
        self.assertGreater(margin(scene, t, 0, y, z, 1, 0, 0), 0)
        # A centre point fits here but the trailing hemisphere clips an edge.
        self.assertLess(margin(scene, t, 0, y + scene.window[0] - R / 2, z, 1, 0, 0), 0)
        self.assertLess(margin(scene, t, GATE_HALF + R + 0.0002, y, z + scene.window[1], -0.7, 0, 0), 0)
        self.assertEqual(margin(scene, t, 0.1, y, z + 1, 1, 0, 0), float("inf"))
        for u in np.linspace(-0.017, 0.017, 15):
            x0, y0, z0 = u, y - 0.020, z + 0.015
            vx, vy, vz = 1.0, 0.2, -0.67
            bound = margin(scene, t, x0, y0, z0, vx, vy, vz)
            for h in np.linspace(0, H, 25):
                gy, gz = scene.gate(t + h)
                xx = max(0, abs(x0 + h * vx) - GATE_HALF)
                radius = max(0.0, R**2 - xx**2) ** 0.5
                actual = (
                    min(
                        scene.window[0] - abs(y0 + vy * h - gy), scene.window[1] - abs(z0 + vz * h - gz)
                    )
                    - radius
                )
                self.assertLessEqual(bound, actual + 1e-10)

    def test_every_counted_transfer_and_impulse(self):
        log = []
        r = simulate(Case(3), Player, log=log)
        self.assertTrue(r["passed"])
        self.assertEqual([e["kind"] for e in log], ["hit"] + ["clear", "wind", "hit"] * 8 + ["end"])
        hits = [e for e in log if e["kind"] == "hit"]
        self.assertEqual((r["returns"], r["cleared"], r["completed"]), (9, 8, 8))
        self.assertTrue(all(x["side"] != y["side"] for x, y in itertools.pairwise(hits)))
        for h in hits:
            self.assertGreater(h["impulse"], 0)
            self.assertLess(abs(h["gap"]), 0.006)
            expected = h["incoming"] + np.array(h["normal"]) * h["impulse"] / MASS - [0, 0, G * H]
            np.testing.assert_allclose(h["outgoing"], expected, atol=1e-10)

    def test_control_tape_is_valid_only_under_original_wind(self):
        c = Case(3, "stress")
        p = Recorded()
        original = simulate(c, lambda: p)
        exact = simulate(c, lambda: Playback(p.tape))
        switched = simulate(Case(3, "stress", True), lambda: Playback(p.tape))
        self.assertEqual(original, exact)
        self.assertTrue(original["passed"])
        self.assertFalse(switched["passed"])
        self.assertGreaterEqual(switched["cleared"], 1)


if __name__ == "__main__":
    unittest.main()
