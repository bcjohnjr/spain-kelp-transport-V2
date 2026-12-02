import csv,unittest
from pathlib import Path
from PIL import Image
from v15_model import run_pair
class TestV15(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with open('v15_uncertainty.csv',newline='') as f:cls.rows=list(csv.DictReader(f))
  with open('v15_kelp_ci.csv',newline='') as f:cls.cases=list(csv.DictReader(f))
 def test_counts(self):
  self.assertEqual(len(self.rows),160)
  self.assertEqual(sum(float(r['paired_saving_beur'])>0 for r in self.rows),160)
  self.assertEqual(sum(float(r['paired_emissions_delta_mt'])>0 for r in self.rows),157)
  self.assertEqual(sum(float(r['system_beur'])<57.800893 for r in self.rows),0)
 def test_optimistic(self):
  c=self.cases[0];self.assertAlmostEqual(float(c['system_beur']),54.1890945374,7);self.assertLess(float(c['system_beur']),min(float(r['system_beur']) for r in self.rows));self.assertEqual(c['input_kelp_lp_dynamic'],'True')
 def test_objective_correction(self):
  self.assertEqual(sum(abs(float(r['system_beur'])-float(r['v14_cost_beur']))>1e-8 for r in self.rows),2)
  self.assertTrue(all(r['input_kelp_lp_dynamic']=='True' for r in self.rows))
  self.assertEqual([float(r['input_kelp_ci']) for r in self.cases],[22.,14.,32.])
 def test_pair_arithmetic(self):
  for r in self.rows+self.cases:
   self.assertAlmostEqual(float(r['reference_beur'])-float(r['system_beur']),float(r['paired_saving_beur']),8)
   self.assertAlmostEqual(float(r['lifecycle_mt'])-float(r['reference_mt']),float(r['paired_emissions_delta_mt']),8)
 def test_graphical_abstract(self):
  with Image.open('Graphical_Abstract_V20.tif' if Path('Graphical_Abstract_V20.tif').exists() else ('Graphical_Abstract_V18.tif' if Path('Graphical_Abstract_V18.tif').exists() else 'Graphical_Abstract.tif')) as im:
   self.assertEqual(im.mode,'RGB');self.assertEqual(round(im.info['dpi'][0]),600)
if __name__=='__main__':unittest.main()
