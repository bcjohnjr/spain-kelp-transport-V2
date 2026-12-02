"""Exploratory, non-validated Spain sugar-kelp farm yield / crop care scenarios.

Does not overwrite the calibrated headline LP or its source-data workbooks. It varies the
Atlantic farm yield in the *existing* national optimisation, then adds a transparent
screening estimate of robots and hypothetical reduced reseeding expenditure. All
non-literature robot cost, density and biological gain inputs are DESIGN ASSUMPTIONS.
"""
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import optimise as o
from paper_analyses import build_case

OUT = Path(__file__).resolve().parent / 'outputs'
OUT.mkdir(exist_ok=True)

def crf(r,n):
    return r*(1+r)**n/((1+r)**n-1)

def run():
    rows = []
    # The established learning case already assumes 20 dry t/ha/y. The 25 case is
    # deliberately exploratory, not a field-observed yield in deep Spanish waters.
    for yield_t_ha in (15.,20.,25.):
        p = build_case(overrides={'zone_yield': {k:yield_t_ha for k in ('nor_shelf','nor_slope','nor_deep')}})
        r = o.solve(p)
        area = r['kelp_total_km2']
        dry = r['kelp_dry_mt']
        # Hypothetical fixed design: each robot responsible for 0.5 km2; unit prices
        # include battery, sensors, tools and PV. Annual costs only; no claimed market quote.
        drones_per_km2 = 2
        robot_capex = 8000.
        robot_life = 5
        robot_maintenance_rate = .15
        robot_energy_kwh_per_day = .40
        electricity_eur_kwh = .12
        robot_count = area * drones_per_km2
        annual_robot_eur = robot_count * (robot_capex*(crf(.04,robot_life)+robot_maintenance_rate) + robot_energy_kwh_per_day*365*electricity_eur_kwh)
        # Reduction of *seeding component only*; seeding share of gross farm costs not
        # known here. 5% share and 50% saved are arbitrary sensitivities.
        annual_farm_spend = dry*1e6*p['farm']['base_eur_t']
        seed_share = .05
        avoided_seed = .50
        reseeding_savings_eur = annual_farm_spend*seed_share*avoided_seed
        combined_delta_beur = (annual_robot_eur-reseeding_savings_eur)/1e9
        rows.append(dict(yield_dry_t_ha_y=yield_t_ha,lp_energy_supply_beur=r['total_cost_beur'],
                         farm_area_km2=area,kelp_dry_mt_y=dry,kelp_share_pct=r['kelp_share_pct'],
                         robots_assumed=robot_count,robot_annual_cost_beur=annual_robot_eur/1e9,
                         avoided_reseeding_beur=reseeding_savings_eur/1e9,
                         robot_net_operating_sensitivity_beur=combined_delta_beur,
                         indicative_total_beur=r['total_cost_beur']+combined_delta_beur,
                         warning='hypothetical robot economics; no field validation'))
    # Low-speed propulsive drag, deployed versus stowed, excludes hotel-load and tool power.
    rho=1025.; v=.25; distance=1500.; eta=.35
    CdA_stowed=.025; CdA_deployed=.095
    energy = {mode:(rho/2*CdA*v*v*distance/eta)/3.6e6 for mode,CdA in (('stowed',CdA_stowed),('deployed',CdA_deployed))}
    payload = dict(method='screening sensitivity; not calibrated / experimentally validated',
                   cases=rows,assumptions=dict(robot_density_per_km2=2,robot_capex_eur=8000,robot_life_y=5,
                   robot_opex_fraction_of_capex_y=.15,robot_electricity_kwh_per_day=.4,
                   electricity_eur_per_kwh=.12,gross_farm_cost_fraction_for_seeding=.05,
                   seeding_cost_avoided_fraction=.50,added_growth_is_not_a_measured_robot_effect=True,
                   drag_model='0.5 * seawater_density * CdA * speed^2 * distance / thruster_efficiency',
                   seawater_density_kg_m3=rho,water_speed_m_s=v,mission_distance_m=distance,
                   propulsive_efficiency=eta,stowed_CdA_m2=CdA_stowed,deployed_CdA_m2=CdA_deployed),
                   indicative_propulsive_kwh_per_1500m=energy,
                   caveats=['Higher yield is an independent sensitivity, NOT predicted from the robots.',
                            'Seeding savings assumed, not double-count verified against base cultivation cost.',
                            'Robot costs are illustrative, not quotes; density/area relationship is unspecified.',
                            'The national LP may optimize a different kelp share when costs/yields change.',
                            'Stowed arms reduce snagging and flow drag, but low-speed propulsive energy is a small part of total duty energy.'])
    (OUT/'robotic_farm_sensitivity.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
    with (OUT/'robotic_farm_sensitivity.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    fig,ax=plt.subplots(figsize=(8.2,4.8),dpi=170)
    x=np.array([row['yield_dry_t_ha_y'] for row in rows]); y=np.array([row['lp_energy_supply_beur'] for row in rows]); area=np.array([row['farm_area_km2'] for row in rows])
    ax.plot(x,y,'o-',lw=1.7,label='Existing national LP: energy-supply cost')
    ax.plot(x,[row['indicative_total_beur'] for row in rows],'s--',lw=1.4,label='LP + hypothetical robotic cost less reseeding saving')
    ax.set_xlabel('Assumed Atlantic kelp yield (dry tonnes ha⁻¹ yr⁻¹)')
    ax.set_ylabel('National annual modeled cost (€ billion yr⁻¹)')
    ax.grid(alpha=.25);ax.legend(loc='best',fontsize=8)
    ax.set_title('Exploratory yield and farm-maintenance sensitivity (not a forecast)')
    ax.text(.01,-.26,'20 t/ha is already in original learning case. 25 t/ha and robot effects are not validated in Spain.',transform=ax.transAxes,fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT/'fig12_robotic_yield_sensitivity.png',bbox_inches='tight')
    fig.savefig(OUT/'fig12_robotic_yield_sensitivity.pdf',bbox_inches='tight')
    plt.close(fig)
    print(json.dumps({'cases':rows,'propulsive_kwh':energy},indent=2))

if __name__=='__main__':run()
