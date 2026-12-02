"""Concept-stage physical screening; NO additional credits inside baseline Spain LP.

1) buoyancy of sorted PP/HDPE around a stainless-steel tension member, and
2) energy / heat / freshwater split for a coastal CSP/biorefinery/MED concept.
All components and recoverable waste-heat fractions require pilot validation.
"""
import json,csv,math
from pathlib import Path
OUT=Path(__file__).resolve().parent/'outputs'
OUT.mkdir(exist_ok=True)
steel=8000.;seawater=1025.;core_radius=.005 # steel cable ~10 mm dia
rows=[]
for polymer,rho in [('PP_scenario',900.),('HDPE_scenario',950.)]:
    # Solve neutral bulk density: rho_m Ac + rho_p(A-Ac) = rho_w A.
    outside_r=core_radius*math.sqrt((steel-rho)/(seawater-rho))
    jacket_outer_r=.010 # 20 mm OD screening geometry
    ac=math.pi*core_radius**2
    ap=math.pi*(jacket_outer_r**2-core_radius**2)
    net_kg_m=seawater*(ac+ap)-steel*ac-rho*ap
    rows.append(dict(polymer=polymer,assumed_density_kg_m3=rho,core_diameter_mm=10.,
     neutral_buoyancy_outer_diameter_mm=2*outside_r*1000,
     example_20mm_outer_shell_net_lift_kg_m=net_kg_m,
     separate_sealed_air_void_L_m_to_neutral=max(0,-net_kg_m)/seawater*1000))
energy=[]
thermal_power_mw=100.;capacity_factor=.35;steam_efficiency=.30;rejected_heat_use_fraction=.60
MED_kwh_th_m3=70.
for refinery_share in (0.,.25,.50):
 refinery_heat_mw=thermal_power_mw*refinery_share
 to_turbine=thermal_power_mw-refinery_heat_mw
 output_mw=to_turbine*steam_efficiency
 recoverable_mw=to_turbine*(1-steam_efficiency)*rejected_heat_use_fraction
 water_m3_h=recoverable_mw*1000/MED_kwh_th_m3
 energy.append(dict(heat_allocated_to_refinery_fraction=refinery_share,refinery_process_heat_MW_th=refinery_heat_mw,
 electricity_MW_e=output_mw,recovered_heat_for_MED_MW_th=recoverable_mw,
 distilled_freshwater_m3_h_during_operation=water_m3_h,
 annual_water_million_m3_at_CF_0_35=water_m3_h*8760*capacity_factor/1e6,
 annual_electricity_GWh=output_mw*8760*capacity_factor/1000))
obj={'polymer_float_design':rows,'coastal_csp_trigeneration':energy,
 'assumptions':{'marine_grade_stainless_316_density_kg_m3':steel,'seawater_density_kg_m3':seawater,'PP_HDPE_must_be_sorted':True,
 'CSP_thermal_input_MW':thermal_power_mw,'CSP_equivalent_full_load_fraction':capacity_factor,
 'steam_cycle_efficiency_without_integrated_extraction':steam_efficiency,
 'usable_heat_fraction_at_correct_grade':rejected_heat_use_fraction,'MED_kwh_thermal_per_m3':MED_kwh_th_m3},
 'limitations':['Recycled ocean plastics contain mixed species/contaminants; property inputs apply only to certified sorted feed.',
 'Plastic coating is not itself a reliable buoyancy device; separate sealed float displacement and structural moorings required.',
 '316 stainless cable crevice corrosion, yield strength, anchorage fatigue and marine microplastic shedding are NOT modelled.',
 'Seawater does not enter turbine high pressure boiler: separate purified condensate cycle and brine/MED loop required.',
 'Solar irradiance at northern Spanish kelp ports can be substantially lower than high-DNI southern sites.',
 'Turbine heat recovery can reduce electrical efficiency; output assumes no coupling penalty and thus is upper-bound.',
 'Fouling, capital, brine ecological management, water polishing/energy, transport of wet kelp are not integrated.',
 'Potential freshwater and recycling benefits are NOT credited in national headline cost or GHG calculations.']}
(OUT/'circular_services_sensitivity.json').write_text(json.dumps(obj,indent=2),encoding='utf-8')
for nm,data in [('polymer_buoyancy_sensitivity.csv',rows),('coastal_csp_trigeneration_sensitivity.csv',energy)]:
 with (OUT/nm).open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=data[0].keys());wr.writeheader();wr.writerows(data)
print(json.dumps(obj,indent=2))
