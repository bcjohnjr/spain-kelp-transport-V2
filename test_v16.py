import unittest, csv
from v16_benefits import solve,read,BASE
class TestV16(unittest.TestCase):
 def test_monthly_heat_balance(self):
  for x in read('v16_monthly.csv'):
   self.assertAlmostEqual(float(x['eligible_mwh']),sum(float(x[k]) for k in ('greenhouse_mwh','prawn_mwh','dryer_mwh','med_mwh','rejected_mwh')),places=6)
 def test_water_balance(self):
  for x in read('v16_food_water.csv'):
   m=[r for r in read('v16_monthly.csv') if r['case']==x['case']]; self.assertAlmostEqual(float(x['med_mm3'])*1e6,sum(float(r['food_water_m3'])+float(r['field_water_m3'])/float(x['delivery_eff'])+float(r['storage_m3'])*float(x['storage_loss']) for r in m),places=4)
 def test_idle_dryers(self):
  a,_=solve('a'); b,_=solve('b',dryer_fraction=0);self.assertGreater(b['farm_delivered_mm3'],a['farm_delivered_mm3']);self.assertAlmostEqual(b['dryer_heat_gwh'],0)
 def test_food_no_field(self):
  a,_=solve('a',max_field_ha=0);self.assertAlmostEqual(a['farm_delivered_mm3'],0);self.assertAlmostEqual(a['hempseed_t'],0);self.assertAlmostEqual(a['med_mm3'],a['internal_mm3']);self.assertGreater(a['vegetables_t'],0)
 def test_allocation_exclusive(self):
  a,_=solve('a','bamboo');self.assertEqual(a['hempseed_t'],0);self.assertGreater(a['bamboo_dry_t'],0)
 def test_finance_credit_replacement(self):
  for x in read('v16_benefits.csv'):
   self.assertAlmostEqual(float(x['optional_consolidated_financial_beur']),float(x['transport_cost_beur'])+float(x['legacy_cascade_credit_removed_beur'])-float(x['ancillary_net_beur']),places=9)
 def test_ensemble_retained(self):
  r=read('v16_transport_ensemble_benefits.csv');self.assertEqual(len(r),320);self.assertTrue(all(float(x['saving_beur'])<0 for x in r));self.assertTrue(all(0<float(x['ghg_reduction_pct'])<100 for x in r))
 def test_capacity_bounds(self):
  for x in read('v16_food_water.csv'):
   self.assertLessEqual(float(x['storage_peak_mm3']),float(x['store_m3_hub'])*float(x['hubs'])/1e6+1e-8);self.assertLessEqual(float(x['med_capacity_m3_day']),float(x['med_m3_day_hub'])*float(x['hubs'])+1e-6)
if __name__=='__main__':unittest.main()
