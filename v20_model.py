"""V20: eliminate speculative post-LP utility-drone credit from both arms.
Preserve historical regression tables. Import and truck screens are separate.
"""
import pandas as pd
import integrated_sweetspot as l, v17_retention as r, v14_model as v
from pathlib import Path
R=Path(__file__).resolve().parent

def params(old):
 p={k:float(old['input_'+k]) for k in v.BASE if k not in ('vehicle_objective','kelp_lp_dynamic')}
 for k in ('n','k','rail'):p[k]=int(p[k])
 return p

def solve_no_drone(fn,*args,**kwargs):
 orig=l.drones_optimum
 def none(*a,**k):return dict(per_km2=0.,units=0,net_beur=0.,gross_benefit_beur=0.,cost_beur=0.,fuel_avoided_twh=0.)
 try:
  l.drones_optimum=none
  return fn(*args,**kwargs)
 finally:l.drones_optimum=orig

def main():
 for infile,outfile in [('v18_scenarios.csv','v20_scenarios.csv'),('v17_uncertainty.csv','v20_uncertainty.csv'),('v17_retention.csv','v20_retention.csv')]:
  rows=[]
  for _,old in pd.read_csv(R/infile).iterrows():
   name=old['case']; kw=params(old)
   if infile=='v17_retention.csv':
    kw.update(share=float(old.allocation_share),price=float(old.opportunity_eur_mwh),steam=0. if name=='retained_no_steam' else .25,maintenance=1. if 'maintenance' in name else 0.,partial=bool(old.partial_bunker),benchmark=old.benchmark)
   row=solve_no_drone(r.pair,name,**kw)
   row['optional_drone_credit_beur']=-old.drones_net_beur
   assert abs(row['system_beur']-(old.system_beur-old.drones_net_beur))<1e-7,(name,row['system_beur'],old.system_beur)
   rows.append(row)
  pd.DataFrame(rows).to_csv(R/outfile,index=False);print(outfile,len(rows),flush=True)
 c=pd.read_csv(R/'v20_scenarios.csv').set_index('case').loc['central'];p=pd.read_csv(R/'v18_price_results.csv');p['net_saving_beur']=p.fossil_system_beur-c.system_beur;p['no_credit_saving_beur']=p.fossil_system_beur-c.gross_no_coproduct_credit_beur;p.to_csv(R/'v20_price_results.csv',index=False)
 out=[]
 for _,old in pd.read_csv(R/'v18_vehicle_parity.csv').iterrows():
  lo,hi=0.,5.
  for _ in range(24):
   mid=(lo+hi)/2;z=solve_no_drone(r.solve,'parity',**{k:v.BASE[k]*mid for k in ('car','van','bet_truck','ers_truck')})
   if z['system_beur']<old.fossil_beur:lo=mid
   else:hi=mid
  out.append(dict(case=old.case,fossil_beur=old.fossil_beur,vehicle_multiplier=(lo+hi)/2))
 pd.DataFrame(out).to_csv(R/'v20_vehicle_parity.csv',index=False)
 cash=pd.read_csv(R/'v17_carbon_cash.csv');rr=pd.read_csv(R/'v20_retention.csv').set_index('case');old=pd.read_csv(R/'v17_retention.csv').set_index('case');delta=cash.case.map(rr.system_beur-old.system_beur);cash.integrated_cash_beur+=delta;cash.conditional_cash_saving_beur-=delta;cash.to_csv(R/'v20_carbon_cash.csv',index=False)
 records=[]
 for case in ('retained_partial_2025','retained_partial_nov'):
  z=rr.loc[case];b=p.loc[p.case==z.benchmark].iloc[0]
  for fuel,seg,q,eff,pricegrid in [('SAF','aviation',z.bunker_jet_fossil_twh,1.,[100,150,200,250]),('HVO marine distillate','shipping',z.bunker_marine_fossil_twh,1.,[80,120,160,200]),('e-methanol','shipping',z.bunker_marine_fossil_twh,.95,[100,150,200,300]),('e-ammonia','shipping',z.bunker_marine_fossil_twh,.85,[100,150,200,300])]:
   fossil=float(b['price_'+seg+'_eur_mwh'])
   for price in pricegrid:
    for share in (.25,1.):
     for adder in ([0,20] if fuel.startswith('e-') else [0]):
      add=q*share*(price/eff+adder-fossil)/1000
      records.append(dict(case=case,fuel=fuel,service_fraction=share,baseline_fossil_twh=q,relative_engine_efficiency=eff,delivered_eur_mwh=price,conversion_infra_eur_per_fossil_mwh=adder,import_twh=q*share/eff,incremental_beur=add,system_beur=z.system_beur+add,petroleum_beur=b.fossil_system_beur,net_saving_beur=b.fossil_system_beur-z.system_beur-add,screen_not_full_reoptimization=True))
 pd.DataFrame(records).to_csv(R/'v20_import_screen.csv',index=False)
 rec=[]
 for kwh in (1.2,1.35,1.5):
  for el in (.06,.12,.24):
   for kg in (.066,.08,.093):
    for hp in (3.,5.,8.):
     rec.append(dict(bev_kwh_km=kwh,el_eur_kwh=el,h2_kg_km=kg,h2_eur_kg=hp,bev_energy_eur_km=kwh*el,h2_energy_eur_km=kg*hp,h2_break_even_eur_kg=kwh*el/kg,excluded_vehicle_and_infrastructure_costs=True))
 pd.DataFrame(rec).to_csv(R/'v20_truck_screen.csv',index=False)
 hvo=[]
 for price in (80,120,160,200):
  for el in (.06,.12,.24):
   hvo.append(dict(hvo_eur_mwh=price,diesel_equiv_kwh_km=2.988,bev_kwh_km=1.35,el_eur_kwh=el,hvo_energy_eur_km=2.988*price/1000,bev_energy_eur_km=1.35*el,excluded_vehicle_and_infrastructure_costs=True))
 pd.DataFrame(hvo).to_csv(R/'v20_hvo_truck_screen.csv',index=False)
if __name__=='__main__':main()
