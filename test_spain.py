import json,unittest,math,csv
from spain_htl import A, ROOT, physics, inventory,run_case
class TestSpain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r={r['case']:r for r in json.loads((ROOT/'spain_results.json').read_text())}
    def test_legacy_reproduction(self):
        base=json.loads((ROOT/'legacy_sweetspot_results.json').read_text())['detail']['sweet_spot'];self.assertAlmostEqual(self.r['original']['system_beur'],base['system_beur'],places=8);self.assertAlmostEqual(self.r['original']['supplier_beur'],base['supplier_beur'],places=8)
    def test_feedstock_conservation(self):
        with (ROOT/'spain_crop_allocations.csv').open() as f:
            vals={}
            for i in csv.DictReader(f):
                k=(i['case'],i['stream']);old,cap=vals.get(k,(0,float(i['available_mt'])));vals[k]=(old+float(i['selected_mt']),cap)
        for used,cap in vals.values(): self.assertGreaterEqual(used,-1e-8);self.assertLessEqual(used,cap+1e-8)
    def test_all_cases(self):
        for k,r in self.r.items():
            with self.subTest(case=k):
                self.assertLessEqual(r['selected_mt'],r['available_mt']+1e-7);self.assertGreaterEqual(r['fuel_twh'],0);self.assertAlmostEqual(r['selected_mt'],r['soec_mt']+r['pyro_mt']);self.assertAlmostEqual(r['fuel_twh'],r['fuel_mt']*A['fuel_lhv_mj_kg']/3.6);self.assertAlmostEqual(r['carbon_mt'],r['pyro_mt']*(r['hydrogen_kt']/max(r['selected_mt'],1e-30))*A['carbon_kg_kg_h2']/1000);self.assertAlmostEqual(r['system_saving_oct2026_beur'],r['fossil_oct2026_beur']-r['system_beur']);self.assertAlmostEqual(r['saving_vs_matched_no_crop_beur'],self.r['matched_no_crop']['system_beur']-r['system_beur']);self.assertAlmostEqual(r['reactor_thermal_twh'],r['crop_electricity_twh']/A['electric_efficiency']+r['process_heat_twh']/A['heat_delivery_efficiency']);self.assertAlmostEqual(r['lifecycle_mt'],r['fossil_lifecycle_mt']*(1-r['reduction_pct']/100));self.assertGreaterEqual(r['gas_twh'],0)
    def test_gas_stoichiometry(self): self.assertGreaterEqual(A['gas_mwh_kg']*1000/A['methane_lhv_kwh_kg'],4);self.assertEqual(A['carbon_kg_kg_h2'],3)
    def test_gas_price_switch(self): self.assertGreater(self.r['gas_low']['pyro_mt'],0);self.assertAlmostEqual(self.r['gas_high']['pyro_mt'],0);self.assertAlmostEqual(self.r['soec_only']['gas_twh'],0)
    def test_no_double_count(self):
        for k,r in self.r.items():
            if k not in ('original','retained_FT_nonoverlap_hypothetical'):self.assertEqual(r['fuels_twh']['residue_FT'],0)
    def test_carbon_oxidation(self): self.assertGreater(self.r['carbon_oxidation']['crop_partial_co2_mt'],self.r['pyro_only']['crop_partial_co2_mt']);self.assertAlmostEqual(self.r['carbon_oxidation']['system_beur'],self.r['pyro_only']['system_beur'])
    def test_bounds_and_drought(self): self.assertGreater(self.r['gross_upper_bound']['selected_mt'],self.r['central']['selected_mt']);self.assertLess(self.r['strict']['selected_mt'],self.r['central']['selected_mt']);self.assertAlmostEqual(self.r['drought_60pct']['available_mt'],.6*self.r['central']['available_mt']);self.assertLessEqual(self.r['reactor_cap_1gw']['reactor_gwth'],1+1e-8)
    def test_matched_comparison(self): self.assertLess(self.r['central']['system_beur'],self.r['matched_no_crop']['system_beur']);self.assertGreater(self.r['central']['system_beur'],self.r['original']['system_beur']);self.assertLess(self.r['central']['system_beur'],self.r['central']['fossil_oct2026_beur']);self.assertGreater(self.r['central']['supplier_beur'],self.r['central']['fossil_2025_beur'])
    def test_soil_balance(self):
        for r in self.r.values():
            for k in ('n','p','k'):
                self.assertAlmostEqual(r['soil_'+k+'_balance_kt'],0,places=7)
                self.assertGreaterEqual(r['soil_'+k+'_mineral_kt'],0)
                self.assertAlmostEqual(r['soil_'+k+'_export_kt'],sum(r['soil_'+k+'_'+v+'_kt'] for v in ('aqueous','hydrochar','biochar','seaweed','mineral')),places=7)
    def test_fossil_carbon_no_credit(self):
        a=self.r['central']; b=self.r['soil_fossil_carbon_experimental']; self.assertAlmostEqual(b['fossil_carbon_soil_mt'],b['carbon_mt']); self.assertAlmostEqual(a['system_beur'],b['system_beur']); self.assertAlmostEqual(a['soil_soc_proxy_remaining_mt'],b['soil_soc_proxy_remaining_mt'])
        for r in self.r.values(): self.assertAlmostEqual(r['carbon_mt'],r['fossil_carbon_soil_mt']+r['fossil_carbon_sold_mt']+r['fossil_carbon_managed_other_mt'])
    def test_soc_proxy(self):
        self.assertAlmostEqual(self.r['soil_soc_proxy']['soil_soc_proxy_remaining_mt'],0,places=8)
        self.assertLessEqual(self.r['soil_soc_proxy_limited_char']['soil_external_biochar_mt'],.15+1e-8)
        self.assertLess(self.r['soil_soc_proxy_limited_char']['selected_mt'],self.r['central']['selected_mt'])
    def test_nutrient_stress(self):
        self.assertGreater(self.r['soil_no_recovery']['soil_mineral_cost_meur'],self.r['central']['soil_mineral_cost_meur'])
        self.assertGreater(self.r['soil_mineral_emissions']['lifecycle_mt'],self.r['central']['lifecycle_mt'])
if __name__=='__main__':unittest.main(verbosity=2)
