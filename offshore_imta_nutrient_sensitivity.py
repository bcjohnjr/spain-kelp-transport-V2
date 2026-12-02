"""Marine fish–kelp IMTA mass balance and conditional depth-cycling relief.

EXPLORATORY SCREEN: no observed Spanish deep-water kelp/fish co-farm data.
Run: python offshore_imta_nutrient_sensitivity.py

Important physical distinctions:
 (a) Aggregation of wild or released fish does not automatically add nutrients.
 (b) Fish feed is an external nutrient source; fish waste is not 'free'.
 (c) Only dissolved/extractable waste locally captured by kelp is credited.
 (d) Co-located fish are NOT modeled as remaining in unenclosed farms.
 (e) A conditional reduction in avoided depth-cycling cost is calculated at FIXED
     kelp allocation, not a rerun of the national fuel optimization.
 (f) No revenues or savings are added to the published Spanish fuel LP.

Biogeochemical inputs deliberately transparent/illustrative. Peer-reviewed
references and the original model are cited in the accompanying README.
"""
from __future__ import annotations
import csv, json, math
from dataclasses import asdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from deep_farm import FarmCost, ZONES, CRF

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'; OUT.mkdir(exist_ok=True)

# Fish feed nutrient balance per tonne of wet-weight market fish harvested.
FCR=1.50 # t feed/t fish, illustrative; feed-based species commonly 1.3-1.7
FEED_PROTEIN=0.40  # 40% crude protein
FEED_P=0.012  # t elemental P per tonne of feed, illustrative
FISH_N_RETAINED=0.028 # t elemental N/t whole wet fish, illustrative
FISH_P_RETAINED=0.005 # t elemental P/t wet fish, illustrative
DISSOLVED_N_SHARE=0.70 # fraction of residual N becoming kelp-accessible dissolved N (hypothesis)
DISSOLVED_P_SHARE=0.40 # fraction of residual P kelp-accessible (hypothesis)
KELP_P_DRY_FRAC=0.002 # 0.2% P in dry tissue, illustrative; original LP tracks N not P
SPAIN_MARINE_FINFISH_2024_T=65154  # Mercasa/MAPA/APROMAR context, approximate
FEED_PRICE_EUR_PER_T=1200.0 # illustrative purchase price, not sourced Spanish contract quote
FISH_FIRST_SALE_EUR_PER_T=4000.0 # illustrative ONLY; no net margins inferred

FEED_N_TONNE=FCR*(FEED_PROTEIN/6.25)
N_RESIDUAL_T_PER_T_FISH=max(0,FEED_N_TONNE-FISH_N_RETAINED)
N_DIN_T_PER_T_FISH=N_RESIDUAL_T_PER_T_FISH*DISSOLVED_N_SHARE
P_RESIDUAL_T_PER_T_FISH=max(0, FCR*FEED_P-FISH_P_RETAINED)
P_BIO_T_PER_T_FISH=P_RESIDUAL_T_PER_T_FISH*DISSOLVED_P_SHARE

CAPTURE_CASES={'dilute_5pct':.05,'central_20pct':.20,'favorable_50pct':.50}
FISH_ANNUAL_T=(65154,250000,1000000,5000000)


def baseline_rows():
 """Extract FULL LP outcomes from original yield cases, no new optimizer physics."""
 import optimise as opt
 from paper_analyses import build_case
 rows=[]
 for y in (15.,20.,25.):
  r=opt.solve(build_case(overrides={'zone_yield':{k:y for k in ('nor_shelf','nor_slope','nor_deep')}}))
  p=build_case(overrides={'zone_yield':{k:y for k in ('nor_shelf','nor_slope','nor_deep')}})
  fc=FarmCost(**p['farm'])
  cycle_ann_per_km2=fc.depth_cycle_capex_km2*CRF(fc.rate,fc.depth_cycle_life)+fc.depth_cycle_opex_km2
  zone_areas=r['kelp_by_zone_km2']
  nutrient_N_t=0.;nutrient_P_t=0.;total_dry=0.;eligible_area=0.
  zones=[]
  for key in ('nor_slope','nor_deep'):
   a=float(zone_areas.get(key,0))
   z=ZONES[key]
   prod=a*100*y # each km2 = 100ha; yield tDW/ha
   need_n=prod*z.n_frac*(1-z.natural_n_share)
   need_p=prod*KELP_P_DRY_FRAC*(1-z.natural_n_share)
   nutrient_N_t+=need_n;nutrient_P_t+=need_p;total_dry+=prod
   eligible_area+=a
   zones.append(dict(zone=key,farm_area_km2=a,kelp_dry_t_y=prod,supplemental_N_t_y=need_n,supplemental_P_t_y_screen_only=need_p))
  assert total_dry<=r['kelp_dry_mt']*1e6+1 # can include shelf beyond
  methods=r.get('kelp_by_nutrient_method_km2',{})
  # No farm-km2 method cross-tab by zone. Use upper bound for cycle relief
  # only where cycle is used. If other methods used, the max benefit lower.
  depth_area=min(eligible_area,float(methods.get('depth_cycling',0))) if methods else eligible_area
  rows.append(dict(yield_dry_t_ha_y=y,existing_lp_cost_billion_eur_y=r['total_cost_beur'],
     total_farms_km2=r['kelp_total_km2'],shelf_slope_km2=float(zone_areas.get('nor_shelf',0)+zone_areas.get('nor_slope',0)),
     deep_farms_km2=float(zone_areas.get('nor_deep',0)),
     eligible_slope_plus_deep_km2=eligible_area,kelp_slope_plus_deep_dry_t_y=total_dry,
     supplemental_N_t_y=nutrient_N_t,supplemental_P_t_y_screen_only=nutrient_P_t,
     cycle_annual_eur_per_km2=cycle_ann_per_km2,
     max_avoided_cycle_billion_eur_y=depth_area*cycle_ann_per_km2/1e9,
     cycle_area_km2_assumed=depth_area,zone_details=zones,depth_method_area_from_LP=methods))
 return rows


def analyze():
 bases=baseline_rows()
 rows=[]
 for case in bases:
  for capname,cap in CAPTURE_CASES.items():
   effective_N_t_per_tfish=N_DIN_T_PER_T_FISH*cap
   effective_P_t_per_tfish=P_BIO_T_PER_T_FISH*cap
   fish_needed_N=case['supplemental_N_t_y']/effective_N_t_per_tfish
   fish_needed_P=case['supplemental_P_t_y_screen_only']/effective_P_t_per_tfish
   fish_needed=max(fish_needed_N,fish_needed_P)
   for fish in FISH_ANNUAL_T+(fish_needed,):
    cover_n=min(1.0,fish*effective_N_t_per_tfish/case['supplemental_N_t_y'])
    cover_p=min(1.0,fish*effective_P_t_per_tfish/case['supplemental_P_t_y_screen_only'])
    conservative_coverage=min(cover_n,cover_p)
    # This is an optimistic proportional-savings *bound*: fixed farm layout,
    # linear relief, no min equipment size, seasonal mismatches or other cycles.
    max_cycle_savings=conservative_coverage*case['max_avoided_cycle_billion_eur_y']
    rows.append(dict(yield_dry_t_ha_y=case['yield_dry_t_ha_y'],
      case=capname,kelp_capture_fraction=cap,
      market_fish_t_y=fish,
      annual_feed_t_y=fish*FCR,
      annual_feed_spending_billion_eur_y=fish*FCR*FEED_PRICE_EUR_PER_T/1e9,
      gross_fish_sales_billion_eur_y=fish*FISH_FIRST_SALE_EUR_PER_T/1e9,
      N_delivered_to_kelp_t_y=fish*effective_N_t_per_tfish,
      P_delivered_to_kelp_t_y_screen_only=fish*effective_P_t_per_tfish,
      N_coverage_fraction=cover_n,P_coverage_fraction=cover_p,
      conservative_combined_nutrient_coverage_fraction=conservative_coverage,
      max_cycle_relief_billion_eur_y_before_fish_cost=max_cycle_savings,
      farm_N_requirement_t_y=case['supplemental_N_t_y'],
      farm_P_requirement_t_y_screen_only=case['supplemental_P_t_y_screen_only'],
      multiples_of_Spain_2024_marine_finfish=fish/SPAIN_MARINE_FINFISH_2024_T,
      benchmark='theoretical_N_P_balance' if math.isclose(fish,fish_needed,rel_tol=1e-7) else 'explicit_fish_output_sensitivity',
      note='NOT empirical deep-farm finfish prediction; no legally approved open stocking; upper-bound depth-cycle relief and fish costs not integrated into LP'))
 import pandas as pd
 df=pd.DataFrame(rows)
 df.to_csv(OUT/'offshore_imta_nutrient_sensitivity.csv',index=False)
 src={'model':'Separate conditional IMTA nutrient and cycling screen anchored to original Spain national energy LP',
   'reproduction':'python offshore_imta_nutrient_sensitivity.py',
   'fish_N_balance':{'feed_n_t_per_t_fish':FEED_N_TONNE,'nitrogen_retained_t_per_t_fish':FISH_N_RETAINED,
                     'gross_waste_n_t_per_t_fish':N_RESIDUAL_T_PER_T_FISH,
                     'dissolved_share_hypothesis':DISSOLVED_N_SHARE,'dissolved_N_t_per_t_fish':N_DIN_T_PER_T_FISH},
   'fish_P_balance':{'feed_p_t_per_t_fish':FCR*FEED_P,'fish_p_retained_t_per_t_fish':FISH_P_RETAINED,
                     'gross_waste_p_t_per_t_fish':P_RESIDUAL_T_PER_T_FISH,
                     'bioavailable_share_hypothesis':DISSOLVED_P_SHARE,'bioavailable_P_t_per_t_fish':P_BIO_T_PER_T_FISH},
   'assumptions':{'FCR_t_feed_per_t_market_fish':FCR,'feed_protein':FEED_PROTEIN,'feed_p':FEED_P,'fish_n_retained':FISH_N_RETAINED,
                'fish_p_retained':FISH_P_RETAINED,'P_kelp_tissue_dry_fraction_screen_only':KELP_P_DRY_FRAC,
                'capture_fractions':CAPTURE_CASES,'output_sensitivity_tonnes_fish':FISH_ANNUAL_T,
                'Spanish_marine_finfish_2024_t_reported':SPAIN_MARINE_FINFISH_2024_T,
                'feed_price_eur_t_illustrative':FEED_PRICE_EUR_PER_T,
                'fish_sale_eur_t_illustrative':FISH_FIRST_SALE_EUR_PER_T},
   'fuel_optimization_unchanged':True,
   'not_modeled':['Fish carrying capacity, site water current and advective nutrient loss (lumped into capture factor)',
                  'Feed supply sourcing, external food system competition, fish mortalities and health',
                  'Fish cages anchoring/biomass density and storm survival',
                  'Nutrient mineralization and time lag, local eutrophication, oxygen and benthic impacts',
                  'Farm nutrient plume residence and species-specific temperatures',
                  'Fish processing, permits, fish mortality, fishing robots and any independent cost-profit analysis',
                  'Nitrogen and phosphorus field data for Spanish deep farm sites',
                  'Robust mandatory full environmental assessment'],
   'caveats':['Fish aggregation is NOT net creation or guaranteed nutrient import.',
              'Uncontained hatchery fry will not be geographically confined by kelp farm lines.',
              'Positive nutrient capture from fed stock does not prove it is economically preferable to cycling.',
              'The complete cycling-cost relief is only an upper bound conditional on feasible capture, stable yields and removal of infrastructure.',
              '2024 marine finfish reference used only as an order-of-magnitude scale check.',
              'P calculations are new SCREEN assumptions and are not part of original national LP.',
              'The Norwegian literature IMTA yields 45.5 vs 22.6 are FRESH tonnes/ha not DRY tonnes/ha; dry 5.4 vs 3.4, respectively.']}
  
 with (OUT/'offshore_imta_nutrient_sensitivity.json').open('w',encoding='utf8') as f:
  json.dump({**src,'fixed_lp_baselines':bases,'rows':rows},f,indent=2,allow_nan=False)
 central=df[(df.yield_dry_t_ha_y==20)&(df.kelp_capture_fraction==.2)]
 target=central[central.benchmark=='theoretical_N_P_balance'].iloc[0]
 fig,ax=plt.subplots(figsize=(8.8,5.2),dpi=175)
 relevant=df[(df.yield_dry_t_ha_y==20)&(df.benchmark=='explicit_fish_output_sensitivity')]
 for cap,group in relevant.groupby('kelp_capture_fraction'):
  ax.plot(group.market_fish_t_y/1e6,100*group.conservative_combined_nutrient_coverage_fraction,marker='o',label=f'{cap*100:.0f}% local capture')
 ax.axhline(100,color='gray',lw=.8,ls='--')
 ax.axvline(SPAIN_MARINE_FINFISH_2024_T/1e6,color='gray',lw=.8,ls=':')
 ax.set_xscale('log');ax.set_ylim(0,110)
 ax.set_xlabel('Annual fed-fish production co-located with kelp (million tonnes; log axis)')
 ax.set_ylabel('Max. share of N and P supplement potentially replaced (%)')
 ax.set_title('Fish-derived nutrients cannot be assumed to replace deep-ocean cycling')
 ax.legend(loc='upper left',fontsize=8)
 ax.grid(alpha=.22)
 fig.text(.11,.015,'Unvalidated nutrient-capture efficiencies; at fixed 20 dry t/ha sugar-kelp LP geography.\nExcludes cage/feed/environmental limits; output is a scenario screen, NOT a production forecast.',fontsize=8)
 fig.subplots_adjust(bottom=.22)
 fig.savefig(OUT/'fig14_offshore_imta_nutrient_screen.png',bbox_inches='tight')
 fig.savefig(OUT/'fig14_offshore_imta_nutrient_screen.pdf',bbox_inches='tight')
 plt.close(fig)
 print(json.dumps({'baseline_20':next(x for x in bases if x['yield_dry_t_ha_y']==20),
     'n_din_kg_per_t_fish':N_DIN_T_PER_T_FISH*1000,
     'central_fish_required_t':target.market_fish_t_y,
     'central_fish_required_multiple_spain':target.multiples_of_Spain_2024_marine_finfish,
     'central_250kt_coverage_pct':float(central[central.market_fish_t_y==250000].iloc[0].conservative_combined_nutrient_coverage_fraction*100)},indent=2))
 return bases,df

if __name__=='__main__': analyze()
