import csv,unittest,math
from pathlib import Path
from PIL import Image
from v14_model import solve
from v14_prices import conv
class TestV14(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.s={r['case']:r for r in csv.DictReader(open('v14_scenarios.csv'))};cls.c=cls.s['central'];cls.b=cls.s['central_reference'];cls.mc=list(csv.DictReader(open('v14_uncertainty.csv')));cls.p={r['case']:r for r in csv.DictReader(open('v14_price_results.csv'))}
 def f(self,k,r=None):return float((self.c if r is None else r)[k])
 def test_reproduction(self):self.assertAlmostEqual(self.f('system_beur'),54.1890945374,7);self.assertAlmostEqual(self.f('system_beur'),self.f('system_beur',self.s['v13_reproduction']),7)
 def test_pair(self):self.assertAlmostEqual(self.f('paired_saving_beur'),self.f('system_beur',self.b)-self.f('system_beur'),8);self.assertAlmostEqual(self.f('paired_emissions_delta_mt'),self.f('lifecycle_mt')-self.f('lifecycle_mt',self.b),8)
 def test_shared_power(self):self.assertAlmostEqual(self.f('electricity_twh'),self.f('gen_PV')+self.f('gen_Onshore wind')+self.f('smr_el_twh'),7)
 def test_power_boundary(self):self.assertAlmostEqual(self.f('all_electricity_twh'),self.f('electricity_twh')+self.f('htgr_electric_twh'),8);self.assertAlmostEqual(self.f('grid_generation_gross_twh')-self.f('steam_opportunity_twh'),self.f('electricity_twh'),8)
 def test_kelp_mass(self):self.assertAlmostEqual(self.f('kelp_dry_mt'),self.f('kelp_km2')*self.f('input_yield_dry')/10000,7);self.assertAlmostEqual(self.f('kelp_actual_eur_t'),1000*self.f('kelp_farm_beur')/self.f('kelp_dry_mt'),7)
 def test_vehicle_cost_once(self):self.assertAlmostEqual(self.f('vehicle_premia_beur'),self.f('vehicle_check_beur'),8);r,_,_=solve('test',car=5000,van=10000,bet_truck=100000,ers_truck=60000);self.assertAlmostEqual(r['system_beur'],self.f('system_beur',self.s['higher_vehicle_cost']),7)
 def test_vehicle_sensitivity(self):self.assertGreater(self.f('system_beur',self.s['vehicle_2.0']),self.f('system_beur',self.s['vehicle_1.5']))
 def test_sample(self):self.assertEqual(len(self.s),150);self.assertEqual(len(self.mc),160);self.assertEqual(sum(float(r['paired_saving_beur'])>0 and float(r['paired_emissions_delta_mt'])<0 for r in self.mc),3)
 def test_price(self):self.assertAlmostEqual(conv('jet',2.114),53.3990147,5);self.assertAlmostEqual(float(self.p['30 Nov local spot']['net_saving_beur']),3.6117988,5);self.assertGreater(float(self.p['30 Nov road + Aug-Oct alternative nonroad']['net_saving_beur']),0);self.assertLess(float(self.p['2025 harmonized alternative']['net_saving_beur']),0)
 def test_figures(self):
  for n in range(1,6):
   with Image.open(f'Fig{n}.tif') as im:self.assertEqual(im.mode,'RGB');self.assertEqual(round(im.info['dpi'][0]),600)
if __name__=='__main__':unittest.main()
