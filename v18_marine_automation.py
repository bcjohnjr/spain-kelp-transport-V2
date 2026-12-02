"""Reproducible component-level engineering screens; no extra national credit.
The inherited drone optimum is audited on the actual retained-fleet solution.
Grid Harvester comparison follows the earlier reference design, not sea trials.
"""
from pathlib import Path
import math
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from PIL import Image
import harvester_slurry as h
import harvester_turns as turns
import integrated_sweetspot as l
import v17_retention as r
R=Path(__file__).resolve().parent

def audit():
    orig=l.drones_optimum; seen=[]
    def capture(s,p,a=l.A):
        d=orig(s,p,a); dr=a['drones']; area=s['kelp_total_km2']; seed=s['kelp_dry_mt']*1e6*p['farm']['base_eur_t']*dr['seed_share']*dr['seed_avoid_max']; fuel=s['kelp_fleet_fuel_twh']*1e6*dr['fuel_avoid_max']*abs(s['marginal_eur_mwh'].get('methane',0.0)); seen.append((d,dr,area,s['kelp_dry_mt'],s['kelp_fleet_fuel_twh'],seed,fuel));return d
    try:
        l.drones_optimum=capture; sol=r.solve('automation_audit')
    finally:l.drones_optimum=orig
    d,dr,area,dry,fleet,seed,fuel=seen[-1]
    assert abs(d['net_beur']-sol['drones_net_beur'])<1e-8
    return sol,d,dr,area,dry,fleet,seed,fuel

def drone_row(label,density,benefit_scale,capex_scale,sol,dr,area,seed,fuel,base_net):
    unit=dr['capex_eur']*capex_scale*(l.CRF(l.A['finance_rate'],dr['life'])+dr['maint'])+dr['kwh_day']*365*dr['el_eur_kwh']; b=(seed+fuel)*benefit_scale/area
    if density is None:density=max(dr['rho0']*math.log(b/(dr['rho0']*unit)),0) if b>dr['rho0']*unit else 0.
    count=area*density; f=1-math.exp(-density/dr['rho0']); gross=(seed+fuel)*benefit_scale*f; cost=count*unit; net=(cost-gross)/1e9
    return dict(case=label,density_per_km2=density,units_equivalent=count,annual_energy_gwh=count*dr['kwh_day']*365/1e6,capex_total_meur=count*dr['capex_eur']*capex_scale/1e6,annual_cost_meur=cost/1e6,avoided_seed_meur=seed*benefit_scale*f/1e6,avoided_support_fuel_meur=fuel*benefit_scale*f/1e6,gross_benefit_meur=gross/1e6,net_saving_meur=(gross-cost)/1e6,system_fixed_design_beur=sol['system_beur']-base_net+net,benefit_scale=benefit_scale,capex_scale=capex_scale)

def calculations():
    sol,d,dr,area,dry,fleet,seed,fuel=audit(); wet=dry*1e6/h.DM; rows=[]
    # Bare hose adds 85% fairing removal on the form-drag term only.
    bare=h.grid_energy(.1)['total']+h.BASE['form']*(1/.15-1)
    cases=[('Conventional',h.CONV),('Grid, bare hose, 10%',bare),('Grid, faired hose, 10%',h.grid_energy(.1,resize=True)['total']),('Grid, faired hose, 20%',h.grid_energy(.2,resize=True)['total']),('Grid, faired hose, 30%',h.grid_energy(.3,resize=True)['total']),('Grid, pulp-like, 30%',h.grid_energy(.3,resize=True,rheology='bingham')['total']),('Grid, chopping, 30%',h.grid_energy(.3,resize=True,macerate_kwh_t=.2)['total'])]
    for name,e in cases:
        rows.append(dict(case=name,mj_per_reference_cycle=e,relative_saving_pct=100*(1-e/h.CONV),kwh_per_wet_t=e/(3.6*h.WET_PER_CYCLE_T),annual_component_gwh=e/(3.6*h.WET_PER_CYCLE_T)*wet/1e6,annual_component_saving_gwh=(h.CONV-e)/(3.6*h.WET_PER_CYCLE_T)*wet/1e6,wet_t_per_cycle=h.WET_PER_CYCLE_T))
    drone=[]
    for name,rho,b,c in [('inherited_optimum',None,1,1),('no_automation',0,0,1),('zero_benefit_optimised',None,0,1),('half_benefit_optimised',None,.5,1),('quarter_benefit_optimised',None,.25,1),('double_capex_optimised',None,1,2),('half_benefit_double_capex',None,.5,2)]+[(f'density_{x}',x,1,1) for x in (.25,.5,1,2,3,4,5)]:
        drone.append(drone_row(name,rho,b,c,sol,dr,area,seed,fuel,d['net_beur']))
    assert abs(drone[0]['net_saving_meur']+1000*d['net_beur'])<1e-5
    info=dict(area_km2=area,dry_mt=dry,wet_mt=wet/1e6,harvester_capacity_wet_t_hour=l.A['harvester']['t_wet_h'],annual_hours=l.A['harvester']['hours'],harvester_heads_equivalent=wet/(l.A['harvester']['t_wet_h']*l.A['harvester']['hours']),cycle_mass_t=h.WET_PER_CYCLE_T,calibration_cycle_seconds=h.T_CYCLE,full_legacy_fleet_fuel_twh=fleet,seed_saturation_meur=seed/1e6,fuel_saturation_meur=fuel/1e6,drone_cost_per_unit_year=d['unit_cost_eur_yr'],base_net_drone_credit_meur=-d['net_beur']*1000,base_system_beur=sol['system_beur'],seed_max_fraction=dr['seed_avoid_max'],fuel_max_fraction=dr['fuel_avoid_max'],seed_farm_cost_share=dr['seed_share'],rho0=dr['rho0'],yield_gain_assumed=0,grid_extra_credit_meur=0)
    return pd.DataFrame(rows),pd.DataFrame(drone),pd.DataFrame([info])

def save(fig,name):
    # These supplied explanatory plates are fixed publication assets, not regenerated plots.
    if name in ('FigS14_grid_harvester','FigS15_harvester_energy'):
        plt.close(fig);return
    fig.savefig(R/(name+'.tif'),dpi=600,facecolor='white');plt.close(fig);p=R/(name+'.tif');Image.open(p).convert('RGB').save(p,dpi=(600,600),compression='tiff_lzw')

def plots(har,dr):
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
    labels=['Conventional','Grid bare / 10%','Grid faired / 10%','Grid faired / 20%','Grid faired / 30%','Pulp-like / 30%','Chopping / 30%'];y=np.arange(len(labels))
    fig,ax=plt.subplots(figsize=(6.75,4.2),layout='constrained');vals=har.mj_per_reference_cycle;ax.barh(y,vals,color=['#888888']+['#28788c']*4+['#a56b44']*2,height=.55);ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,max(vals)*1.48);ax.set_xlabel('Modeled component energy (MJ / 1.44-ha reference cycle)')
    for i,v in enumerate(vals):ax.text(v+3,i,f'{v:.1f} ({har.relative_saving_pct.iloc[i]:+.1f}% saved)' if i else f'{v:.1f}',va='center',fontsize=8)
    ax.set_title('Grid Harvester engineering energy screen',loc='left',fontweight='bold');save(fig,'FigS15_harvester_energy')
    fig,ax=plt.subplots(figsize=(6.75,3.8),layout='constrained');x=dr[dr.case.str.startswith('density_')];ax.plot(x.density_per_km2,x.gross_benefit_meur,'o-',label='Assumed avoided support costs',color='#39775e');ax.plot(x.density_per_km2,x.annual_cost_meur,'s-',label='Annual drone costs',color='#9a5d40');ax.plot(x.density_per_km2,x.net_saving_meur,'D-',label='Net saving',color='#346d94');b=dr.iloc[0];ax.scatter([b.density_per_km2],[b.net_saving_meur],s=70,facecolors='none',edgecolors='black',label='Analytical optimum');ax.axhline(0,color='#666',lw=.7);ax.set(xlabel='Utility drones per km²',ylabel='Annual amount (€ million)');ax.legend(frameon=False,fontsize=8);save(fig,'FigS16_utility_drones')
    # Schematic, programmatic geometry rather than generative artwork; not to scale.
    fig,ax=plt.subplots(figsize=(6.75,4.2),layout='constrained');ax.set(xlim=(0,12),ylim=(0,7));ax.axis('off');ax.add_patch(Rectangle((.5,.9),11,4.6,facecolor='#e5f1ee',edgecolor='#5d9985'));ax.add_patch(Rectangle((5.5,.9),1,4.6,facecolor='#d6e5ec',edgecolor='none'))
    for xx in np.arange(.7,11.5,.55):
        if 5.3<xx<6.7:continue
        ax.plot([xx,xx],[1,5.4],color='#8cb7a1',lw=.6)
    for yy in np.arange(1.05,5.5,.65):ax.plot([.6,11.4],[yy,yy],color='#8cb7a1',lw=.6)
    for i,yy in enumerate([4.9,4.2,3.5,2.8,2.1]):
        a,b=(1.1,10.9) if i%2==0 else (10.9,1.1);ax.annotate('',(b,yy),(a,yy),arrowprops=dict(arrowstyle='->',color='#285f89',lw=1.3));
        if i<4:ax.plot([b,b],[yy,yy-.7],color='#285f89',lw=1.2)
    ax.add_patch(Rectangle((5.72,1.15),.56,.95,facecolor='#153e56',edgecolor='white'));ax.add_patch(Rectangle((9.5,3.35),.25,.4,facecolor='#c47c34',edgecolor='black'));ax.plot([6,7.2,8.5,9.62],[1.9,2.1,2.4,3.55],color='#c47c34',lw=2);ax.add_patch(Circle((2.3,1.4),.15,fc='#874c95',ec='black'))
    ax.text(.5,6.65,'Plan view: cable-guided harvest and farm servicing',weight='bold',fontsize=11);ax.text(.5,6.15,'Cross-track head sweeps • support vessel advances along central cable',fontsize=9);ax.text(.5,.48,'Blue arrows: head path  |  Orange: hose and head',fontsize=8);ax.text(.5,.12,'Dark blue: support vessel  |  Purple: utility drone',fontsize=8);ax.text(11.5,5.7,'Illustrative, not to scale',ha='right',fontsize=8);save(fig,'FigS14_grid_harvester')

if __name__=='__main__':
    h1,d,i=calculations();h1.to_csv(R/'v18_harvester_energy.csv',index=False);d.to_csv(R/'v18_utility_drones.csv',index=False);i.to_csv(R/'v18_marine_automation.csv',index=False);plots(h1,d);print(i.to_string(index=False));print(d.head(7).to_string(index=False));print(h1.to_string(index=False))
