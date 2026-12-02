import unittest
import numpy as np
import v23_balances as v
class TestV23(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.n,cls.c=v.balances()
    def test_npk_closure(self):self.assertTrue(np.allclose(self.n.residual_kt,0,atol=1e-9))
    def test_retained_carbon_closure(self):self.assertTrue(np.allclose(self.c.proxy_residual_mt_c,0,atol=1e-9))
    def test_reference_carbon(self):
        c=self.c.iloc[0];self.assertAlmostEqual(c.external_biochar_dry_mt,.4738948585771875);self.assertAlmostEqual(c.retained_proxy_target_mt_c,.5485599649125);self.assertEqual(c.methane_pyrolysis_solid_c_mt,0)
