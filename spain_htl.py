"""Spain HTGR/crop HTL extension; all monetary terms are real EUR scenario inputs.
LP variables are Mt dry/year; objective MEUR/year, so EUR/t coefficients are exact.
"""
import csv,json,math,copy
from pathlib import Path
import integrated_sweetspot as legacy
import optimise as o
from soil_balance import ledger
ROOT=Path(__file__).resolve().parent
A=json.loads((ROOT/'assumptions_spain.json').read_text())

def crf(r,n): return r/(1-(1+r)**-n) if r else 1/n

def inventory(mode='central',scale=1):
    with (ROOT/'crop_inventory.csv').open() as f: rows=list(csv.DictReader(f))
    for r in rows:
        for k in ('amount_million','dry_residue_per_basis','environmental_removal','competing_use_remaining','collection_efficiency','delivered_eur_t'): r[k]=float(r[k])
        r['gross_mt']=r['amount_million']*r['dry_residue_per_basis']*scale
        r['available_mt']=r['gross_mt']*r['environmental_removal']*r['competing_use_remaining']*r['collection_efficiency']
        if mode=='gross': r['available_mt']=r['gross_mt']
        if mode=='strict' and not r['source_status'].startswith('MAPA via Mercasa'): r['available_mt']=0
        if mode=='none': r['available_mt']=0
    return rows

def physics(a,route):
    annual_mwh_kw=a['reactor_capacity_factor']*8.76
    lc=(a['reactor_capex_eur_kwth']*(crf(a['discount_rate'],a['reactor_life_y'])+a['reactor_fixed_om_frac']))/annual_mwh_kw+a['reactor_variable_eur_mwhth']
    eprice=lc/a['electric_efficiency']; hprice=lc/a['heat_delivery_efficiency']
    h=a['htl_biocrude_mass_yield']*a['hydrogen_kg_per_t_biocrude']; fuel=a['htl_biocrude_mass_yield']*a['upgraded_mass_yield']*a['fuel_lhv_mj_kg']/3.6
    fixed=a['htl_capex_eur_per_annual_t']*(crf(a['discount_rate'],a['htl_life_y'])+a['htl_fixed_om_frac'])+a['htl_variable_eur_t']+a['soil_monitoring_eur_t']
    if route=='soec':
        h2cost=a['soec_electric_kwh_kg']/1000*eprice+a['soec_heat_kwh_kg']/1000*hprice+a['soec_nonenergy_eur_kg']; el=a['htl_electric_mwh_t']+h*a['soec_electric_kwh_kg']/1000; heat=a['htl_heat_mwh_t']+h*a['soec_heat_kwh_kg']/1000; gas=carbon=gasghg=0
    else:
        h2cost=a['gas_mwh_kg']*a['gas_eur_mwh_lhv']+a['pyro_electric_kwh_kg']/1000*eprice+a['pyro_nonenergy_eur_kg']+a['carbon_kg_kg_h2']/1000*a['carbon_disposal_eur_t']; el=a['htl_electric_mwh_t']+h*a['pyro_electric_kwh_kg']/1000; heat=a['htl_heat_mwh_t']; gas=h*a['gas_mwh_kg']; carbon=h*a['carbon_kg_kg_h2']/1000; gasmass=gas*1000/a['methane_lhv_kwh_kg']; gasghg=gasmass*a['gas_leakage_fraction']/(1-a['gas_leakage_fraction'])*a['methane_gwp100']+h*a['gas_other_kgco2e_kg_h2']+carbon*1000*44/12*a['carbon_oxidation_fraction']
    th=el/a['electric_efficiency']+heat/a['heat_delivery_efficiency']; co2=th*a['nuclear_gco2e_kwhth']+gasghg+a['other_crop_kgco2e_t']; cost=fixed+a['htl_electric_mwh_t']*eprice+a['htl_heat_mwh_t']*hprice+h*h2cost
    b=a['biochar_feed_fraction']; f=1-b
    el=el*f+b*a['biochar_electric_mwh_t']; heat=heat*f+b*a['biochar_heat_mwh_t']; th=el/a['electric_efficiency']+heat/a['heat_delivery_efficiency']; co2=co2*f+b*(a['other_crop_kgco2e_t']+a['nuclear_gco2e_kwhth']*(a['biochar_electric_mwh_t']/a['electric_efficiency']+a['biochar_heat_mwh_t']/a['heat_delivery_efficiency'])); cost=cost*f+b*(a['biochar_electric_mwh_t']*eprice+a['biochar_heat_mwh_t']*hprice); fuel*=f; h*=f; gas*=f; carbon*=f
    return dict(fuel_mwh_t=fuel,h2_kg_t=h,thermal_mwh_t=th,electric_mwh_t=el,heat_mwh_t=heat,gas_mwh_t=gas,carbon_t_t=carbon,co2_kg_t=co2,ci_g_mj=co2/(fuel*3.6),nonfeed_cost_eur_t=cost,h2_eur_kg=h2cost,heat_cost_eur_mwhth=lc,electric_cost_eur_mwh=eprice)

class CropHTL:
    def __init__(self,a,rows,routes): self.a=a;self.rows=rows;self.routes=routes;self.items=[];self.sold_mt=0;self.ph={r:physics(a,r) for r in routes}
    def build(self,c):
        lp=c['lp']; get=legacy.Integrated._row; drop=get(lp.ub,'dropin'); jet=get(lp.ub,'jet'); thermal={}; carbon_sales={}; char_cap={}
        for j,row in enumerate(self.rows):
            cap={}
            for route in self.routes:
                p=self.ph[route]; name=f'crop|{j}|{route}'; v=lp.var(name,row['delivered_eur_t']+p['nonfeed_cost_eur_t']+ledger(row,self.a)['soil_cost_eur_t'],0,row['available_mt']); cap[v]=1; drop[v]=-p['fuel_mwh_t'];jet[v]=-p['fuel_mwh_t']*self.a['fuel_jet_share_max']; thermal[v]=p['thermal_mwh_t']; self.items.append((name,j,route)); char_cap[v]=ledger(row,self.a)['external_biochar_t_t']
                if route=='pyro' and self.a['carbon_sale_cap_kt']>0:
                    cv=lp.var(f'carbon_sale|{j}',-(self.a['carbon_sale_eur_t']+self.a['carbon_disposal_eur_t']),0);lp.le({cv:1,v:-p['carbon_t_t']},0);carbon_sales[cv]=1
            lp.le(cap,row['available_mt'])
        lp.le(thermal,self.a['reactor_equivalent_cap_gwth']*8.76*self.a['reactor_capacity_factor'])
        if self.a['soc_proxy_required']: lp.le(char_cap,self.a['external_biochar_cap_mt'])
        if carbon_sales: lp.le(carbon_sales,self.a['carbon_sale_cap_kt']/1000)
    def post(self,c,x,duals,s):
        a=self.a; self.alloc=[]; s['crop_factors']={}; self.sold_mt=sum(float(v) for k,v in x.items() if isinstance(k,str) and k.startswith('carbon_sale|'))
        for name,j,route in self.items:
            p=self.ph[route]; mt=float(x[name]); row=self.rows[j]; self.alloc.append(dict(stream=row['stream'],route=route,selected_mt=mt,available_mt=row['available_mt'],cost_eur_t=row['delivered_eur_t']+p['nonfeed_cost_eur_t']+ledger(row,self.a)['soil_cost_eur_t'],**p,**ledger(row,self.a)))
        for route,p in self.ph.items():
            mt=sum(i['selected_mt'] for i in self.alloc if i['route']==route); key='crop HTL '+route;s['fuels_twh'][key]=mt*p['fuel_mwh_t'];s['crop_factors'][key]=p['ci_g_mj']+((sum(i['selected_mt']*i['mineral_embodied_kgco2e_t'] for i in self.alloc if i['route']==route)/(mt*p['fuel_mwh_t']*3.6)) if self.a['include_mineral_emissions'] and mt>0 else 0)
        s['lifecycle']=o.screening_lifecycle(s)

def run_case(name,mode='central',routes=('soec','pyro'),changes=None,scale=1,ft=0,design=(36,3000,1),rules=True):
    a={**A,**(changes or {})};rows=inventory(mode,scale);ext=CropHTL(a,rows,routes); n,k,r=design
    out=legacy.evaluate(n,k,r,overrides={'residue_ft':{'cap':ft},'additional_extensions':(ext,)},rules=rules,keep=True)
    if out is None: raise RuntimeError(name+' infeasible')
    al=ext.alloc; mt=sum(i['selected_mt'] for i in al); sums={k:sum(i['selected_mt']*i[k] for i in al) for k in ('fuel_mwh_t','h2_kg_t','thermal_mwh_t','electric_mwh_t','heat_mwh_t','gas_mwh_t','carbon_t_t','co2_kg_t')}
    res={k:out[k] for k in ('system_beur','supplier_beur','net_beur','fossil_2025_beur','fossil_oct2026_beur','kelp_km2','kelp_dry_mt','kelp_hc_twh','efuel_ft_twh','lifecycle_mt','fossil_lifecycle_mt','reduction_pct','electricity_twh')}
    res.update(case=name,smr_hubs=n,ers_km=k,rail_tranche=r,legacy_residue_FT_cap_twh=ft,available_mt=sum(x['available_mt'] for x in rows),gross_mt=sum(x['gross_mt'] for x in rows),selected_mt=mt,soec_mt=sum(i['selected_mt'] for i in al if i['route']=='soec'),pyro_mt=sum(i['selected_mt'] for i in al if i['route']=='pyro'),fuel_twh=sums['fuel_mwh_t'],fuel_mt=sums['fuel_mwh_t']*3.6/a['fuel_lhv_mj_kg'],hydrogen_kt=sums['h2_kg_t'],reactor_thermal_twh=sums['thermal_mwh_t'],crop_electricity_twh=sums['electric_mwh_t'],total_electricity_twh=res['electricity_twh']+sums['electric_mwh_t'],process_heat_twh=sums['heat_mwh_t'],gas_twh=sums['gas_mwh_t'],carbon_mt=sums['carbon_t_t'],crop_partial_co2_mt=sums['co2_kg_t']/1000,reactor_gwth=sums['thermal_mwh_t']/(8.76*a['reactor_capacity_factor']),reactor_250mw_equivalents=sums['thermal_mwh_t']/(8.76*a['reactor_capacity_factor']*a['reactor_mwth']/1000),gross_htl_annual_cost_beur=sum(i['selected_mt']*i['cost_eur_t'] for i in al)/1000,soec_h2_eur_kg=physics(a,'soec')['h2_eur_kg'],pyro_h2_eur_kg=physics(a,'pyro')['h2_eur_kg'],gas_eur_mwh=a['gas_eur_mwh_lhv'],reactor_capex_eur_kwth=a['reactor_capex_eur_kwth'],fuel_value_beur=sums['fuel_mwh_t']*a['fossil_liquid_value_eur_mwh']/1000,gas_import_cost_beur=sums['gas_mwh_t']*a['gas_eur_mwh_lhv']/1000,n_export_kt=mt*a['nutrient_kg_t'][0],p_export_kt=mt*a['nutrient_kg_t'][1],k_export_kt=mt*a['nutrient_kg_t'][2],soec_water_million_m3=sum(i['selected_mt']*i['h2_kg_t'] for i in al if i['route']=='soec')*a['water_kg_kg_h2']/1000)
    for key in ledger(rows[0],a):
        res['soil_'+key.replace('_kg_t','_kt').replace('_t_t','_mt').replace('_eur_t','_meur')]=sum(i['selected_mt']*i[key] for i in al)
    for k in ('n','p','k'):res[k+'_export_kt']=res['soil_'+k+'_export_kt']
    res['fossil_carbon_sold_mt']=ext.sold_mt; res['fossil_carbon_soil_mt']=max(0,res['carbon_mt']-ext.sold_mt)*a['fossil_carbon_soil_fraction']; res['fossil_carbon_managed_other_mt']=max(0,res['carbon_mt']-ext.sold_mt-res['fossil_carbon_soil_mt'])
    res['reactor_capex_beur']=res['reactor_gwth']*a['reactor_capex_eur_kwth']/1000;res['supplier_saving_2025_beur']=res['fossil_2025_beur']-res['supplier_beur'];res['supplier_saving_oct2026_beur']=res['fossil_oct2026_beur']-res['supplier_beur'];res['system_gap_2025_beur']=res['system_beur']-res['fossil_2025_beur'];res['system_saving_oct2026_beur']=res['fossil_oct2026_beur']-res['system_beur'];res['fuels_twh']=out['_s']['fuels_twh']
    return res,al

def write_csv(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    specs=[('original',dict(mode='none',ft=30)),('matched_no_crop',dict(mode='none')),('central',{}),('strict',dict(mode='strict')),('soec_only',dict(routes=('soec',))),('pyro_only',dict(routes=('pyro',))),('gross_upper_bound',dict(mode='gross')),('drought_60pct',dict(scale=.60)),('gas_customs_proxy',dict(changes={'gas_eur_mwh_lhv':A['gas_customs_usd_thousand']*1000/A['gas_customs_kg']*A['illustrative_eur_per_usd']*1000/A['methane_lhv_kwh_kg']})),('gas_low',dict(changes={'gas_eur_mwh_lhv':20})),('gas_high',dict(changes={'gas_eur_mwh_lhv':60})),('reactor_low',dict(changes={'reactor_capex_eur_kwth':1500})),('reactor_high',dict(changes={'reactor_capex_eur_kwth':4500})),('yield_low',dict(changes={'htl_biocrude_mass_yield':.20,'upgraded_mass_yield':.65})),('yield_high',dict(changes={'htl_biocrude_mass_yield':.38,'upgraded_mass_yield':.80})),('reactor_cap_1gw',dict(changes={'reactor_equivalent_cap_gwth':1})),('reactor_cap_2gw',dict(changes={'reactor_equivalent_cap_gwth':2})),('carbon_oxidation',dict(changes={'carbon_oxidation_fraction':1},routes=('pyro',))),('carbon_limited_market',dict(changes={'carbon_sale_cap_kt':50,'carbon_sale_eur_t':300})),('retained_FT_nonoverlap_hypothetical',dict(ft=30)),('soil_no_seaweed',dict(changes={'seaweed_dry_t_per_t':0})),('soil_no_recovery',dict(changes={'htl_aqueous_available':[0,0,0],'htl_solid_available':[0,0,0],'biochar_available_fraction':[0,0,0],'seaweed_dry_t_per_t':0})),('soil_no_biochar',dict(changes={'biochar_feed_fraction':0})),('soil_low_recovery',dict(changes={'htl_aqueous_available':[.35,.35,.40],'htl_solid_available':[.20,.25,.325],'biochar_available_fraction':[.075,.325,.40]})),('soil_soc_proxy',dict(changes={'soc_proxy_required':True})),('soil_soc_proxy_limited_char',dict(changes={'soc_proxy_required':True,'external_biochar_cap_mt':.15})),('soil_fertilizer_price_double',dict(changes={'mineral_eur_kg_npk':[2.6,5,2.2]})),('soil_mineral_emissions',dict(changes={'include_mineral_emissions':True})),('soil_fossil_carbon_experimental',dict(changes={'fossil_carbon_soil_fraction':1})),('open_rules',dict(rules=False)),('no_legacy_SMR',dict(design=(0,3000,1))),('no_legacy_SMR_no_crop',dict(mode='none',design=(0,3000,1)))]
    results=[];allocation=[]
    for name,kw in specs:
        r,al=run_case(name,**kw);results.append(r);allocation.extend(dict(case=name,**x) for x in al);print(name,round(r['system_beur'],3),round(r['selected_mt'],3),round(r['fuel_twh'],3),flush=True)
    baseline=results[1]['system_beur']; original=results[0]['system_beur']
    for r in results:r['saving_vs_matched_no_crop_beur']=baseline-r['system_beur'];r['saving_vs_original_beur']=original-r['system_beur']
    write_csv(ROOT/'spain_scenarios.csv',[{k:v for k,v in r.items() if k!='fuels_twh'} for r in results]);write_csv(ROOT/'spain_crop_allocations.csv',allocation);write_csv(ROOT/'spain_crop_inventory_results.csv',inventory());(ROOT/'spain_results.json').write_text(json.dumps(results,indent=2));
    # Gas/reactor joint threshold and route cost surface (same physical process, no carbon revenue).
    surface=[]
    for gas in range(15,76,5):
        for capex in range(1500,5001,500):
            a={**A,'gas_eur_mwh_lhv':gas,'reactor_capex_eur_kwth':capex};s=physics(a,'soec');p=physics(a,'pyro');surface.append(dict(gas_eur_mwh=gas,reactor_capex_eur_kwth=capex,soec_eur_kg=s['h2_eur_kg'],pyro_eur_kg=p['h2_eur_kg'],cheaper='soec' if s['h2_eur_kg']<p['h2_eur_kg'] else 'pyro'))
    write_csv(ROOT/'spain_hydrogen_surface.csv',surface)
if __name__=='__main__':main()
