import unittest
import pandas as pd
from pathlib import Path
R=Path(__file__).resolve().parent
class V20Test(unittest.TestCase):
 def data(self,name):return pd.read_csv(R/name)
 def test_no_drone_and_prior_allocation(self):
  for new,old,n in [('v20_scenarios.csv','v18_scenarios.csv',74),('v20_uncertainty.csv','v17_uncertainty.csv',160),('v20_retention.csv','v17_retention.csv',21)]:
   a=self.data(new).set_index('case');b=self.data(old).set_index('case');self.assertEqual(len(a),n);self.assertTrue(a.drones_net_beur.eq(0).all());self.assertLess((a.system_beur-b.system_beur+b.drones_net_beur).abs().max(),1e-7);self.assertLess((a.lifecycle_mt-b.lifecycle_mt).abs().max(),1e-7);self.assertLess((a.reference_beur-a.system_beur-a.paired_saving_beur).abs().max(),1e-8)
 def test_primary_ensemble(self):
  a=self.data('v20_uncertainty.csv');self.assertEqual(a.paired_saving_beur.gt(0).sum(),160);self.assertEqual(a.paired_emissions_delta_mt.gt(0).sum(),156);self.assertEqual(a.system_beur.lt(57.800893).sum(),0)
 def test_prices(self):
  c=self.data('v20_scenarios.csv').query("case=='central'").iloc[0];p=self.data('v20_price_results.csv');self.assertLess((p.fossil_system_beur-c.system_beur-p.net_saving_beur).abs().max(),1e-8)
 def test_import_formula(self):
  a=self.data('v20_import_screen.csv');self.assertEqual(len(a),96);self.assertTrue(a.screen_not_full_reoptimization.all());self.assertLess((a.import_twh-a.baseline_fossil_twh*a.service_fraction/a.relative_engine_efficiency).abs().max(),1e-9);self.assertLess((a.petroleum_beur-a.system_beur-a.net_saving_beur).abs().max(),1e-8)
 def test_hydrogen_and_hvo(self):
  a=self.data('v20_truck_screen.csv');self.assertLess((a.h2_break_even_eur_kg*a.h2_kg_km-a.bev_energy_eur_km).abs().max(),1e-10);b=self.data('v20_hvo_truck_screen.csv');self.assertLess((b.hvo_energy_eur_km-b.hvo_eur_mwh*b.diesel_equiv_kwh_km/1000).abs().max(),1e-10)
