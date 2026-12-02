import unittest,csv
import v12_current_prices as p
from v12_model import fossil
class PriceTests(unittest.TestCase):
 def test_tax(self):
  g,d=p.ROAD['daily_30nov'];self.assertAlmostEqual((g+.273)*1.21,1.491);self.assertAlmostEqual((d+.179)*1.21,1.723)
 def test_snapshot(self):
  with open('v12_current_price_results.csv') as f:r=next(x for x in csv.DictReader(f) if x['snapshot']=='daily_30nov' and x['market']=='road_jet_marine' and x['case']=='evidence_residue_low_emissions')
  self.assertAlmostEqual(float(r['fossil_system_beur']),fossil({**p.road_prices(*p.ROAD['daily_30nov']),'aviation':p.JET,'shipping':p.MARINE})['fossil_system_beur']);self.assertAlmostEqual(float(r['savings_net_beur']),float(r['fossil_system_beur'])-float(r['lowcarbon_net_beur']))
