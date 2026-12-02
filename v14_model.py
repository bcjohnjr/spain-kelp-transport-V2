"""V14: paired annual LP reoptimization with vehicle purchase premiums in objective."""
import copy,itertools
import numpy as np
import integrated_sweetspot as l, optimise as o, paper_analyses as pa, v11_model as v11, v12_model as v12
from lifecycle import FUEL_G_PER_MJ
BASE=dict(area=20000.,yield_dry=20.,farm_base=l.base_prm()['farm']['base_eur_t'],power_mult=1.,car=1000.,van=2000.,bet_truck=30000.,ers_truck=18000.,residue_cost_mult=1.,smr_capex_mult=1.,smr_learning=.10,kelp_ci=22.,scale=1.,char=.6,htgr_capex=2500.,gas=35.,biocrude=.30,weight=400.,n=36,k=3000,rail=1,vehicle_objective=True,kelp_lp_dynamic=False)
GT=('pv','onshore','offshore','csp','nuc_ext','nuc_new')
KF=('kelp HTL diesel/jet','kelp ethanol','kelp biomethane (net of fleet)')
class Audit:
 def __init__(self,a,include):self.a=a;self.include=include;self.data={};self.generation=[];self.kelp=[];self.vehicle=[]
 def build(self,c):
  a=self.a;v=a['vehicle'];f=l.CRF(a['finance_rate'],v['life']);u=c['U'];lp=c['lp'];km=pa.KM;kwh=pa.KWH_KM
  coeff=lambda p,k,e:p*f/km[k]*1000/kwh[e]
  cc=coeff(v['car'],'car','petrol_car');cd=coeff(v['car'],'car','diesel_ldv');vd=coeff(v['van'],'van','diesel_ldv');bt=coeff(v['bet_truck'],'truck','truck');er=coeff(v['ers_truck'],'truck','truck')
  self.ch={u[x]:p for x,p in {('ldv_gasoline','bev'):cc,('ldv_diesel','bev'):.75*cd+.25*vd,('hdv','bet'):bt,('offroad','el'):bt,('hdv','ers_wire'):er,('hdv','ers_off'):er}.items()}
  self.gencost={k:lp.cost[i] for k,i in c['G'].items()};self.gencost.update(smr_site=lp.cost[lp.names.index('ext|smr_el_site')],smr_grid=lp.cost[lp.names.index('ext|smr_el_grid')]);
  if self.include:
   for i,p in self.ch.items():lp.cost[i]+=p
 def post(self,c,x,duals,s):
  lp=c['lp'];vcost=sum(x[lp.names[i]]*p for i,p in self.ch.items())/1000
  if self.include:s['total_cost_beur']-=vcost # outer evaluate adds exactly once
  self.data['vehicle_check_beur']=vcost
  vals={k:x[lp.names[i]] for k,i in c['G'].items()};vals.update(smr_site=x['ext|smr_el_site'],smr_grid=x['ext|smr_el_grid'])
  for k,z in vals.items():self.generation.append(dict(source=k,twh=z,eur_mwh=self.gencost[k],cost_beur=z*self.gencost[k]/1000))
  self.data.update(generation_variable_beur=sum(q['cost_beur'] for q in self.generation),grid_generation_gross_twh=sum(vals.values()),steam_opportunity_twh=vals['nuc_new_steamloss'],direct_transport_twh=s['electricity_vehicles_rail_twh'],efuel_electricity_twh=s['electricity_for_efuels_twh'],dac_electricity_twh=s['electricity_for_dac_twh'],kelp_refinery_electricity_twh=s['kelp_refinery_el_twh'],legacy_rail_twh=s['demand_twh']['rail_el'],electricity_ci=s['lifecycle']['electricity_ci_gco2e_kwh'])
  for key,z in s['capacity_gw'].items():self.data['capacity_'+key]=z
  for key,z in s['generation_twh'].items():self.data['gen_'+key]=z
  for q in c['systems']:
   area=x[lp.names[c['K'][q['key']]]]
   if area>1e-8:
    mt=area*q['t_km2']/1e6;self.kelp.append(dict(zone=q['zone'],band=q['band'],route=q['route'],pre=q['pre'],method=q['method'],area_km2=area,mt=mt,farm_eur_t=q['farm_eur_t'],refinery_eur_t=q['refinery_eur_t'],farm_cost_beur=mt*q['farm_eur_t']/1000,htl_twh=mt*q['hc_gj']/3.6))
  self.data['kelp_farm_beur']=sum(z['farm_cost_beur'] for z in self.kelp);self.data['kelp_refinery_beur']=sum(z['mt']*z['refinery_eur_t']/1000 for z in self.kelp);self.data['kelp_actual_eur_t']=self.data['kelp_farm_beur']*1000/max(s['kelp_dry_mt'],1e-12);self.data['kelp_ethanol_twh']=s['kelp_ethanol_twh'];self.data['kelp_methane_net_twh']=s['fuels_twh'][KF[2]]
  for i,p in self.ch.items():self.vehicle.append(dict(option=lp.names[i],service_twh=x[lp.names[i]],premium_eur_per_service_mwh=p,annual_beur=x[lp.names[i]]*p/1000))

def solve(name,residues=True,**kw):
 p={**BASE,**kw};a=copy.deepcopy(l.A);a['vehicle'].update({k:p[k] for k in ('car','van','bet_truck','ers_truck')});a['smr']['foak_eur_kwe']*=p['smr_capex_mult'];a['smr']['learning_rate']=p['smr_learning'];audit=Audit(a,p['vehicle_objective']);original=l.evaluate;orig_inv=v11.inventory;original_f={k:FUEL_G_PER_MJ[k] for k in KF};captured={};base=l.base_prm();ov={'farm':{'base_eur_t':p['farm_base']},'zone_yield':{k:p['yield_dry'] for k in ('nor_shelf','nor_slope','nor_deep')}}
 for k in GT:ov[k]={'lcoe':base[k]['lcoe']*p['power_mult']}
 ov['adder']={k:v*p['power_mult'] for k,v in base['adder'].items() if k!='pv_day_share'}
 def wrap(*args,**kwargs):
  aa=copy.deepcopy(kwargs['a']);aa.update(vehicle=a['vehicle'],smr=a['smr']);override={**kwargs['overrides'],**ov};override['additional_extensions']=tuple(kwargs['overrides']['additional_extensions'])+(audit,);kwargs.update(a=aa,overrides=override);r=original(*args,**kwargs)
  if r is not None:captured.update(r)
  return r
 def inv(*args,**kwargs):
  rows=orig_inv(*args,**kwargs)
  for r in rows:r['delivered_eur_t']*=p['residue_cost_mult']
  return rows
 try:
  l.evaluate=wrap;v11.inventory=inv
  for k in KF:FUEL_G_PER_MJ[k]=p['kelp_ci']
  r,al=v12.execute(name,residues=residues,crops=(),bc={'kelp':p['area'],'char':p['char']},ac={'reactor_capex_eur_kwth':p['htgr_capex'],'gas_eur_mwh_lhv':p['gas'],'htl_biocrude_mass_yield':p['biocrude'],'kelp_lp_ci':p['kelp_ci'] if p['kelp_lp_dynamic'] else 22.},scale=p['scale'],price=p['weight'],design=(p['n'],p['k'],p['rail']))
 finally:l.evaluate=original;v11.inventory=orig_inv;FUEL_G_PER_MJ.update(original_f)
 r.update(audit.data,**{f'input_{k}':v for k,v in p.items()});r['smr_capex_beur']=captured['smr_capex_beur'];r['smr_el_twh']=captured['smr_el_twh'];r['smr_heat_twh']=captured['smr_heat_twh'];r['htgr_electric_twh']=sum(z['selected_mt']*(z['electric_mwh_t']+z['process_water_m3_t']*v11.B['ro']/1000) for z in al);r['all_electricity_twh']=r['electricity_twh']+r['htgr_electric_twh'];r['electricity_supply_cost_beur']=r['generation_variable_beur']+r['smr_fixed_beur'];r['electricity_supply_eur_mwh_proxy']=1000*r['electricity_supply_cost_beur']/r['electricity_twh'];r['residues_enabled']=residues
 assert abs(r['vehicle_check_beur']-r['vehicle_premia_beur'])<1e-7
 return r,audit,al

def main():
 rows=[];gens=[];kelps=[];vehs=[];allocs=[]
 def pair(name,**kw):
  for flag in (True,False):
   tag=name if flag else name+'_reference';r,a,al=solve(tag,residues=flag,**kw);rows.append(r)
   if flag:
    for src,dst in [(a.generation,gens),(a.kelp,kelps),(a.vehicle,vehs),(al,allocs)]:dst.extend(dict(case=tag,**z) for z in src)
  rows[-2].update(paired_saving_beur=rows[-1]['system_beur']-rows[-2]['system_beur'],paired_emissions_delta_mt=rows[-2]['lifecycle_mt']-rows[-1]['lifecycle_mt']);rows[-1].update(paired_saving_beur=0.,paired_emissions_delta_mt=0.)
  print(name,round(rows[-2]['system_beur'],3),round(rows[-2]['paired_saving_beur'],3),round(rows[-2]['paired_emissions_delta_mt'],3),flush=True)
 pair('v13_reproduction',vehicle_objective=False)
 pair('central')
 for area,y in itertools.product((1000,5000,10000,15000,20000),(5,10,15,20)):
  pair(f'area_{area}_yield_{y}',area=area,yield_dry=y,n=min(36,int(area*y*100/200000)))
 for c in (120,220,300,450,600):pair(f'farm_{c}',farm_base=c)
 for m in (.75,1.25,1.5,2.):pair(f'power_{m}',power_mult=m)
 for m in (1.25,1.5,2.,3.,5.):pair(f'vehicle_{m}',**{k:BASE[k]*m for k in ('car','van','bet_truck','ers_truck')})
 pair('higher_vehicle_cost',car=5000,van=10000,bet_truck=100000,ers_truck=60000)
 pair('stress_combined',area=10000,yield_dry=10,farm_base=300,power_mult=1.25,car=5000,van=10000,bet_truck=100000,ers_truck=60000,residue_cost_mult=1.3,smr_capex_mult=1.5,smr_learning=0.,n=36)
 for m in (.75,1.25,1.5):pair(f'residue_{m}',residue_cost_mult=m)
 for m in (1.25,1.5,2.):pair(f'smr_{m}',smr_capex_mult=m,smr_learning=0.)
 for ci in (14,32):pair(f'kelp_ci_{ci}',kelp_ci=ci)
 for w in (0,100,200,800,1200):pair(f'weight_{w}',weight=w)
 for n,k,rail in itertools.product((0,18,36,54),(2500,3000,3500),(0,1)):pair(f'design_{n}_{k}_{rail}',n=n,k=k,rail=rail)
 for name,data in [('scenarios',rows),('generation',gens),('kelp',kelps),('vehicle',vehs),('allocations',allocs)]:v12.write('v14_'+name+'.csv',data)
 rng=np.random.default_rng(20261202);mc=[]
 for i in range(160):
  t=rng.triangular;area=t(1000,10000,20000);y=t(5,15,25);p=dict(area=area,yield_dry=y,farm_base=t(150,250,450),power_mult=t(.8,1.15,1.6),car=t(1000,4000,8000),van=t(2000,6000,15000),bet_truck=t(30000,90000,180000),ers_truck=t(18000,45000,100000),residue_cost_mult=t(.8,1.1,1.5),smr_capex_mult=t(1,1.25,2),smr_learning=t(0,.05,.1),kelp_ci=t(14,22,32),scale=t(.55,.9,1.05),char=t(.15,.6,.9),htgr_capex=t(1500,2500,4500),gas=t(20,35,70),biocrude=t(.20,.30,.38),n=min(36,int(area*y*100/200000)))
  r,_,_=solve(f'mc_{i}',**p);b,_,_=solve(f'mc_{i}_reference',residues=False,**p);r.update(reference_beur=b['system_beur'],reference_mt=b['lifecycle_mt'],paired_saving_beur=b['system_beur']-r['system_beur'],paired_emissions_delta_mt=r['lifecycle_mt']-b['lifecycle_mt']);mc.append(r)
  if i%20==0:print('MC',i,flush=True)
 v12.write('v14_uncertainty.csv',mc)
if __name__=='__main__':main()
