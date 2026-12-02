"""Incremental elemental N/P/K ledger, per dry tonne. Scenario coefficients."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parent
E=('n','p','k')
with (ROOT/'crop_nutrients.csv').open() as f:
    DATA={r['stream']:[float(r[x+'_kg_t']) for x in E] for r in csv.DictReader(f)}
def ledger(row,a):
    exp=DATA[row['stream']]; b=a['biochar_feed_fraction']; h=1-b; sea=a['seaweed_dry_t_per_t']; out={}; cost=0
    for j,k in enumerate(E):
        x=exp[j]; av=h*x*a['htl_aqueous_partition'][j]*a['htl_aqueous_available'][j]; sv=h*x*a['htl_solid_partition'][j]*a['htl_solid_available'][j]; bv=b*x*a['biochar_available_fraction'][j]; w=min(sea*a['seaweed_npk_kg_t'][j]*a['seaweed_available_fraction'][j],max(0,x-av-sv-bv)); gap=max(0,x-av-sv-bv-w)
        out.update({k+'_export_kg_t':x,k+'_aqueous_kg_t':av,k+'_hydrochar_kg_t':sv,k+'_biochar_kg_t':bv,k+'_seaweed_kg_t':w,k+'_mineral_kg_t':gap,k+'_unrecovered_kg_t':x-av-sv-bv,k+'_balance_kg_t':av+sv+bv+w+gap-x});cost+=gap*a['mineral_eur_kg_npk'][j]
    out.update(soil_cost_eur_t=cost+h*a['htl_nutrient_treatment_eur_t']+sea*a['seaweed_delivered_eur_t']+b*a['biochar_processing_eur_t'],mineral_cost_eur_t=cost,biomass_biochar_t_t=b*a['biochar_mass_yield'],htl_hydrochar_t_t=h*a['htl_solid_mass_yield'],seaweed_t_t=sea,crop_carbon_export_t_t=a['residue_carbon_fraction'],biochar_carbon_t_t=b*a['biochar_mass_yield']*a['biochar_carbon_fraction'],hydrochar_carbon_t_t=h*a['htl_solid_mass_yield']*a['hydrochar_carbon_fraction'])
    target=out['crop_carbon_export_t_t']*a['residue_retention_fraction']; retained=out['biochar_carbon_t_t']*a['biochar_retention_fraction']+out['hydrochar_carbon_t_t']*a['hydrochar_retention_fraction']+sea*a['seaweed_carbon_fraction']*a['seaweed_carbon_retention_fraction']; deficit=max(0,target-retained)
    extra=deficit/(a['external_biochar_carbon_fraction']*a['external_biochar_retention_fraction']) if a['soc_proxy_required'] else 0
    out.update(soc_proxy_target_t_t=target,soc_proxy_internal_t_t=retained,soc_proxy_deficit_t_t=deficit,external_biochar_t_t=extra,soc_proxy_remaining_t_t=max(0,deficit-extra*a['external_biochar_carbon_fraction']*a['external_biochar_retention_fraction']),external_biochar_cost_eur_t=extra*a['external_biochar_eur_t'], mineral_embodied_kgco2e_t=sum(out[k+'_mineral_kg_t']*a['mineral_embodied_kgco2e_per_kg_npk'][j] for j,k in enumerate(E)))
    out['soil_cost_eur_t']+=out['external_biochar_cost_eur_t']
    return out
