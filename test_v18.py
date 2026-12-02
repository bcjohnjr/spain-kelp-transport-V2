import unittest
from pathlib import Path
import pandas as pd
class TestV18(unittest.TestCase):
 def setUp(self):
  self.p=Path(__file__).parent;self.h=pd.read_csv(self.p/'v18_harvester_energy.csv');self.d=pd.read_csv(self.p/'v18_utility_drones.csv').set_index('case');self.i=pd.read_csv(self.p/'v18_marine_automation.csv').iloc[0];self.s=pd.read_csv(self.p/'v18_scenarios.csv').set_index('case')
 def test_baseline(self):
  self.assertAlmostEqual(self.i.base_system_beur,self.s.loc['central','system_beur'],places=9)
 def test_annual_credit_once(self):
  self.assertAlmostEqual(self.d.loc['no_automation','system_fixed_design_beur']-self.i.base_system_beur,self.i.base_net_drone_credit_meur/1000,places=10);self.assertEqual(self.i.grid_extra_credit_meur,0)
 def test_harvest_ratio(self):
  self.assertAlmostEqual(self.h.iloc[2].relative_saving_pct,100*(1-self.h.iloc[2].mj_per_reference_cycle/self.h.iloc[0].mj_per_reference_cycle),places=9);self.assertLess(self.h.iloc[-1].relative_saving_pct,0)
 def test_drone_sensitivity(self):
  self.assertEqual(self.d.loc['zero_benefit_optimised','units_equivalent'],0);self.assertGreater(self.d.loc['inherited_optimum','net_saving_meur'],self.d.loc['half_benefit_optimised','net_saving_meur'])
 def test_primary_pair(self):
  self.assertEqual(len(self.s),74);self.assertTrue((self.s.allocation_share==.5).all());self.assertTrue((self.s.opportunity_eur_mwh==45).all())
