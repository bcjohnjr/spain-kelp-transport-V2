"""Retained fleet: full national generation is exogenous, transport draws a priced share.
Conditional PWR preheat offsets only a quarter of SOEC heat, not HTL reaction heat.
"""
import numpy as np
import optimise as o, v14_model as v14, v12_model as v12, v16_benefits as v16
from spain_htl import A, physics
from lifecycle import FUEL_G_PER_MJ, FOSSIL_G_PER_MJ
import paper_analyses as pa
UNITS=[('Almaraz I','PWR',1011),('Almaraz II','PWR',1006),('Ascó I','PWR',995),('Ascó II','PWR',997),('Cofrentes','BWR',1064),('Trillo','PWR',1003),('Vandellós II','PWR',1047)]
GW=sum(u[2] for u in UNITS)/1000; CF=.88; GROSS=GW*8.76*CF
P25='2025 harmonized alternative'; PS='30 Nov local spot'; PA='30 Nov road + Aug-Oct alternative nonroad'
def prices():return {r['case']:r for r in v16.read('v14_price_results.csv')}
class Retrofit:
 def __init__(self,share,price,steam,maintenance,htgr,partial,benchmark):self.share=share;self.price=price;self.steam=steam;self.maintenance=maintenance;self.htgr=htgr;self.partial=partial;self.benchmark=benchmark;self.result={}
 def build(self,c):
  lp=c['lp'];G=c['G'];U=c['U'];self.maint={};self.fossil={}
  self.heatprice=physics({**A,'reactor_capex_eur_kwth':self.htgr},'soec')['heat_cost_eur_mwhth']/A['heat_delivery_efficiency'];self.loss=.20;self.steam_cost=self.price*self.loss+12.
  self.h=lp.var('v17|existing_pwr_preheat',self.steam_cost-self.heatprice,0,self.steam*8.76*CF)
  coeff={self.h:1.}
  for ext in c['prm']['extensions']:
   for item in getattr(ext,'items',[]):
    if isinstance(item,dict) and item.get('route')=='soec':coeff[lp.names.index(item['name'])]=-item['h2_kg_t']*A['soec_heat_kwh_kg']/1000*.25
  lp.le(coeff,0.,'v17|eligible_soec_preheat');lp.le({G['nuc_ext_dir']:1,G['nuc_ext_flex']:1,self.h:self.loss},GROSS*self.share,'v17|retained_allocation')
  for seg,opt,kwh,eur_km in [('ldv_gasoline','bev',pa.KWH_KM['petrol_car'],.015),('ldv_diesel','bev',pa.KWH_KM['diesel_ldv'],.015),('hdv','bet',pa.KWH_KM['truck'],.058)]:
   i=U[(seg,opt)];credit=self.maintenance*eur_km*1000/kwh;lp.cost[i]-=credit;self.maint[i]=credit
  if self.partial:
   for seg,frac in [('aviation',.78*.80),('shipping',.90*.80)]:
    i=U[(seg,'v17_fossil')];lp.eqc({i:1.},frac*c['d'][seg]);self.fossil[seg]=i
 def post(self,c,x,duals,s):
  lp=c['lp'];v=lambda i:float(x[lp.names[i]]);h=v(self.h);power=x['nuc_ext_direct']+x['nuc_ext_flex'];loss=h*self.loss;fossil={k:v(i) for k,i in self.fossil.items()}
  for k,z in fossil.items():s['fuels_twh']['v17_fossil_'+k]=z
  s['lifecycle']=o.screening_lifecycle(s)
  self.result=dict(retained_net_gw=GW,retained_cf=CF,retained_gross_twh=GROSS,allocation_share=self.share,opportunity_eur_mwh=self.price,existing_transport_electric_twh=power,existing_steam_twh=h,existing_steam_el_loss_twh=loss,remaining_grid_twh=GROSS-power-loss,steam_cost_eur_mwhth=self.steam_cost,avoided_htgr_heat_cost_eur_mwhth=self.heatprice,steam_net_saving_beur=h*(self.heatprice-self.steam_cost)/1000,htgr_thermal_equiv_avoided_gw=h/A['heat_delivery_efficiency']/(8.76*A['reactor_capacity_factor']),maintenance_credit_beur=sum(v(i)*z for i,z in self.maint.items())/1000,bunker_jet_fossil_twh=fossil.get('aviation',0.),bunker_marine_fossil_twh=fossil.get('shipping',0.),partial_bunker=self.partial,benchmark=self.benchmark)
def solve(name,residues=True,share=.5,price=45.,steam=.25,maintenance=0.,partial=False,benchmark=P25,**kw):
 ext=Retrofit(share,price,steam,maintenance,kw.get('htgr_capex',v14.BASE['htgr_capex']),partial,benchmark);original=o.solve;oldf=dict(FUEL_G_PER_MJ);pr=prices()
 def patched(p):
  p['nuc_ext'].update(lcoe=price,cap_gw=GW*share,cf=CF);p['extensions']=tuple(p['extensions'])+(ext,)
  if partial:
   for seg in ('aviation','shipping'):
    o.OPTIONS[seg]['v17_fossil']=('v17_fossil',1.,1.,float(pr[benchmark]['price_'+seg+'_eur_mwh']),False);FUEL_G_PER_MJ['v17_fossil_'+seg]=FOSSIL_G_PER_MJ[seg]
  return original(p)
 try:
  o.solve=patched;r,_,_=v14.solve(name,residues=residues,**{**kw,'kelp_lp_dynamic':True})
 finally:o.solve=original;FUEL_G_PER_MJ.clear();FUEL_G_PER_MJ.update(oldf)
 r.update(ext.result);r['htgr_after_conditional_preheat_gw']=max(0.,r['htgr_gwth']-r['htgr_thermal_equiv_avoided_gw']);r['saving_2025_beur']=float(pr[P25]['fossil_system_beur'])-r['system_beur'];r['saving_nov_beur']=float(pr[PS]['fossil_system_beur'])-r['system_beur'];
 if partial:
  if benchmark!=P25:r['saving_2025_beur']=float('nan')
  if benchmark!=PS:r['saving_nov_beur']=float('nan')
 r['reduction_vs_nov_pct']=100*(1-r['lifecycle_mt']/float(pr[PS]['fossil_wtw_mt']));return r
def pair(name,**kw):
 r=solve(name,**kw);b=solve(name+'_reference',residues=False,**kw);r.update(reference_beur=b['system_beur'],reference_mt=b['lifecycle_mt'],paired_saving_beur=b['system_beur']-r['system_beur'],paired_emissions_delta_mt=r['lifecycle_mt']-b['lifecycle_mt']);return r
def water(name,steam_mw=100.,head=150,price=45,ro=False,summer=False,target_ha=None):
 from scipy.optimize import linprog
 days=v16.DAYS;cap=steam_mw*24*days*CF*.85;hk=80.;loss=.18;recovery=.4;eff=.9;ir=v16.IR;storemax=2e6
 maxwater=cap*1000/hk if not ro else 22000*days*CF
 if summer:maxwater=maxwater*np.array([0,0,0,.4,.7,1,1,1,.7,.4,0,0])
 M=np.zeros((12,25))
 for i in range(12):M[i,i]=1;M[i,12+(i-1)%12]=.995;M[i,12+i]=-1;M[i,-1]=-4800*ir[i]/eff
 obj=np.zeros(25);obj[-1]=-1;bounds=[(0,float(m)) for m in maxwater]+[(0,storemax)]*12+[(0,target_ha)]
 fit=linprog(obj,A_eq=M,b_eq=np.zeros(12),bounds=bounds,method='highs');assert fit.success;ha=fit.x[-1];obj[-1]=0;obj[:12]=1;bounds[-1]=(ha,ha);fit=linprog(obj,A_eq=M,b_eq=np.zeros(12),bounds=bounds,method='highs');assert fit.success
 w=fit.x[:12];stock=fit.x[12:24];field=ha*4800;heat=w.sum()*hk/1000/.85 if not ro else 0;el=w.sum()*(3.2 if ro else 1.5)/1000;lost=heat*loss
 gatecap=max(w/days);gate=gatecap*(900 if ro else 1500)*(v16.crf(25)+.03)+w.sum()*.12+(el+lost)*price+heat*12
 pump=w.sum()*(9.81*head/3600/.75+.20)/1000/.85;cost=gate+max(stock)*5*(v16.crf(25)+.02)+w.sum()*(.10+.08)+pump*35
 r=dict(case=name,technology='warm_feed_RO' if ro else 'steam_MED',extraction_mwth=0 if ro else steam_mw,head_m=head,summer_only=summer,gross_mm3=w.sum()/1e6,field_mm3=field/1e6,storage_mm3=max(stock)/1e6,hemp_ha=field/2500,bamboo_ha=ha,bamboo_dry_t=ha*18,hemp_seed_t=field/2500,extracted_heat_gwh=heat/1000,displaced_el_gwh=lost/1000,process_el_gwh=el/1000,pv_pump_gwh=pump/1000,brine_mm3=w.sum()*(1/recovery-1)/1e6,cost_meur=cost/1e6,delivered_eur_m3=cost/field,remineral_eur_m3_gate=.08)
 return r,[dict(case=name,month=i+1,gate_m3=w[i],storage_m3=stock[i],field_m3=field*ir[i]) for i in range(12)]
def main():
 v16.write('v17_reactors.csv',[dict(unit=u,reactor_type=t,net_mwe=m,cf=CF,gross_twh=m/1000*CF*8.76,retained=True) for u,t,m in UNITS]);rows=[]
 for share in (0.,.25,.5,1.):
  for price in (35.,45.,60.,80.):
   r=pair(f'retain_{share}_{price}',share=share,price=price);rows.append(r);print(r['case'],round(r['system_beur'],3),round(r['existing_transport_electric_twh'],3),flush=True)
 for tag,p in [('retained_no_steam',dict(steam=0.)),('retained_maintenance',dict(maintenance=1.)),('retained_partial_2025',dict(partial=True)),('retained_partial_nov',dict(partial=True,benchmark=PS)),('retained_partial_maintenance',dict(partial=True,maintenance=1.))]:
  r=pair(tag,**p);rows.append(r);print(tag,round(r['system_beur'],3),flush=True)
 v16.write('v17_retention.csv',rows)
 waters=[];months=[]
 for tag,kw in [('Vandellos_MED',{}),('Vandellos_MED_summer',dict(summer=True)),('Vandellos_warm_RO',dict(ro=True)),('Vandellos_MED_high_lift',dict(head=400)),('Vandellos_RO_high_lift',dict(ro=True,head=400))]:
  r,m=water(tag,**kw);waters.append(r);months+=m
 ro_ha=next(r['bamboo_ha'] for r in waters if r['case']=='Vandellos_warm_RO')
 r,m=water('Vandellos_MED_matched_RO',target_ha=ro_ha);waters.append(r);months+=m
 v16.write('v17_water.csv',waters);v16.write('v17_water_monthly.csv',months)
 # Separate hypothetical carbon cash charge on fossil combustion. No legal coverage inference.
 cash=[];pr=prices();d,_=v12.demand()
 for r in rows:
  if r['case'] not in ('retain_0.5_45.0','retained_partial_2025','retained_partial_nov','retained_partial_maintenance','retained_maintenance'):continue
  for b in (P25,PS,PA):
   if r['partial_bunker'] and r['benchmark']!=b:continue
   f=pr[b];w=float(f['fossil_wind_twh']);coverage={k:(.8 if k=='offroad' else .4 if k=='aviation' else .5 if k=='shipping' else 1.) for k in o.CO2_T_PER_MWH if k!='rail_el'}
   cfos=sum((d[k]-(w if k=='shipping' else 0))*o.CO2_T_PER_MWH[k]*cov for k,cov in coverage.items());cint=r['bunker_jet_fossil_twh']*o.CO2_T_PER_MWH['aviation']*.4+r['bunker_marine_fossil_twh']*o.CO2_T_PER_MWH['shipping']*.5
   for p in (0,50,90,120):cash.append(dict(case=r['case'],benchmark=b,allowance_eur_t=p,covered_fossil_combustion_mt=cfos,covered_integrated_bunker_combustion_mt=cint,petroleum_cash_beur=float(f['fossil_system_beur'])+cfos*p/1000,integrated_cash_beur=r['system_beur']+cint*p/1000,conditional_cash_saving_beur=float(f['fossil_system_beur'])-r['system_beur']+(cfos-cint)*p/1000,not_statutory_liability=True))
 v16.write('v17_carbon_cash.csv',cash)
 # Low-grade heat resource and cooling tower water capture are separate unvalidated screens.
 thermal=[]
 for eta in (.32,.33,.36):
  rejected=GROSS*(1/eta-1)
  for fraction in (.01,.05,.10):thermal.append(dict(electrical_efficiency=eta,gross_rejected_twh=rejected,local_heat_recovery_fraction=fraction,locally_delivered_low_grade_twh=rejected*fraction*.85,heat_exchanger_delivery_eff=.85,temperature_c_low=25,temperature_c_high=40,credit_to_transport_beur=0))
 v16.write('v17_low_grade_heat.csv',thermal)
 v16.write('v17_tower_capture.csv',[dict(tower_cooled_capacity_gwe=2.067,evaporation_mm3_gwe_y=ev,assumed_capture_fraction=f,water_captured_mm3=2.067*ev*f,field_delivered_mm3=2.067*ev*f*.9,hemp_ha=2.067*ev*f*.9*1e6/2500,bamboo_ha=2.067*ev*f*.9*1e6/4800,credit_to_transport_beur=0,unvalidated=True) for ev in (15,20) for f in (0,.1,.25,1.)])
 draws=[]
 for i,old in enumerate(v16.read('v14_uncertainty.csv')):
  p={k:float(old['input_'+k]) for k in v14.BASE if k not in ('vehicle_objective','kelp_lp_dynamic')};p.update({k:int(p[k]) for k in ('n','k','rail')});r=pair(f'retained_mc_{i}',**p);draws.append(r)
  if i%20==0:print('V17 paired',i,flush=True)
 v16.write('v17_uncertainty.csv',draws)
if __name__=='__main__':main()
