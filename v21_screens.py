"""V21 arithmetic extensions to the frozen V20 optimization, not new LP solutions."""
from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parent

def main():
    p=pd.read_csv(R/'v20_price_results.csv').set_index('case')
    r=pd.read_csv(R/'v20_retention.csv').set_index('case')
    full=r.loc['retain_0.5_45.0']
    out=[]
    for case in ('retained_partial_2025','retained_partial_nov'):
        z=r.loc[case]; b=p.loc[z.benchmark]
        qj=z.bunker_jet_fossil_twh; qm=z.bunker_marine_fossil_twh; q=qj+qm
        fossil=(qj*b.price_aviation_eur_mwh+qm*b.price_shipping_eur_mwh)/1000
        gap=full.system_beur-z.system_beur
        avg=(gap+fossil)*1000/q
        out.append(dict(case=case,benchmark=z.benchmark,full_beur=full.system_beur,partial_beur=z.system_beur,jet_twh=qj,marine_twh=qm,residual_fossil_beur=fossil,incremental_full_beur=gap,implied_domestic_replacement_beur=gap+fossil,average_equivalent_service_eur_mwh=avg,break_even_equal_efficiency_import_eur_mwh=avg,not_marginal=True))
    pd.DataFrame(out).to_csv(R/'v21_bunker_parity.csv',index=False)
    t=[]; h=[]
    for kwh in (1.2,1.35,1.5,2.988*.53,1.6):
        for el in (.06,.12,.24):
            for kg in (.066,.08,.093):
                for hp in (3.,5.,8.):
                    t.append(dict(bev_kwh_km=kwh,el_eur_kwh=el,h2_kg_km=kg,h2_eur_kg=hp,bev_energy_eur_km=kwh*el,h2_energy_eur_km=kg*hp,h2_break_even_eur_kg=kwh*el/kg,excluded_vehicle_and_infrastructure_costs=True))
            for price in (80,120,160,200):
                h.append(dict(hvo_eur_mwh=price,diesel_equiv_kwh_km=2.988,bev_kwh_km=kwh,el_eur_kwh=el,hvo_energy_eur_km=2.988*price/1000,bev_energy_eur_km=kwh*el,excluded_vehicle_and_infrastructure_costs=True))
    pd.DataFrame(t).to_csv(R/'v21_truck_screen.csv',index=False)
    pd.DataFrame(h).to_csv(R/'v21_hvo_truck_screen.csv',index=False)
    data=[]
    for study,wet,kind in [('Buschmann et al. 2014',200,'reported pilot maximum'),('Camus et al. 2019',124,'reported 21-ha annual average'),('Correa et al. 2016',41.3*10000/4/1000,'line yield extrapolated at 4 m spacing')]:
        for dm in (.10,.103,.13):
            data.append(dict(study=study,evidence_type=kind,wet_t_ha_yr=wet,assumed_dry_mass_fraction=dm,derived_dry_t_ha_yr=wet*dm,not_measured_dry_yield=True,species="Macrocystis pyrifera",conversion_basis={.10:"illustrative literature comparison",.103:"Bell and Kroeker 2022 wild Alaska mean, not Chilean measurement",.13:"inherited model logistics assumption, not Chilean measurement"}[dm]))
    pd.DataFrame(data).to_csv(R/'v21_kelp_evidence.csv',index=False)
if __name__=='__main__':main()
