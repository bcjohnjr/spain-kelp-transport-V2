import csv,unittest,math
from pathlib import Path
from v11_model import B,A,restoration,run,water
ROOT=Path(__file__).resolve().parent
class TestV11(unittest.TestCase):
    def test_zero_restoration(self):
        self.assertTrue(all(v==0 for v in restoration(B,A,'bamboo',15).values()))
    def test_no_residue_diversion(self):
        self.assertTrue(all(v==0 for v in restoration({**B,'restoration_rate':10},A,'residue',15).values()))
    def test_stock_flow(self):
        z=restoration({**B,'restoration_rate':10},A,'bamboo',18)
        self.assertAlmostEqual(z['restoration_char_stock_t_t']*18,10)
        self.assertAlmostEqual(z['restoration_char_t_t']*18*20,10)
        self.assertGreater(z['restoration_cost_eur_t'],0)
        self.assertAlmostEqual(z['restoration_n_kg_t']*18*20,40)
    def test_pv_water(self):
        wc,n,p,g=water(B,A,'solar');self.assertAlmostEqual(n,3.4);self.assertGreater(p,0);self.assertGreater(wc,0)
        self.assertAlmostEqual(p+n,water(B,A,'nuclear')[1])
    def test_restoration_ledgers(self):
        with (ROOT/'v11_restoration_scenarios.csv').open() as f: rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),36)
        for r in rows:
            self.assertLessEqual(float(r['total_external_char_mt']),.6+1e-8)
            self.assertLessEqual(float(r['land_ha']),100000+1e-5)
            self.assertLessEqual(float(r['irrigation_mm3']),500+1e-5)
            self.assertAlmostEqual(float(r['restoration_char_stock_mt']),float(r['restoration_char_mt'])*20,places=7)
            for e in ('n','p','k'):self.assertAlmostEqual(float(r[e+'_balance_kt']),0,places=7)
    def test_same_feedstock(self):
        with (ROOT/'v11_additional_cases.csv').open() as f: rows={r['case']:r for r in csv.DictReader(f)}
        self.assertAlmostEqual(float(rows['residue_FT_unconstrained_char']['residue_mt']),float(rows['residue_HTL_unconstrained_char']['residue_mt']),places=7)
    def test_mc_count(self):
        with (ROOT/'v11_monte_carlo.csv').open() as f: rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),120)
if __name__=='__main__':unittest.main()
