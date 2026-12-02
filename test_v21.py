import unittest
import pandas as pd
from pathlib import Path
R=Path(__file__).resolve().parent
class V21Tests(unittest.TestCase):
    def data(self,name):return pd.read_csv(R/name)
    def test_bunker_parity(self):
        d=self.data('v21_bunker_parity.csv'); self.assertEqual(len(d),2)
        q=d.jet_twh+d.marine_twh
        self.assertLess((d.partial_beur-d.residual_fossil_beur+q*d.average_equivalent_service_eur_mwh/1000-d.full_beur).abs().max(),1e-10)
        self.assertAlmostEqual(d.iloc[0].average_equivalent_service_eur_mwh,170.8858922775656,places=7)
    def test_truck_model_coefficient(self):
        d=self.data('v21_truck_screen.csv'); self.assertEqual(len(d),135); self.assertAlmostEqual(d.bev_kwh_km.max(),1.6); self.assertTrue(((d.bev_kwh_km-2.988*.53).abs()<1e-10).any()); self.assertLess((d.h2_break_even_eur_kg*d.h2_kg_km-d.bev_energy_eur_km).abs().max(),1e-10)
        h=self.data('v21_hvo_truck_screen.csv'); self.assertEqual(len(h),60); self.assertLess((h.bev_kwh_km*h.el_eur_kwh-h.bev_energy_eur_km).abs().max(),1e-10)
    def test_wet_dry_conversion(self):
        d=self.data('v21_kelp_evidence.csv'); self.assertEqual(len(d),9); self.assertTrue(d.not_measured_dry_yield.all()); self.assertLess((d.wet_t_ha_yr*d.assumed_dry_mass_fraction-d.derived_dry_t_ha_yr).abs().max(),1e-10)
        self.assertAlmostEqual(d.query('wet_t_ha_yr==200 and assumed_dry_mass_fraction==0.13').iloc[0].derived_dry_t_ha_yr,26)

        self.assertAlmostEqual(d.query("wet_t_ha_yr==200 and assumed_dry_mass_fraction==0.10").iloc[0].derived_dry_t_ha_yr,20)
        self.assertAlmostEqual(d.query("wet_t_ha_yr==124 and assumed_dry_mass_fraction==0.103").iloc[0].derived_dry_t_ha_yr,12.772)
        self.assertEqual(set(d.species),{"Macrocystis pyrifera"})
