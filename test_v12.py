import csv,unittest,math
from pathlib import Path
import v12_model as m
ROOT=Path(__file__).parent
class V12Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with (ROOT/'v12_scenarios.csv').open() as f:cls.rows={r['case']:r for r in csv.DictReader(f)}
 def test_service(self):
  d,_=m.demand()
  for p in (m.PRICE25,m.PRICE_SHOCK):
   f=m.fossil(p)
   for k in p:self.assertAlmostEqual(d[k],f['fuel_'+k+'_twh']+(f['fossil_wind_twh'] if k=='shipping' else 0))
   self.assertAlmostEqual(f['fossil_rail_beur'],d['rail_el']*.1)
 def test_common_boundary(self):
  self.assertAlmostEqual(m.fossil(m.PRICE25,common=50)['fossil_system_beur']-m.fossil(m.PRICE25)['fossil_system_beur'],50)
 def test_parity(self):
  for k in ('evidence_residue_cost','evidence_residue_low_emissions'):
   r=self.rows[k];mult=float(r['price_multiplier_parity']);self.assertAlmostEqual(m.fossil({k:v*mult for k,v in m.PRICE25.items()})['fossil_system_beur'],float(r['system_beur']))
 def test_nutrient_balance(self):
  for r in self.rows.values():
   for k in ('n','p','k'):self.assertGreaterEqual(float(r[k+'_balance_kt']),-1e-6)
 def test_coverage(self):
  r=self.rows['evidence_residue_low_emissions'];self.assertGreater(float(r['measured_n_coverage_mt']),0);self.assertLess(float(r['measured_n_coverage_mt']),float(r['residue_mt']));self.assertEqual(float(r['bamboo_mt']),0)
 def test_equal_feedstock(self):
  self.assertAlmostEqual(float(self.rows['equal_mass_HTL']['residue_mt']),float(self.rows['equal_mass_FT']['residue_mt']))
 def test_ledger(self):
  for r in self.rows.values():
   self.assertAlmostEqual(float(r['system_beur'])+float(r['co_product_credit_beur']),float(r['gross_no_coproduct_credit_beur']))
   self.assertAlmostEqual(float(r['system_beur'])-float(r['matched_petroleum_2025_beur']),float(r['delta_vs_petroleum_2025_beur']))
 def test_ensemble(self):
  with (ROOT/'v12_uncertainty.csv').open() as f:rows=list(csv.DictReader(f))
  self.assertEqual(len(rows),120);self.assertTrue(all(math.isfinite(float(r['system_beur'])) for r in rows))
if __name__=='__main__':unittest.main()
