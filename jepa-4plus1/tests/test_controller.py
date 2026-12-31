"""Integrity checks against Copula Lab's unmodified public evaluator."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest

import numpy as np

import bench
from sim import eval as scorer
from eval import shifted
from pack import ROOT, compact

PINNED = {
    "sim/env.py": "ad1a6060f4bc2ea24db872dc6d1418c675d5f57c2caf3d7bb9cbf734038efc3e",
    "sim/eval.py": "6f3740baf475453aeda51557c1b79384bbcc02a669578e75a2e733d6894c985d",
    "sim/letters.py": "691b4fbf10f3208398852590bc8aff9b06dc1da3372dbb2dbc605254315b3cf5",
    "baseline/copula.py": "d2decf8e18c39ab21b444bcec97fbffa058d0111e15ff7cd9e7d589793a0e754",
    "assets/agilex_piper/piper.xml": "acda99733d0fc09ec8f750cf14dd8e1548414d4e51ec670c8ed88def3b410a97",
    "eval/shifted.py": "9e641fb33a0ad2b63bf11504e9ea26dbe73160ed05f230726a8da61b43f025aa",
}


class Integrity(unittest.TestCase):
    def test_public_files(self):
        for path, expected in PINNED.items():
            self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), expected, path)

    def test_raw_source(self):
        code = (ROOT/'sim/policy.py').read_bytes()
        self.assertEqual(compact((ROOT/'policy_readable.py').read_text()), code)
        self.assertLessEqual(len(code), 5000)
        tree = ast.parse(code)
        names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        names.update(v.name for n in ast.walk(tree) if isinstance(n, ast.Import) for v in n.names)
        self.assertEqual(names, {'numpy','math'})
        self.assertFalse({'exec', 'eval', 'open', '__import__'} &
                         {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)})

    def test_stock_and_shift(self):
        for task in bench.TASKS:
            raw = scorer.trial((task, 7, 'JEPA'))
            new = bench.run(task, 7)
            self.assertEqual(raw, {k:new[k] for k in raw})
            moved = shifted.run((task, 7, 5.0))
            new = bench.run(task, 7, shift=5.)
            self.assertEqual(moved.pop('offset_mm'), new['shifts_mm'])
            self.assertEqual(moved.pop('task'), task)
            self.assertEqual(moved, {k:new[k] for k in moved})
            self.assertTrue(raw['passed'] and moved['passed'])

    def test_force_and_timing(self):
        # Record every physics tick, not just the initial force vector.
        def trace(k,m,d,agent):
            f=d.xfrc_applied[19:23,:2]
            if f.any():
                samples.append((k, f.copy()))
        original = scorer.start, scorer.mj
        for seed in (20007, 20013):
            samples = []
            r = bench.run(bench.PUSH, seed, observe=trace)
            self.assertEqual(len(samples), 55)
            prior = np.stack([f for k,f in samples])
            ticks = [k for k,f in samples]
            for reverse in (False, True):
                samples = []
                h = bench.run(bench.PUSH, seed, force=2, reverse=reverse, observe=trace)
                self.assertEqual([k for k,f in samples],ticks)
                np.testing.assert_array_equal(np.stack([f for k,f in samples]),
                                              prior*[2, -2 if reverse else 2])
                self.assertEqual((r['item'], r['push_step']), (h['push_index'], h['impulse_tick']))
                self.assertTrue(h['passed'])
        self.assertEqual((scorer.start,scorer.mj),original)

    def test_development_cases(self):
        for seed, reverse, motion in ((20007, False, 'sweep'), (20013, False, 'via'),
                                      (20016, True, 'drag'), (20092, True, 'flip')):
            new = bench.run(bench.PUSH, seed, force=2, reverse=reverse)
            self.assertTrue(new['passed'],new)
            self.assertIn(motion, new['moves'])
            old = bench.run(bench.PUSH, seed, bench.Copula, force=2, reverse=reverse)
            self.assertFalse(old['passed'])
            self.assertEqual(old['force_N'], new['force_N'])
            self.assertEqual(old['push_step'], new['push_step'])
            self.assertEqual(old['push_index'], new['push_index'])
