"""V11 screening: terrestrial feedstock, shared water/land, nutrient recovery, FT and carbon-price search. Mt, TWh, MEUR."""
import csv,itertools,json
from pathlib import Path
import numpy as np
import integrated_sweetspot as legacy
import optimise as o
import soil_balance as sb
from spain_htl import A,inventory,physics,crf
from lifecycle import FUEL_G_PER_MJ
ROOT=Path(__file__).resolve().parent
B=dict(land=100000,water=500,char=.6,bamboo_y=15,bamboo_w=6000,bamboo_field=850,bamboo_harvest=25,bamboo_yield=.356,hemp_y=8.4,hemp_w=2500,hemp_field=650,hemp_harvest=25,hemp_yield=.30,ro=3.4,ro_fixed=.30,pipe=.10,lift=150,pump_eff=.75,distribution=.20,pv=35,pv_cf=.21,pv_use=.85,reservoir=.04,ro_recovery=.45,ft_eff=.45,ft_capex=1100,kelp=20000,sea_cap=.2,restoration_rate=0.,restoration_yield_gain=0.,restoration_water_save=0.,restoration_life=20,restoration_compost_t_ha=10.,restoration_compost_eur_t=40.,restoration_spread_eur_ha=200.,restoration_n_kg_ha=40.,restoration_p_kg_ha=15.,restoration_k_kg_ha=30.,restoration_compost_kgco2e_t=50.,restoration_spread_kgco2e_ha=40.)

def water(b,a,pump):
    p=physics(a,'soec'); e=p['electric_cost_eur_mwh']; lift=9.81*b['lift']/3600/b['pump_eff']+b['distribution']; pv=lift if pump=='solar' else 0; nuc=b['ro']+lift-pv
    return b['ro_fixed']+b['pipe']+nuc*e/1000+pv*b['pv']/1000/b['pv_use']+(b['reservoir'] if pv else 0),nuc,pv,(nuc/a['electric_efficiency']*a['nuclear_gco2e_kwhth']+pv/b['pv_use']*40)/1000

def restoration(b,a,kind,y):
    # Additional establishment inputs; existing crop-derived char remains assigned to harvest ledger.
    if kind=='residue' or b['restoration_rate']<=0:
        return dict(restoration_char_t_t=0.,restoration_char_stock_t_t=0.,restoration_cost_eur_t=0.,restoration_ghg_kg_t=0.,restoration_compost_t_t=0.,restoration_n_kg_t=0.,restoration_p_kg_t=0.,restoration_k_kg_t=0.)
    d=b['restoration_rate']; life=b['restoration_life']; comp=b['restoration_compost_t_ha']; npk=[b[f'restoration_{e}_kg_ha'] for e in ('n','p','k')]
    inv=d*a['external_biochar_eur_t']+comp*b['restoration_compost_eur_t']+b['restoration_spread_eur_ha']+sum(x*c for x,c in zip(npk,a['mineral_eur_kg_npk']))
    ghg=d*100+comp*b['restoration_compost_kgco2e_t']+b['restoration_spread_kgco2e_ha']+sum(x*c for x,c in zip(npk,a['mineral_embodied_kgco2e_per_kg_npk']))
    return dict(restoration_char_t_t=d/life/y,restoration_char_stock_t_t=d/y,restoration_cost_eur_t=inv*crf(a['discount_rate'],life)/y,restoration_ghg_kg_t=ghg/life/y,restoration_compost_t_t=comp/life/y,**{f'restoration_{e}_kg_t':x/life/y for e,x in zip(('n','p','k'),npk)})

def ft(a,b):
    p=physics(a,'soec'); f=1-a['biochar_feed_fraction']; d=1-f; el=f*.2+d*a['biochar_electric_mwh_t']; heat=f*.1+d*a['biochar_heat_mwh_t']; th=el/a['electric_efficiency']+heat/a['heat_delivery_efficiency']; fuel=f*18/3.6*b['ft_eff']; cost=f*(b['ft_capex']*(crf(a['discount_rate'],25)+.04)+25)+el*p['electric_cost_eur_mwh']+heat*p['heat_cost_eur_mwhth']/a['heat_delivery_efficiency']+a['soil_monitoring_eur_t']
    return dict(fuel_mwh_t=fuel,thermal_mwh_t=th,electric_mwh_t=el,heat_mwh_t=heat,gas_mwh_t=0,carbon_t_t=0,h2_kg_t=0,co2_kg_t=th*a['nuclear_gco2e_kwhth']+a['other_crop_kgco2e_t'],nonfeed_cost_eur_t=cost)

def soil(row,a,route,sea):
    aa={**a,'seaweed_dry_t_per_t':sea}
    if route=='ft':aa.update(htl_aqueous_available=[0,0,0],htl_solid_partition=[0,.8,.8],htl_solid_available=[0,.625,.5],htl_solid_mass_yield=0,htl_nutrient_treatment_eur_t=8)
    return sb.ledger(row,aa)

class Ext:
    def __init__(self,a,b,rows,routes,pumps,seas,price):self.a=a;self.b=b;self.rows=rows;self.routes=routes;self.pumps=pumps;self.seas=seas;self.price=price;self.items=[];self.charges={}
    def build(self,c):
        a,b=self.a,self.b;lp=c['lp']; get=legacy.Integrated._row;drop=get(lp.ub,'dropin');jet=get(lp.ub,'jet');thermal={};char={};land={};irrig={};sea_cap={}
        for j,row in enumerate(self.rows):
            cap={};kind=row.get('kind','residue')
            for route,pump,sea in itertools.product(self.routes,self.pumps if kind!='residue' else ('nuclear',),self.seas):
                aa={**a};y=b.get(kind+'_y',1);water_t=b.get(kind+'_w',0)/y;area=0 if kind=='residue' else 1/y; rest=restoration(b,a,kind,y)
                if kind!='residue':aa['htl_biocrude_mass_yield']=b[kind+'_yield'];aa['other_crop_kgco2e_t']=70 if kind=='bamboo' else 100
                p=ft(aa,b) if route=='ft' else physics(aa,route);z=soil(row,aa,route,sea);wc,wn,wp,wg=water(b,a,pump)
                proc=1+(p['h2_kg_t']*a['water_kg_kg_h2']/1000 if route=='soec' else 0); pe=proc*b['ro']/1000; wt=water_t*wn/1000;pv=water_t*wp/1000; th=p['thermal_mwh_t']+(wt+pe)/a['electric_efficiency'];cost=row['delivered_eur_t']+p['nonfeed_cost_eur_t']+z['soil_cost_eur_t']+water_t*wc+rest['restoration_cost_eur_t']+proc*(b['ro_fixed']+b['ro']*physics(a,'soec')['electric_cost_eur_mwh']/1000)
                ghg=p['co2_kg_t']+z['mineral_embodied_kgco2e_t']+z['n_mineral_kg_t']*4.29+z['external_biochar_t_t']*100+sea*100+water_t*wg+rest['restoration_ghg_kg_t']+pe/a['electric_efficiency']*a['nuclear_gco2e_kwhth']
                name=f'v11|{j}|{route}|{pump}|{sea}';v=lp.var(name,cost,0,row['available_mt']);cap[v]=1;drop[v]=-p['fuel_mwh_t'];jet[v]=-p['fuel_mwh_t']*a['fuel_jet_share_max'];thermal[v]=th;char[v]=z['external_biochar_t_t']+rest['restoration_char_t_t'];land[v]=area;irrig[v]=water_t;sea_cap[v]=sea;self.charges[v]=ghg/1000*self.price
                self.items.append(dict(name=name,stream=row['stream'],kind=kind,route=route,pump=pump,cost_eur_t=cost,ghg_kg_t=ghg,area_ha_t=area,irrig_m3_t=water_t,process_water_m3_t=proc,pv_mwh_t=pv,water_eur_m3=wc,**{**p,'thermal_mwh_t':th},**z,**rest))
            lp.le(cap,row['available_mt'])
        lp.le(thermal,a['reactor_equivalent_cap_gwth']*8.76*a['reactor_capacity_factor']);lp.le(char,b['char']);lp.le(land,b['land']/1e6);lp.le(irrig,b['water']);lp.le(sea_cap,b['sea_cap'])
        # Linear screening carbon price; direct electricity proxy differs from post-solve mix. No exact emissions constraint claimed.
        for v in c['F'].values():
            nm=lp.names[v]
            if nm in FUEL_G_PER_MJ:self.charges[v]=FUEL_G_PER_MJ[nm]*.0036*self.price
        for s in c['systems']:
            v=c['K'][s['key']];fuel=(s['hc_gj']+s['ethanol_gj']+s['ch4_gj'])*s['t_km2']/3.6e6;self.charges[v]=fuel*self.a.get("kelp_lp_ci",22.)*.0036*self.price
        for (seg,opt),v in c['U'].items():
            car,ratio,*_=o.OPTIONS[seg][opt]
            if car=='el_direct':self.charges[v]=ratio*.025*self.price
        for v,ch in self.charges.items():lp.cost[v]+=ch
    def post(self,c,x,duals,s):
        self.alloc=[dict(i,selected_mt=float(x[i['name']])) for i in self.items];s['crop_factors']={}
        for kind,route in itertools.product(('residue','bamboo','hemp'),self.routes):
            it=[i for i in self.alloc if i['kind']==kind and i['route']==route];fuel=sum(i['selected_mt']*i['fuel_mwh_t'] for i in it);ghg=sum(i['selected_mt']*i['ghg_kg_t'] for i in it)/1000;key=f'{kind} {route}'
            if fuel>1e-10:s['fuels_twh'][key]=fuel;s['crop_factors'][key]=ghg/fuel/.0036
        s['lifecycle']=o.screening_lifecycle(s);self.charge=sum(ch*x[c['lp'].names[v]] for v,ch in self.charges.items())/1000;s['total_cost_beur']-=self.charge

def run(name,bc=None,ac=None,crops=('bamboo','hemp'),routes=('pyro','soec','ft'),pumps=('solar','nuclear'),seas=(0,.02),scale=1,price=0,design=(36,3000,1),residues=True,ledger=False):
    b={**B,**(bc or {})};
    if b['restoration_rate']>0:
        for k in ('bamboo','hemp'):
            b[k+'_y']*=1+b['restoration_yield_gain'];b[k+'_w']*=1-b['restoration_water_save']
    a={**A,'soc_proxy_required':True,**(ac or {})};rows=inventory('central' if residues else 'none',scale)
    for k in crops:
        stream='Dedicated '+k;sb.DATA[stream]=[5,.8,6] if k=='bamboo' else [12,2,15];y=b[k+'_y'];rows.append(dict(stream=stream,kind=k,available_mt=b['land']*y/1e6,delivered_eur_t=b[k+'_field']/y+b[k+'_harvest']))
    ext=Ext(a,b,rows,routes,pumps,seas,price);la={**legacy.A,'kelp_area_cap_km2':max(1e-9,b['kelp'])};n,k,r=design;out=legacy.evaluate(n,k,r,a=la,overrides={'residue_ft':{'cap':0},'additional_extensions':(ext,)},keep=True)
    if out is None:return None,[]
    al=[i for i in ext.alloc if i['selected_mt']>1e-8];sv=lambda k:sum(i['selected_mt']*i[k] for i in al)
    res={k:out[k] for k in ('system_beur','supplier_beur','lifecycle_mt','fossil_lifecycle_mt','fossil_2025_beur','fossil_oct2026_beur','kelp_km2','kelp_dry_mt','kelp_hc_twh','efuel_ft_twh','electricity_twh')}
    res.update(case=name,carbon_price=price,smr_hubs=n,ers_km=k,rail_tranche=r,kelp_cap=b['kelp'],residue_mt=sum(i['selected_mt'] for i in al if i['kind']=='residue'),bamboo_mt=sum(i['selected_mt'] for i in al if i['kind']=='bamboo'),hemp_mt=sum(i['selected_mt'] for i in al if i['kind']=='hemp'),fuel_twh=sv('fuel_mwh_t'),ft_twh=sum(i['selected_mt']*i['fuel_mwh_t'] for i in al if i['route']=='ft'),soec_twh=sum(i['selected_mt']*i['fuel_mwh_t'] for i in al if i['route']=='soec'),pyro_twh=sum(i['selected_mt']*i['fuel_mwh_t'] for i in al if i['route']=='pyro'),land_ha=sv('area_ha_t')*1e6,irrigation_mm3=sv('irrig_m3_t'),process_water_mm3=sv('process_water_m3_t'),solar_pumping_twh=sv('pv_mwh_t'),solar_gw=sv('pv_mwh_t')/(8.76*b['pv_cf']*b['pv_use']),htgr_gwth=sv('thermal_mwh_t')/(8.76*a['reactor_capacity_factor']),gas_twh=sv('gas_mwh_t'),h2_kt=sv('h2_kg_t'),carbon_mt=sv('carbon_t_t'),seaweed_fertilizer_mt=sv('seaweed_t_t'),external_char_mt=sv('external_biochar_t_t'),crop_cost_beur=sv('cost_eur_t')/1000,crop_ghg_mt=sv('ghg_kg_t')/1000,carbon_charge_removed_beur=ext.charge,ro_brine_mm3=(sv('irrig_m3_t')+sv('process_water_m3_t'))*(1/b['ro_recovery']-1),water_solar_eur_m3=water(b,a,'solar')[0],water_nuclear_eur_m3=water(b,a,'nuclear')[0])
    res.update(restoration_rate=b['restoration_rate'],restoration_char_mt=sv('restoration_char_t_t'),restoration_char_stock_mt=sv('restoration_char_stock_t_t'),restoration_cost_beur=sv('restoration_cost_eur_t')/1000,restoration_compost_mt=sv('restoration_compost_t_t'),total_external_char_mt=sv('external_biochar_t_t')+sv('restoration_char_t_t'))
    for e in ('n','p','k'):
        res[f'restoration_{e}_kt']=sv(f'restoration_{e}_kg_t')
        for k in ('export','mineral','balance'):res[f'{e}_{k}_kt']=sv(f'{e}_{k}_kg_t')
    if ledger:
        res.update({k:out[k] for k in ("lp_energy_beur","smr_fixed_beur","ers_infra_beur","rail_infra_beur","drones_net_beur","rail_nonenergy_beur","salmon_margin_beur","cascade_credit_beur","seabass_credit_beur","vehicle_premia_beur")})
        res.update(fertilizer_credit_beur=out["_s"]["fertiliser_value_beur"],wind_assist_twh=out["_s"]["wind_assist_twh_saved"],rail_demand_twh=out["_s"]["demand_twh"]["rail_el"])
    return res,al

def write(path,rows):
    if rows:
        with (ROOT/path).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    specs=[('matched_no_terrestrial',dict(residues=False,crops=())),('residue_HTL',dict(crops=(),routes=('pyro','soec'))),('residue_FT',dict(crops=(),routes=('ft',))),('residue_mix',dict(crops=())),('joint_central',{}),('bamboo_only',dict(crops=('bamboo',))),('hemp_only',dict(crops=('hemp',))),('nuclear_pumps',dict(pumps=('nuclear',))),('solar_pumps',dict(pumps=('solar',))),('mandatory_seaweed',dict(seas=(.02,))),('bamboo_optimistic',dict(bc={'bamboo_y':22,'bamboo_w':3500,'bamboo_field':600})),('bamboo_stretch',dict(bc={'bamboo_y':30,'bamboo_w':2500,'bamboo_field':500,'bamboo_harvest':15})),('water_scarcity',dict(bc={'water':150})),('water_expansion',dict(bc={'water':1000,'land':200000})),('char_scarcity',dict(bc={'char':.15})),('gas_high',dict(ac={'gas_eur_mwh_lhv':60})),('no_gas',dict(routes=('soec','ft'))),('high_lift',dict(bc={'lift':400})),('drought',dict(scale=.6,bc={'bamboo_y':10,'hemp_y':6,'bamboo_w':7500,'hemp_w':3500}))]
    for cap,price in itertools.product((5000,10000,15000,20000),(0,50,100,200,400,800)):specs.append((f'frontier_{cap}_{price}',dict(bc={'kelp':cap},price=price)))
    for n,k,r in itertools.product((18,36,54),(2500,3000,3500),(0,1)):specs.append((f'design_{n}_{k}_{r}',dict(design=(n,k,r))))
    results=[];allocation=[]
    for name,kw in specs:
        r,al=run(name,**kw)
        if r is not None:results.append(r);allocation.extend(dict(case=name,**i) for i in al);print(name,round(r['system_beur'],3),round(r['lifecycle_mt'],3),round(r['bamboo_mt'],3),round(r['hemp_mt'],3),round(r['kelp_km2']),flush=True)
    base=results[0]
    for r in results:r['saving_beur']=base['system_beur']-r['system_beur'];r['emissions_delta_mt']=r['lifecycle_mt']-base['lifecycle_mt']
    write('v11_scenarios.csv',results);write('v11_allocations.csv',allocation)
    rng=np.random.default_rng(20261201);mc=[]
    for j in range(120):
        bc=dict(bamboo_y=rng.triangular(8,15,25),bamboo_w=rng.triangular(3000,6000,8500),hemp_y=rng.triangular(5,8.4,13),hemp_w=rng.triangular(1500,2500,4500),pv=rng.triangular(25,35,65),ro_fixed=rng.triangular(.20,.30,.55),ft_eff=rng.triangular(.33,.45,.55),bamboo_yield=rng.triangular(.25,.356,.40),char=rng.triangular(.15,.6,.9));ac=dict(reactor_capex_eur_kwth=rng.triangular(1500,2500,4500),gas_eur_mwh_lhv=rng.triangular(20,35,70),htl_biocrude_mass_yield=rng.triangular(.20,.30,.38));scale=rng.triangular(.55,.9,1.05);r,_=run(f'mc_{j}',bc=bc,ac=ac,scale=scale)
        if r:mc.append(dict(**r,**{f'input_{k}':v for k,v in {**bc,**ac,'scale':scale}.items()},saving_beur=base['system_beur']-r['system_beur']));
    write('v11_monte_carlo.csv',mc);print('MC',len(mc),flush=True)
if __name__=='__main__':main()
