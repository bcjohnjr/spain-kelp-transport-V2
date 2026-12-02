"""V16 conditional seasonal heat, water, food and benefits screen, not an LP rerun.
National transport and uncertainty outputs are retained; optional ancillary financial
accounts replace, never add to, the legacy cascade credit. No net employment or food LCA.
All flow units explicit. scipy LP maximizes irrigable hectares subject to cyclic monthly storage.
"""
import csv, json, calendar, math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parent
P=49618622; VEG=49.55; FISH=39.22
OLD=json.loads((ROOT/'v16_legacy_hub_inputs.json').read_text())['hub']
DAYS=np.array([calendar.monthrange(2026,m)[1] for m in range(1,13)])
GH=np.array(OLD['winter_greenhouse_heat_profile']); DR=np.array(OLD['dry_heat_profile']); IR=np.array([0,0,0,.03,.10,.20,.27,.25,.12,.03,0,0]); assert abs(IR.sum()-1)<1e-10
BASE=dict(hubs=18,grade=157500/(128*.607*8760*.9),med_kwh=78.75,med_el=1.5,gh_ha_hub=100,veg_t_ha=120,prawn_t_hub=1000,dryer_fraction=1,med_m3_day_hub=8500,store_m3_hub=300000,storage_loss=.005,delivery_eff=.9,hemp_t_ha=1,hemp_m3_ha=2500,bamboo_t_ha=18,bamboo_m3_ha=4800,gh_water_m3_ha=4000,prawn_water_m3_t=20,gh_heat_mwh_ha=450,prawn_heat_mwh_t=10,heat_el_penalty=.05,el_eur_mwh=60.17,solar_eur_mwh=35,solar_cf=.21,pv_use=.85,lift_m=150,pump_eff=.75,distribution_kwh_m3=.20,med_capex_eur_m3_day=1500,med_fom=.03,med_var_eur_m3=.12,pipe_eur_m3=.10,reservoir_capex_eur_m3=5,ro_eur_m3_before_delivery=.30+3.4*60.17/1000,gh_nonutility_eur_kg=.85,prawn_nonutility_eur_kg=6.5,hemp_nonwater_eur_ha=950,veg_price_eur_kg=1.05,prawn_price_eur_kg=7.5,hemp_price_eur_kg=1.4,gh_other_kwh_kg=.25,prawn_other_kwh_kg=6,gh_fte_ha=2,prawn_t_fte=50,hemp_fte_ha=.08,water_fte_per_mm3=2,hemp_n_kg_ha=80,hemp_p_kg_ha=20,hemp_k_kg_ha=60,max_field_ha=100000)
def read(name):
 with (ROOT/name).open(newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
 with (ROOT/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def crf(n,r=.04):return r/(1-(1+r)**-n)
def solve(name,crop='hemp',**kw):
 p={**BASE,**kw}; n=p['hubs']; assert 0<n<=36
 # No HTGR heat credit, only 140 MWth SMR hubs after HTL and electricity.
 condenser=n*128*.607*8760*.9; eligible=condenser*p['grade']; avail=eligible*DAYS/365
 gha=n*p['gh_ha_hub']; prawns=n*p['prawn_t_hub']; veg=gha*p['veg_t_ha'];
 gneed=gha*p['gh_heat_mwh_ha']*GH; qneed=prawns*p['prawn_heat_mwh_t']*DAYS/365; dneed=n*18000*p['dryer_fraction']*DR
 q=np.minimum(avail,qneed);g=np.minimum(avail-q,gneed);d=np.minimum(avail-q-g,dneed);left=avail-q-g-d
 # Additional water is generated from unused grade-compatible heat; no MED exhaust heat credited again.
 potential=np.minimum(left*1000/p['med_kwh'],n*p['med_m3_day_hub']*DAYS)
 internal=(gha*p['gh_water_m3_ha']+prawns*p['prawn_water_m3_t'])*DAYS/365
 # x=monthly production 0:12, storage 12:24, irrigated area 24. m3 at MED gate.
 M=np.zeros((12,25)); w=p[crop+'_m3_ha']/p['delivery_eff'];
 for m in range(12):
  M[m,m]=1;M[m,12+(m-1)%12]=1-p['storage_loss'];M[m,12+m]=-1;M[m,24]=-w*IR[m]
 bounds=[(0,v) for v in potential]+[(0,n*p['store_m3_hub'])]*12+[(0,p['max_field_ha'])]
 obj=np.zeros(25);obj[-1]=-1
 fit=linprog(obj,A_eq=M,b_eq=internal,bounds=bounds,method='highs');assert fit.success,fit.message
 ha=fit.x[-1];obj=np.zeros(25);obj[:12]=1;bounds[-1]=(ha,ha)
 fit=linprog(obj,A_eq=M,b_eq=internal,bounds=bounds,method='highs');assert fit.success,fit.message
 water=fit.x[:12]; stock=fit.x[12:24]; irr=ha*p[crop+'_m3_ha']*IR; medheat=water*p['med_kwh']/1000; reject=left-medheat
 assert min(reject)>-1e-5; assert abs(water.sum()-internal.sum()-irr.sum()/p['delivery_eff']-stock.sum()*p['storage_loss'])<1e-4
 heat=float((q+g+d+medheat).sum()); unused=float(reject.sum()); peak=max(water/DAYS); med_e=water.sum()*p['med_el']/1000; opp=heat*p['heat_el_penalty'];
 pump_kwh=9.81*p['lift_m']/3600/p['pump_eff']+p['distribution_kwh_m3'];pump_mwh=irr.sum()/p['delivery_eff']*pump_kwh/1000; solar_mwh=pump_mwh/p['pv_use']; solar_mw=solar_mwh/(8760*p['solar_cf']);
 # Installed MED and reservoir sized to modeled maxima, pipeline and solar energy proxy charged separately.
 med_cap=peak*p['med_capex_eur_m3_day'];store_cap=max(stock)*p['reservoir_capex_eur_m3'];
 med_fixed=med_cap*(crf(25)+p['med_fom']); med_cost=med_fixed+water.sum()*p['med_var_eur_m3']+med_e*p['el_eur_mwh']+medheat.sum()*p['heat_el_penalty']*p['el_eur_mwh']
 delivery_cost=store_cap*(crf(25)+.02)+irr.sum()/p['delivery_eff']*p['pipe_eur_m3']+solar_mwh*p['solar_eur_mwh'];
 water_unit=med_cost/water.sum(); farm_water_eur_m3=(water_unit*(water.sum()-internal.sum())+delivery_cost)/irr.sum() if irr.sum()>1e-8 else 0.; ro_delivered=(p['ro_eur_m3_before_delivery']*(water.sum()-internal.sum())+delivery_cost)/irr.sum() if irr.sum()>1e-8 else 0.;
 # Ancillary financial sensitivity, not welfare. Nonutility costs include capital, wages, feed, nutrient purchases etc; no avoided heat credit.
 food_e=veg*p['gh_other_kwh_kg']+prawns*p['prawn_other_kwh_kg'] # MWh (1 t*1000 kg / 1000)
 other_heat_cost=(q+g+d).sum()*p['heat_el_penalty']*p['el_eur_mwh']; backup_heat=max(0.,(gneed+qneed+dneed-g-q-d).sum()); backup_cost=backup_heat*45 # residual heat purchased, not assumed free
 food_cost=veg*1000*p['gh_nonutility_eur_kg']+prawns*1000*p['prawn_nonutility_eur_kg']+food_e*p['el_eur_mwh']+other_heat_cost+backup_cost+internal.sum()*water_unit
 food_revenue=veg*1000*p['veg_price_eur_kg']+prawns*1000*p['prawn_price_eur_kg']; seed=ha*p['hemp_t_ha'] if crop=='hemp' else 0; bamboo=ha*p['bamboo_t_ha'] if crop=='bamboo' else 0
 field_margin=(seed*1000*p['hemp_price_eur_kg']-ha*p['hemp_nonwater_eur_ha']-irr.sum()*farm_water_eur_m3) if crop=='hemp' else irr.sum()*(ro_delivered-farm_water_eur_m3) # bamboo: only incremental water saving; no fuel credit
 margin=food_revenue-food_cost+field_margin
 # financial adjustment removes original cascade credit at all 36 hubs: conservative, no added seafood or fertilizer margin beyond base.
 r=dict(case=name,crop=crop,**p,condenser_gwh=condenser/1000,eligible_gwh=eligible/1000,gh_heat_gwh=g.sum()/1000,prawn_heat_gwh=q.sum()/1000,dryer_heat_gwh=d.sum()/1000,med_heat_gwh=medheat.sum()/1000,rejected_eligible_gwh=unused/1000,backup_heat_gwh=backup_heat/1000,heat_util_pct=100*heat/eligible,greenhouse_ha=gha,vegetables_t=veg,prawns_t=prawns,salmon_legacy_t=100000,hempseed_t=seed,bamboo_dry_t=bamboo,hemp_break_even_eur_kg=(p['hemp_nonwater_eur_ha']+p['hemp_m3_ha']*farm_water_eur_m3)/(p['hemp_t_ha']*1000) if seed>0 else 0,hempseed_kg_person=seed*1000/P,vegetables_kg_person=veg*1000/P,prawns_kg_person=prawns*1000/P,veg_household_supply_pct=100*veg*1000/(P*VEG),prawns_apparent_fish_pct=100*prawns*1000/(P*FISH),prawns_plus_legacy_salmon_apparent_pct=100*(prawns+100000)*1000/(P*FISH),med_mm3=water.sum()/1e6,summer_med_mm3=water[5:8].sum()/1e6,internal_mm3=internal.sum()/1e6,farm_delivered_mm3=irr.sum()/1e6,irrigated_ha=ha,storage_peak_mm3=max(stock)/1e6,med_capacity_m3_day=peak,med_capex_meur=med_cap/1e6,storage_capex_meur=store_cap/1e6,brine_mm3=water.sum()/1e6*(1/.4-1),med_electric_gwh=med_e/1000,heat_opportunity_gwh=opp/1000,solar_generation_gwh=solar_mwh/1000,solar_mw=solar_mw,food_other_electric_gwh=food_e/1000,med_gate_eur_m3=water_unit,farm_water_eur_m3=farm_water_eur_m3,ro_delivered_eur_m3=ro_delivered,food_net_meur=(food_revenue-food_cost)/1e6,field_net_meur=field_margin/1e6,ancillary_net_meur=margin/1e6,gh_fte=gha*p['gh_fte_ha'],prawn_fte=prawns/p['prawn_t_fte'],hemp_fte=ha*p['hemp_fte_ha'] if crop=='hemp' else 0,water_fte=water.sum()/1e6*p['water_fte_per_mm3'],prawn_feed_t=1.6*prawns,hemp_n_t=ha*p['hemp_n_kg_ha']/1000 if crop=='hemp' else 0,hemp_p_t=ha*p['hemp_p_kg_ha']/1000 if crop=='hemp' else 0,hemp_k_t=ha*p['hemp_k_kg_ha']/1000 if crop=='hemp' else 0)
 monthly=[dict(case=name,month=i+1,eligible_mwh=avail[i],greenhouse_mwh=g[i],prawn_mwh=q[i],dryer_mwh=d[i],med_mwh=medheat[i],rejected_mwh=reject[i],water_m3=water[i],food_water_m3=internal[i],field_water_m3=irr[i],storage_m3=stock[i]) for i in range(12)]
 return r,monthly

def main():
 cases=[('connected18_hemp','hemp',{}),('connected18_bamboo','bamboo',{}),('food_only18','hemp',{'max_field_ha':0}),('summer_dryers_half_hemp','hemp',{'dryer_fraction':.5}),('summer_dryers_idle_hemp','hemp',{'dryer_fraction':0}),('all36_hemp','hemp',{'hubs':36}),('all36_bamboo','bamboo',{'hubs':36}),('all36_optimistic_food','hemp',{'hubs':36,'grade':.40,'med_kwh':65,'veg_t_ha':160,'prawn_t_hub':2500,'hemp_t_ha':1.5}),('all36_expanded_heat_water','hemp',{'hubs':36,'grade':.40,'med_kwh':65,'veg_t_ha':160,'prawn_t_hub':2500,'hemp_t_ha':1.5,'med_m3_day_hub':14000,'store_m3_hub':650000}),('low_grade12','hemp',{'hubs':12,'grade':.20,'med_kwh':95,'veg_t_ha':80,'prawn_t_hub':500,'hemp_t_ha':.65}),('high_lift_hemp','hemp',{'lift_m':400}),('high_capex_hemp','hemp',{'med_capex_eur_m3_day':2500,'heat_el_penalty':.10})]
 rows=[];months=[]
 for name,crop,p in cases:
  r,m=solve(name,crop,**p);rows.append(r);months+=m
 write('v16_food_water.csv',rows);write('v16_monthly.csv',months)
 b=next(x for x in read('v15_kelp_ci.csv') if x['case']=='optimistic_design');price=read('v14_price_results.csv');scenarios=[]
 for r in rows:
  base=float(b['system_beur']);new=base+float(b['cascade_credit_beur'])-r['ancillary_net_meur']/1000
  for x in price:
   if x['case'] in ('2025 harmonized alternative','30 Nov road + 2025 harmonized nonroad','30 Nov road + Aug-Oct alternative nonroad','30 Nov local spot'):
    fossil=float(x['fossil_system_beur']);em=float(x['fossil_wtw_mt']);tr=float(b['lifecycle_mt']);scenarios.append(dict(case=r['case'],benchmark=x['case'],transport_cost_beur=base,legacy_cascade_credit_removed_beur=float(b['cascade_credit_beur']),ancillary_net_beur=r['ancillary_net_meur']/1000,optional_consolidated_financial_beur=new,petroleum_beur=fossil,transport_saving_beur=fossil-base,transport_saving_pct=100*(fossil-base)/fossil,optional_consolidated_saving_beur=fossil-new,petroleum_wtw_mt=em,transport_screening_mt=tr,transport_ghg_reduction_pct=100*(em-tr)/em))
 write('v16_benefits.csv',scenarios)
 # Price impact is a local comparative-statics sensitivity, not forecast: supply shocks and combined demand/supply elasticity.
 prices=[]
 for r in rows:
  for product,share in [('fresh_vegetables_household',r['veg_household_supply_pct']/100),('seafood_apparent_live_weight_prawns_only',r['prawns_apparent_fish_pct']/100),('seafood_apparent_live_weight_including_legacy_salmon',r['prawns_plus_legacy_salmon_apparent_pct']/100)]:
   for absorption in (.25,.5,.75):
    for elasticity in (.5,1,2):prices.append(dict(case=r['case'],product=product,output_share=share,net_new_domestic_absorption=absorption,combined_elasticity=elasticity,illustrative_price_reduction_pct=100*share*absorption/elasticity))
 write('v16_food_price_screen.csv',prices)
 # Gross staffing scenarios, no causal job creation claim. Exclude HTGR, kelp, PV/wind, processing, etc absent validated coefficients.
 jobs=[]
 for r in rows:
  for low,mid,high,sector in [(1.5*r['greenhouse_ha'],r['gh_fte'],2.5*r['greenhouse_ha'],'greenhouse'),(r['prawns_t']/100,r['prawn_fte'],r['prawns_t']/25,'prawn'),(.04*r['irrigated_ha'] if r['crop']=='hemp' else 0,r['hemp_fte'],.12*r['irrigated_ha'] if r['crop']=='hemp' else 0,'hemp'),(r['med_mm3'],r['water_fte'],3*r['med_mm3'],'MED'),(1980*.3,1980*.6,1980*.9,'SMR operations conventional proxy')]:jobs.append(dict(case=r['case'],sector=sector,low_fte=low,mid_fte=mid,high_fte=high))
 write('v16_jobs.csv',jobs)
 # Other operating-workforce requirements are explicitly uncalibrated productivity tests, not predictions.
 # No sum with the selected-sector ledger: contracting overlaps and displacement are unknown.
 supply=[('PV O&M',107840,.10,.20,.30,'FTE/MW'),('onshore wind O&M',36420,.10,.20,.40,'FTE/MW'),('kelp farm/harvest/logistics',40000000,1/2000,1/1000,1/500,'FTE/dry t/year'),('residue collection/logistics',8127000,1/4000,1/2000,1/1000,'FTE/dry t/year'),('fuel processing',48127000,1/20000,1/10000,1/5000,'FTE/dry t/year'),('eHighway O&M',3000,.05,.10,.20,'FTE/route km')]
 write('v16_workforce_sensitivity.csv',[dict(sector=k,activity=a,unit=u,low_factor=l,mid_factor=m,high_factor=h,low_fte=a*l,mid_fte=a*m,high_fte=a*h,status='illustrative workload factors; no Spanish calibration or net jobs claim') for k,a,l,m,h,u in supply])
 uranium=[dict(case='SMR-only conventional LWR proxy',smr_gwe=1.98,low_tU_y=1.98*150,mid_tU_y=1.98*170,high_tU_y=1.98*200,identified_in_situ_tU=34350,existing_import_tU_y=1200,htgr_demand_excluded=True,approved_domestic_output_tU_y=0,construction_labour_years_proxy=1.98*12000)]
 write('v16_uranium.csv',uranium)
 ens=[]
 for x in read('v15_uncertainty.csv'):
  for v in price:
   if v['case'] in ('2025 harmonized alternative','30 Nov local spot'):
    c=float(v['fossil_system_beur']); e=float(v['fossil_wtw_mt']); k=float(x['system_beur']); g=float(x['lifecycle_mt']); ens.append(dict(draw=x['case'],benchmark=v['case'],cost_beur=k,ghg_mt=g,petroleum_cost_beur=c,petroleum_ghg_mt=e,saving_beur=c-k,ghg_reduction_pct=100*(1-g/e)))
 write('v16_transport_ensemble_benefits.csv',ens)
 for r in rows:print(r['case'],round(r['med_mm3'],2),round(r['farm_delivered_mm3'],2),round(r['irrigated_ha']),round(r['ancillary_net_meur'],2),round(r['farm_water_eur_m3'],3))
if __name__=='__main__':main()
