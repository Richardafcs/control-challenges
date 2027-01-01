"""Small physical and counterfactual checks. Run from the project root."""

import unittest
from dataclasses import fields

import numpy as np

from run import audit_pairs, simulate
from scenes import TASKS, Layout, trial
from scenes import Test as Case


class Idle:
    def __init__(self, layout, home, masked):
        self.home = home

    def step(self, t, reading):
        return self.home


class ShiftTests(unittest.TestCase):
    def test_observations_and_twin_layouts(self):
        self.assertEqual([f.name for f in fields(Layout)], ["task", "stations", "target"])
        for task in TASKS:
            for stress in (False, True):
                a, h, m, d, home = trial(Case(task, 42, False, stress))
                b, j, n, e, rest = trial(Case(task, 42, True, stress))
                self.assertEqual((a, home), (b, rest))
                for field in ["qpos", "qvel", "ctrl", "geom_xpos", "geom_xmat"]:
                    np.testing.assert_array_equal(getattr(d, field), getattr(e, field))
                for field in ["geom_type", "geom_size", "geom_bodyid"]:
                    np.testing.assert_array_equal(getattr(m, field), getattr(n, field))
                diff = {k for k in h if h[k] != j[k]}
                self.assertEqual(diff, {{"weigh": "heavy", "gate": "lever", "beam": "kick"}[task]})
                if task == "beam":
                    self.assertEqual(h["kick"], -j["kick"])
                if task == "gate":
                    self.assertLess(min(h["lever"], j["lever"]), 1)
                    self.assertGreater(max(h["lever"], j["lever"]), 1)
                if task == "weigh":
                    np.testing.assert_allclose(m.body_mass[-2:], n.body_mass[-2:][::-1])

    def test_replay_observer_and_reversed_packets(self):
        for task in TASKS:
            case = Case(task, 10)
            ref = simulate(case)
            self.assertTrue(ref["passed"], ref)
            frames = []
            reread = simulate(case, observe=lambda k, *args, frames=frames: frames.append(k))
            self.assertEqual(frames, list(range(1 + round(ref["seconds"] * 100))))
            self.assertEqual(ref, reread)
            self.assertEqual(ref, simulate(case, permuted=True))

    def test_blind_failures_are_physical(self):
        failures = {}
        for task in TASKS:
            failures[task] = {
                simulate(Case(task, 4, f, True), masked=True)["reason"] for f in (False, True)
            }
        self.assertEqual(
            failures,
            {"gate": {"jam", "overtravel"}, "weigh": {"pass", "wrong_box"}, "beam": {"end_stop"}},
        )

    def test_no_free_win(self):
        for task in TASKS:
            self.assertFalse(simulate(Case(task, 2), controller=Idle)["passed"])

    def test_forbidden_contacts_in_both_directions(self):
        for task, a, b, reason in [
            ("weigh", "L8", "box1", "wrong_contact"),
            ("gate", "cargo", "barrier", "jam"),
            ("beam", "orb", "end0", "end_stop"),
            ("beam", "L7", "orb", "wrong_contact"),
            ("beam", "L7", "pad1", "wrong_contact"),
            ("gate", "Rlink5", "table", "arm_collision"),
        ]:
            lyt, _, m, _, _ = trial(Case(task, 1))
            pairs = audit_pairs(m, lyt)
            x, y = m.geom(a).id, m.geom(b).id
            self.assertEqual(pairs[x, y], reason)
            self.assertEqual(pairs[y, x], reason)
            self.assertTrue(
                m.geom_contype[x] & m.geom_conaffinity[y] or m.geom_contype[y] & m.geom_conaffinity[x]
            )

    def test_bad_setpoint(self):
        class Bad(Idle):
            def step(self, t, reading):
                return [(0, 0, float("nan"), 0)] * 2

        with self.assertRaises(ValueError):
            simulate(Case("gate", 2), controller=Bad)

    def test_the_push_is_unpredictable_until_delayed_feedback_arrives(self):
        def collect(flip):
            obs = []
            case = Case("beam", 4, flip, True)
            simulate(case, observe=lambda k, l, m, d, c, r, h: obs.append((r, c.theta)))
            return obs, trial(case)[1]

        a, h = collect(False)
        b, _ = collect(True)
        cut = h["kick_tick"] + h["lag"] + 1
        self.assertEqual(a[:cut], b[:cut])
        self.assertNotEqual(a[cut : cut + 10], b[cut : cut + 10])


if __name__ == "__main__":
    unittest.main()
