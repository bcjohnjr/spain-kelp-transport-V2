import unittest, math
import pandas as pd
import v17_retention as m
class Retention(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.r=pd.read_csv('v17_retention.csv');cls.u=pd.read_csv('v17_uncertainty.csv');cls.w=pd.read_csv('v17_water.csv');cls.mo=pd.read_csv('v17_water_monthly.csv');cls.c=pd.read_csv('v17_carbon_cash.csv')
 def test_fleet(self):
  self.assertEqual(len(m.UNITS),7);self.assertAlmostEqual(m.GW,7.123);self.assertAlmostEqual(m.GROSS,54.9097824,places=5)
 def test_allocation(self):
  for df in (self.r,self.u):
   self.assertTrue(((df.existing_transport_electric_twh+df.existing_steam_el_loss_twh)<=df.retained_gross_twh*df.allocation_share+1e-8).all());self.assertTrue(((df.remaining_grid_twh+df.existing_transport_electric_twh+df.existing_steam_el_loss_twh-df.retained_gross_twh).abs()<1e-8).all())
 def test_zero_share_regression(self):
  self.assertAlmostEqual(self.r.iloc[0].system_beur,54.18909455,places=5)
 def test_steam_bound(self):
  self.assertTrue((self.r.existing_steam_twh<=self.r.h2_kt*.008*.25+1e-8).all());self.assertTrue((self.u.existing_steam_twh<=self.u.h2_kt*.008*.25+1e-8).all())
 def test_bunker_cost_scope(self):
  f=self.r[self.r.partial_bunker];self.assertTrue((f.bunker_jet_fossil_twh>0).all());self.assertTrue((f.bunker_marine_fossil_twh>0).all());self.assertTrue((f.lifecycle_mt>40).all());self.assertTrue(f[f.benchmark==m.P25].saving_nov_beur.isna().all())
 def test_water_balance(self):
  for _,g in self.mo.groupby('case'):
   for i,z in enumerate(g.itertuples()):self.assertAlmostEqual(z.gate_m3+.995*g.iloc[(i-1)%12].storage_m3-z.storage_m3,z.field_m3/.9,places=6)
 def test_water_matched(self):
  w=self.w.set_index('case');self.assertAlmostEqual(w.loc['Vandellos_MED_matched_RO','field_mm3'],w.loc['Vandellos_warm_RO','field_mm3'],places=9);self.assertGreater(w.loc['Vandellos_MED_matched_RO','delivered_eur_m3'],w.loc['Vandellos_warm_RO','delivered_eur_m3'])
 def test_ensemble(self):
  self.assertEqual(len(self.u),160);self.assertTrue((self.u.paired_saving_beur>0).all());self.assertTrue((self.u.saving_nov_beur<0).all())
 def test_carbon_separate(self):
  self.assertTrue(((self.c.petroleum_cash_beur-self.c.integrated_cash_beur-self.c.conditional_cash_saving_beur).abs()<1e-9).all());self.assertTrue(self.c.not_statutory_liability.all())
if __name__=='__main__':unittest.main()
