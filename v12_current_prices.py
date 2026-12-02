"""Dated price snapshot, not a forecast; no live downloads needed."""
import csv
from v12_model import PRICE25,fossil,write
FX=1.0894
GAS_KWH_L=.745*43.4/3.6
DIESEL_KWH_L=.835*43/3.6
ROAD={'weekly_23nov':(1.017,1.302),'daily_30nov':(1.491/1.21-.273,1.723/1.21-.179),'october_official':(1.1928,1.3866)}
JET=1160.75/FX/(43.2/3.6)
MARINE=819/FX/(40.4/3.6)
def road_prices(g,d):return {**PRICE25,'ldv_gasoline':g/GAS_KWH_L*1000,'ldv_diesel':d/DIESEL_KWH_L*1000,'hdv':d/DIESEL_KWH_L*1000}
def main():
    with open('v12_scenarios.csv') as f: cases={r['case']:r for r in csv.DictReader(f)}
    rows=[]
    for tag,(g,d) in ROAD.items():
        for market in ('road_only','road_jet_marine'):
            if tag=='october_official' and market!='road_only':continue
            p=road_prices(g,d)
            if market=='road_jet_marine':p.update(aviation=JET,shipping=MARINE)
            x=fossil(p)
            for k in ('evidence_residue_cost','evidence_residue_low_emissions','conditional_restored_bamboo_low_emissions','conditional_restored_bamboo_15000_kelp'):
                r=cases[k];net=float(r['system_beur']);gross=float(r['gross_no_coproduct_credit_beur']);c=x['fossil_system_beur']
                rows.append(dict(snapshot=tag,market=market,case=k,gasoline_eur_l=g,diesel_eur_l=d,**{f'price_{a}_eur_mwh':b for a,b in p.items()},**x,lowcarbon_net_beur=net,lowcarbon_no_credit_beur=gross,savings_net_beur=c-net,savings_no_credit_beur=c-gross,savings_pct=100*(c-net)/c))
    write('v12_current_price_results.csv',rows)
    for r in rows:
        if r['case']=='evidence_residue_low_emissions':print(r['snapshot'],r['market'],round(r['fossil_system_beur'],3),round(r['savings_net_beur'],3),round(r['savings_no_credit_beur'],3))
if __name__=='__main__':main()
