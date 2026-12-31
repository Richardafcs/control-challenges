import unittest
from summarize import lower_bound, mcnemar, paired, quantiles


class Reporting(unittest.TestCase):
    def test_binomial_bound(self):
        self.assertEqual(lower_bound(0,1000),0.)
        self.assertAlmostEqual(lower_bound(1000,1000)**1000,.005,places=12)
        self.assertAlmostEqual(lower_bound(1,2),1-(1-.005)**.5,places=13)
        self.assertAlmostEqual(lower_bound(1,100),1-(1-.005)**.01,places=13)
        self.assertLess(lower_bound(990,1000),.99)

    def test_exact_pairs(self):
        self.assertEqual(mcnemar(0,0),1.)
        self.assertEqual(mcnemar(6,0),.03125)
        self.assertEqual(mcnemar(1,7),18/256)
        self.assertEqual(mcnemar(4,4),1.)
        self.assertEqual(mcnemar(3,9),mcnemar(9,3))

    def test_integrity(self):
        r=dict(seed='17',mode='double',task='jepa_perturb',impulse_tick=7,origin_mm=[1,2,3],
               force_N=[0,1],item=0,passed=False,reason='timeout')
        with self.assertRaises(ValueError):
            paired([r],[dict(r,force_N=[0,-1])])
        self.assertEqual(paired([r],[r])['neither'],1)
        self.assertEqual(quantiles(list(range(1,101)))['p95'],95)
