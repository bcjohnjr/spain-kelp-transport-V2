import unittest
import numpy as np
from v24_petroleum import calculate
class PeakPrices(unittest.TestCase):
    def test_reconciles(self):
        d,m=calculate(); self.assertAlmostEqual(d.iloc[0].fossil_system_beur,39.86096713233178); self.assertAlmostEqual(d.iloc[2].fossil_system_beur,66.31198707864003)
    def test_road_only(self):
        d,_=calculate();self.assertGreater(d.iloc[1].saving_no_credit_beur,0);self.assertEqual(d.iloc[1].price_aviation_eur_mwh,d.iloc[0].price_aviation_eur_mwh)
    def test_persistence(self):
        _,m=calculate();self.assertEqual(sum(np.isclose(m.saving_beur,0)),3);self.assertEqual(sum(np.isclose(m.saving_no_credit_beur,0)),3)
