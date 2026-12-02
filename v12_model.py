"""V12 Spain: evidence transfer and matched incremental resource-cost comparator.
No claim of site validation or measured total TCO. EUR bn/y, dry Mt/y, TWh/y.
"""
import itertools
from pathlib import Path
import numpy as np
import optimise as o, integrated_sweetspot as legacy, soil_balance as sb
from lifecycle import FOSSIL_G_PER_MJ
from spain_htl import inventory
from v11_model import run,write
ROOT=Path(__file__).resolve().parent
ORIGINAL={k:list(v) for k,v in sb.DATA.items()}
# Pinna-Hernandez et al. 2026 Table 3, sample means and SD, dry basis.
N_OBS={'Wheat straw':(8.1,3.9),'Barley straw':(7.3,1.9),'Maize stalks and cobs':(11.7,2.5),'Rice straw':(7.9,2.0),'Oat straw':(9.,3.2),'Sunflower stalks':(14.7,5.9)}
# CITA Pardo 2015 slide 2: straw removal per tonne grain, not per tonne straw.
PK_GUIDE={'Wheat straw':(3.,16.),'Barley straw':(3.,16.)}
RATIOS={r['stream']:r['dry_residue_per_basis'] for r in inventory()}
REST={'restoration_rate':10.,'restoration_yield_gain':.2,'restoration_water_save':.2,'pv':25.,'reservoir':.02}
BASE={'hemp_y':(9.118+7.635)/2,'restoration_yield_gain':0.,'restoration_water_save':0.}
# MITECO pre-tax delivered road prices; EASA EU jet price proxy; other prices scenarios.
PRICE25={'ldv_gasoline':.761/(.745*43.4/3.6)*1000,'ldv_diesel':.797/(.835*43/3.6)*1000,'hdv':.797/(.835*43/3.6)*1000,'offroad':75.,'aviation':640/(43.2/3.6),'shipping':40.}
PRICE_SHOCK=dict(o.FOSSIL['oct2026']) # inherited illustrative shock, not verified historical observation

def demand():
    p=legacy.base_prm();d=o.demand(p['scope']);av=d['aviation']
    for k,m in p['demand_mult'].items():d[k]*=m
    rs=p['rail_shift'];d['rail_el']+=min(rs['shifted_domestic_frac']*rs['domestic_share']*o.demand('all')['aviation'],max(av-d['aviation'],0))*rs['el_per_fuel']
    return d,p['wind_assist_share']

def fossil(prices,rail_price=100.,rail_ci=150.,common=0.,wind=True):
    d,cap=demand();w=cap*d['shipping'] if wind and prices['shipping']>45 else 0.
    fuels={k:d[k]-(w if k=='shipping' else 0.) for k in prices};costs={k:fuels[k]*prices[k]/1000 for k in prices}
    energy=sum(costs.values());rail=d['rail_el']*rail_price/1000;windcost=w*45/1000
    return dict(fossil_fuel_beur=energy,fossil_rail_beur=rail,fossil_wind_beur=windcost,common_beur=common,fossil_system_beur=energy+rail+windcost+common,fossil_wtw_mt=sum(fuels[k]*FOSSIL_G_PER_MJ[k]*.0036 for k in fuels)+d['rail_el']*rail_ci/1000,fossil_wind_twh=w,**{f'fuel_{k}_twh':v for k,v in fuels.items()},**{f'cost_{k}_beur':v for k,v in costs.items()})

def break_even(cost,rail=100):
    lo,hi=0.,5.
    for _ in range(60):
        mid=(lo+hi)/2
        if fossil({k:v*mid for k,v in PRICE25.items()},rail)['fossil_system_beur']<cost:lo=mid
        else:hi=mid
    return (lo+hi)/2

def nutrient_table(level='mean'):
    rows=[]
    for k,v in ORIGINAL.items():
        if k not in RATIOS:continue
        n,p,kk=v;ns='Inherited scenario; no local assay';ps=ks=ns
        if k in N_OBS:
            mean,sd=N_OBS[k];n=max(0,mean+{'low':-1,'mean':0,'high':1}[level]*sd);ns='Andalusia 2026 Table 3 dry N; regional transfer'+(' to mixed stalk/cob stream' if k.startswith('Maize') else '')
        if k in PK_GUIDE:
            p2,k2=PK_GUIDE[k];p=p2*.4364/RATIOS[k];kk=k2*.8301/RATIOS[k];ps=ks='CITA 2015 grain-normalized straw export divided by assumed dry residue/grain ratio; not assay'
        rows.append(dict(stream=k,n_kg_t=n,p_kg_t=p,k_kg_t=kk,n_source=ns,p_source=ps,k_source=ks,original_n=v[0],original_p=v[1],original_k=v[2],dry_ratio=RATIOS[k],measured_n_sd_kg_t=N_OBS.get(k,(0,0))[1]))
    return rows

def execute(name,level='mean',**kw):
    old={k:list(v) for k,v in sb.DATA.items()}
    try:
        for z in nutrient_table(level):sb.DATA[z['stream']]=[z[k+'_kg_t'] for k in ('n','p','k')]
        r,al=run(name,ledger=True,**kw)
    finally:sb.DATA.clear();sb.DATA.update(old)
    if r is None:raise RuntimeError(name)
    f25=fossil(PRICE25);fs=fossil(PRICE_SHOCK)
    copro=r['fertilizer_credit_beur']+r['salmon_margin_beur']+r['cascade_credit_beur']+r['seabass_credit_beur'];cost=r['system_beur']
    r.update(nutrient_level=level,co_product_credit_beur=copro,gross_no_coproduct_credit_beur=cost+copro,matched_petroleum_2025_beur=f25['fossil_system_beur'],matched_petroleum_shock_beur=fs['fossil_system_beur'],delta_vs_petroleum_2025_beur=cost-f25['fossil_system_beur'],delta_vs_petroleum_shock_beur=cost-fs['fossil_system_beur'],petroleum_2025_wtw_mt=f25['fossil_wtw_mt'],petroleum_shock_wtw_mt=fs['fossil_wtw_mt'],price_multiplier_parity=break_even(cost),price_multiplier_parity_no_credit=break_even(cost+copro),measured_n_coverage_mt=sum(i['selected_mt'] for i in al if i['stream'] in N_OBS),guide_pk_coverage_mt=sum(i['selected_mt'] for i in al if i['stream'] in PK_GUIDE))
    return r,al

def main():
    write('v12_nutrient_evidence.csv',nutrient_table())
    cases=[('matched_no_terrestrial',dict(residues=False,crops=())),('evidence_residue_cost',dict(crops=())),('evidence_residue_soec',dict(crops=(),routes=('soec',))),('evidence_residue_low_emissions',dict(crops=(),price=400)),('evidence_hemp',dict(crops=('hemp',),bc=BASE,price=400)),('unvalidated_bamboo_no_gain',dict(bc={**BASE,'restoration_rate':10},price=400)),('pilot_area_no_gain',dict(bc={**BASE,'land':1000,'restoration_rate':10,'water':6},price=400)),('conditional_restored_bamboo_cost',dict(bc={**BASE,**REST})),('conditional_restored_bamboo_low_emissions',dict(bc={**BASE,**REST},price=400)),('conditional_restored_bamboo_15000_kelp',dict(bc={**BASE,**REST,'kelp':15000},price=400)),('conditional_restored_bamboo_10000_kelp',dict(bc={**BASE,**REST,'kelp':10000},price=400)),('matched_15000_kelp',dict(bc={'kelp':15000},residues=False,crops=())),('matched_10000_kelp',dict(bc={'kelp':10000},residues=False,crops=())),('equal_mass_HTL',dict(crops=(),routes=('pyro','soec'),bc={'char':1.5})),('equal_mass_FT',dict(crops=(),routes=('ft',),bc={'char':1.5})),('residue_drought_60pct',dict(crops=(),scale=.6,price=400)),('residue_char_cap_150kt',dict(crops=(),bc={'char':.15},price=400)),('residue_no_recovery',dict(crops=(),price=400,ac={'htl_aqueous_available':[0,0,0],'htl_solid_available':[0,0,0],'biochar_available_fraction':[0,0,0]},seas=(0,))),('residue_n_low',dict(crops=(),price=400,level='low')),('residue_n_high',dict(crops=(),price=400,level='high'))]
    for cap,weight in itertools.product((5000,10000,15000,20000),(0,100,200,400,800,1200)):
        cases.append((f'evidence_frontier_{cap}_{weight}',dict(crops=(),bc={'kelp':cap},price=weight)))
    for n,k,rail in itertools.product((0,18,36,54),(2500,3000,3500),(0,1)):
        cases.append((f'evidence_design_{n}_{k}_{rail}',dict(crops=(),price=400,design=(n,k,rail))))
    results=[];alloc=[]
    for name,kw in cases:
        r,al=execute(name,**kw);results.append(r);alloc.extend(dict(case=name,**i) for i in al);print(name,round(r['system_beur'],3),round(r['lifecycle_mt'],3),flush=True)
    ref=results[0];by={r['case']:r for r in results}
    for r in results:r.update(saving_vs_reference_beur=ref['system_beur']-r['system_beur'],emissions_delta_mt=r['lifecycle_mt']-ref['lifecycle_mt'])
    write('v12_scenarios.csv',results);write('v12_allocations.csv',alloc)
    rows=[]
    for label,prices in [('2025_evidence',PRICE25),('inherited_shock',PRICE_SHOCK)]:
        for rail,common,wind in itertools.product((60.,100.,160.),(0.,50.,100.),(False,True)):
            x=fossil(prices,rail_price=rail,common=common,wind=wind)
            for k in ('evidence_residue_cost','evidence_residue_low_emissions','conditional_restored_bamboo_low_emissions'):
                r=by[k];rows.append(dict(price_case=label,case=k,rail_eur_mwh=rail,wind_allowed=wind,**x,lowcarbon_incremental_beur=r['system_beur'],lowcarbon_total_with_common_beur=r['system_beur']+common,delta_beur=r['system_beur']+common-x['fossil_system_beur'],delta_no_coproduct_credit_beur=r['gross_no_coproduct_credit_beur']+common-x['fossil_system_beur']))
    write('v12_petroleum_ledger.csv',rows)
    price=[]
    for m in np.linspace(.6,2.,71):
        f=fossil({k:v*m for k,v in PRICE25.items()});price.append(dict(multiplier=m,**f,**{k:by[k]['system_beur'] for k in ('evidence_residue_cost','evidence_residue_low_emissions','conditional_restored_bamboo_low_emissions')}))
    write('v12_petroleum_price_surface.csv',price)
    stress=[]
    for offroad,marine,rail,differential in itertools.product((60,75,90),(30,40,60),(60,100,160),(-5,0,5)):
        f=fossil({**PRICE25,'offroad':offroad,'shipping':marine},rail_price=rail);r=by['evidence_residue_low_emissions'];stress.append(dict(offroad_eur_mwh=offroad,marine_eur_mwh=marine,rail_eur_mwh=rail,additional_lowcarbon_differential_beur=differential,fossil_system_beur=f['fossil_system_beur'],lowcarbon_system_beur=r['system_beur']+differential,delta_beur=r['system_beur']+differential-f['fossil_system_beur']))
    write('v12_boundary_sensitivity.csv',stress)
    rng=np.random.default_rng(20261202);mc=[]
    for j in range(120):
        scale=rng.triangular(.55,.9,1.05);bc={'char':rng.triangular(.15,.6,.9),'kelp':20000};ac={'reactor_capex_eur_kwth':rng.triangular(1500,2500,4500),'external_biochar_eur_t':rng.triangular(200,400,700),'gas_eur_mwh_lhv':rng.triangular(20,35,70),'htl_biocrude_mass_yield':rng.triangular(.20,.30,.38)}
        level=str(rng.choice(['low','mean','high'],p=[.2,.6,.2]));r,_=execute(f'mc_{j}',level=level,crops=(),bc=bc,ac=ac,scale=scale,price=400)
        mc.append(dict(**r,**{f'input_{k}':v for k,v in {**bc,**ac,'scale':scale}.items()},saving_vs_reference_beur=ref['system_beur']-r['system_beur'],emissions_delta_mt=r['lifecycle_mt']-ref['lifecycle_mt']))
    write('v12_uncertainty.csv',mc)
    d,_=demand();write('v12_service_ledger.csv',[dict(segment=k,service_twh=v,price_2025_eur_mwh=PRICE25.get(k,100),price_shock_eur_mwh=PRICE_SHOCK.get(k,100)) for k,v in d.items()]);print('V12 complete:',len(results),'cases;',len(mc),'draws',flush=True)
if __name__=='__main__':main()
