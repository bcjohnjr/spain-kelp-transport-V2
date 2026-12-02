"""Exploratory Spain kelp-farm WILD FISHERY LANDINGS screen; not biological forecast.

Source anchor: Eger et al. (2023) Nature Communications 14, 1894 estimated
2,380 kg ha-1 yr-1 of associated wild-kelp-forest total fishery production,
including high-value invertebrates (NOT a finfish-farm output figure).

No empirical conversion from cultivated Spanish Saccharina to local new finfish
production exists. Coefficients below are independently declared HYPOTHESES.
The model must NOT count displaced wild fish as net new production, or add
fishery revenue to the national fuel LP or greenhouse gas accounting.

Only the model's shelf+slope farm footprint is treated as even potentially
comparable to nearshore forest habitat. Deep-farm fish yield set to zero for
this screen due lack of evidence and geographical/ecological mismatch.
"""
import csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'; OUT.mkdir(exist_ok=True)
FOREST_REFERENCE_KG_HA_Y=2380.0
# Realized habitat fraction of *coastal/shelf+slope* farm area; all factors
# intentionally hypothetical. 'production ratio' is a discounted cross-habitat
# TRANSFER, not a measurement or predictive relationship.
SCENARIOS={
 'conservative': dict(eligible_fraction=0.10, kelp_farm_vs_natural_ratio=0.05, finfish_share_of_all_associated_fisheries=0.25, sustainable_catch_fraction=0.10),
 'central_exploratory': dict(eligible_fraction=0.50, kelp_farm_vs_natural_ratio=0.20, finfish_share_of_all_associated_fisheries=0.35, sustainable_catch_fraction=0.20),
 'optimistic_unvalidated': dict(eligible_fraction=1.00, kelp_farm_vs_natural_ratio=0.35, finfish_share_of_all_associated_fisheries=0.50, sustainable_catch_fraction=0.30),
 'natural_forest_904kg_all_species_invalid_upper_bound': dict(eligible_fraction=1.00, kelp_farm_vs_natural_ratio=1.00, finfish_share_of_all_associated_fisheries=1.00, sustainable_catch_fraction=0.38),
}


def analyze():
 import optimise as o
 from paper_analyses import build_case
 rows=[]
 for y in (15.,20.,25.):
  p=build_case(overrides={'zone_yield': {k:y for k in ('nor_shelf','nor_slope','nor_deep')}})
  r=o.solve(p)
  shelf_km2=float(sum(r['kelp_by_zone_km2'].get(z,0) for z in ('nor_shelf','nor_slope')))
  deep_km2=float(r['kelp_total_km2']-shelf_km2)
  for scenario, a in SCENARIOS.items():
   eligible_ha = shelf_km2*100*a['eligible_fraction']
   finfish_prod_t = eligible_ha*FOREST_REFERENCE_KG_HA_Y*a['kelp_farm_vs_natural_ratio']*a['finfish_share_of_all_associated_fisheries']/1000
   landings_t=finfish_prod_t*a['sustainable_catch_fraction']
   rows.append(dict(kelp_dry_yield_t_ha_y=y,scenario=scenario,
                    model_total_farm_km2=r['kelp_total_km2'],model_shelf_slope_farm_km2=shelf_km2,
                    excluded_deep_farm_km2=deep_km2,eligible_fraction=a['eligible_fraction'],
                    eligible_nearshore_ha=eligible_ha,forest_reference_all_taxa_kg_ha_y=FOREST_REFERENCE_KG_HA_Y,
                    farm_ratio_UNVALIDATED=a['kelp_farm_vs_natural_ratio'],
                    finfish_share_UNVALIDATED=a['finfish_share_of_all_associated_fisheries'],
                    sustainable_catch_fraction_UNVALIDATED=a['sustainable_catch_fraction'],
                    illustrative_finfish_production_t_y=finfish_prod_t,
                    illustrative_annual_landings_t_y=landings_t,
                    hypothetical_gross_receipts_million_eur_y=landings_t*3.0/1000,
                    caveat='No verified new Spanish farm finfish production. No commercial, legal, or net-new-stock inference.'))
 # Output results without crediting fisheries into national energy optimization.
 csv_path=OUT/'kelp_fish_fisheries_sensitivity.csv'
 with csv_path.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 obj={'title':'Illustrative farm-associated fishery sensitivity for Spain',
      'source_anchor':{'natural_kelp_all_associated_fisheries_production_kg_ha_year':2380,
                       'citation':'Eger et al. 2023 Nature Communications doi:10.1038/s41467-023-37385-0',
                       'important':'Includes invertebrates and other economically exploited species. Natural habitat != seasonal suspended farms.'},
      'scenario_inputs':SCENARIOS,'rows':rows,
      'pricing_illustrative':{'first_sale_eur_kg_assumed':3.0,'gross_receipts_only':'Does not subtract robot, processing, vessel, icing, cold-chain, spoilage, license, safety, or maintenance costs'},
      'boundary':{'deep_farm_productivity_credited':0,'net_new_fish_production_established':False,
                  'added_to_energy_lp':False,'added_to_ghg':False,'voluntary_marine_protection_required':True},
      'critical_limitations':['Zero-harvest scenario is plausible; some temperate cultivated Saccharina sites showed no fish habitat enhancement.',
                             'Catching fish aggregated from existing wild stocks is not the same as creating additional fish biomass.',
                             'All coefficients are hypothetical and are NOT probability-weighted or verified for Spain.',
                             'The natural-kelp all-taxa 904 kg/ha harvested figure is a deliberately invalid farm-finfish extrapolation, not a candidate forecast.',
                             'Area is broad model zone footprint, not measured underwater canopy or 12-month fish habitat.',
                             'No species-specific stock assessment, minimum-size, seasonal closure, quota, bycatch or vessel permit data included.',
                             'EU Regulation 2019/1241 Article 7 prohibits marine catch/harvest methods using electric current; electric stunning at the underwater hook is excluded from legal/commercial modeled operations.',
                             'No verified catch per hook-hour, robot duty cycle, fish behavior, or storage/logistics; do not infer viability from calculated gross receipts.']}
 (OUT/'kelp_fish_fisheries_sensitivity.json').write_text(json.dumps(obj,indent=2),encoding='utf-8')
 # Comparison plot, log axis uses all cases; exclude the intentionally invalid benchmark from visualized modeled cases
 fig,ax=plt.subplots(figsize=(8.0,4.5),dpi=160)
 plotted=['conservative','central_exploratory','optimistic_unvalidated']
 for name,mark in zip(plotted,['o','s','^']):
  y=[q['illustrative_annual_landings_t_y'] for q in rows if q['scenario']==name]
  ax.plot([15,20,25],np.array(y)/1000,marker=mark,label=name.replace('_',' ').capitalize(),linewidth=1.7)
 ax.set_title('Wild-fish landings sensitivity — no observed Spanish farm yields')
 ax.set_xlabel('Assumed Atlantic sugar-kelp yield (dry t ha⁻¹ yr⁻¹)')
 ax.set_ylabel('Illustrative annual finfish landings (thousand tonnes)')
 ax.set_xticks([15,20,25])
 ax.grid(alpha=.25)
 ax.legend(fontsize=8)
 ax.text(0,-.27,'Only shelf and slope farms are eligible. Deep-ocean farms = zero assumed catch.\nAll habitat, finfish and harvest factors are unvalidated hypotheses.',transform=ax.transAxes,fontsize=8,va='top')
 fig.tight_layout()
 fig.savefig(OUT/'fig13_exploratory_fish_landings.png',bbox_inches='tight')
 fig.savefig(OUT/'fig13_exploratory_fish_landings.pdf',bbox_inches='tight')
 plt.close(fig)
 print(json.dumps({'rows':[{k:q[k] for k in ('kelp_dry_yield_t_ha_y','scenario','model_total_farm_km2','model_shelf_slope_farm_km2','illustrative_annual_landings_t_y','hypothetical_gross_receipts_million_eur_y')} for q in rows]},indent=2))
 return rows

if __name__=='__main__':analyze()
