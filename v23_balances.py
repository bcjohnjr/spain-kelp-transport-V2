"""V23: reconstruct nutrient and retained soil-carbon proxy from frozen allocation ledgers.
No new LP or extra credit; the V14 central terrestrial allocation reconciles to V20.
All mass units in the output are elemental kt N/P/K or Mt C, not fertilizer mass or CO2.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
R=Path(__file__).resolve().parent

def balances():
    a=pd.read_csv(R/'v14_allocations.csv'); a=a.loc[a.case=='central']
    s=pd.read_csv(R/'v20_scenarios.csv').set_index('case').loc['central']
    b=pd.read_csv(R/'v12_allocations.csv'); b=b.loc[b.case=='conditional_restored_bamboo_low_emissions']
    cfg=json.loads((R/'assumptions_spain.json').read_text())
    for key in ('n','p','k'):
        for k in ('export','mineral'):
            assert np.isclose((a[f'{key}_{k}_kg_t']*a.selected_mt).sum(),s[f'{key}_{k}_kt'])
    assert np.isclose(a.selected_mt.sum(),s.residue_mt)
    assert np.isclose((a.external_biochar_t_t*a.selected_mt).sum(),s.external_char_mt)
    nrows=[]; crows=[]
    for label,df in [('optimistic_residue',a),('conditional_bamboo_V12',b)]:
        def mass(col): return float((df[col]*df.selected_mt).sum())
        for el in 'npk':
            v={x:mass(f'{el}_{x}_kg_t') for x in ('export','aqueous','hydrochar','biochar','seaweed','mineral')}
            nrows.append(dict(case=label,element=el.upper(),export_kt=v['export'],aqueous_kt=v['aqueous'],hydrochar_kt=v['hydrochar'],biochar_kt=v['biochar'],seaweed_kt=v['seaweed'],external_mineral_kt=v['mineral'],residual_kt=sum(v[x] for x in ('aqueous','hydrochar','biochar','seaweed','mineral'))-v['export']))
        internal=mass('soc_proxy_internal_t_t'); target=mass('soc_proxy_target_t_t'); purchase=mass('external_biochar_t_t'); external=purchase*cfg['external_biochar_carbon_fraction']*cfg['external_biochar_retention_fraction']; bio=mass('biochar_carbon_t_t')*cfg['biochar_retention_fraction']; hydro=mass('hydrochar_carbon_t_t')*cfg['hydrochar_retention_fraction']
        crows.append(dict(case=label,feedstock_dry_mt=float(df.selected_mt.sum()),crop_carbon_export_mt_c=mass('crop_carbon_export_t_t'),retained_proxy_target_mt_c=target,internal_biochar_retained_mt_c=bio,internal_hydrochar_retained_mt_c=hydro,other_internal_retained_mt_c=internal-bio-hydro,internal_total_retained_mt_c=internal,external_biochar_dry_mt=purchase,external_retained_mt_c=external,proxy_residual_mt_c=internal+external-target,biomass_biochar_dry_mt=mass('biomass_biochar_t_t'),htl_solid_dry_mt=mass('htl_hydrochar_t_t'),methane_pyrolysis_solid_c_mt=mass('carbon_t_t'),restoration_char_initial_stock_mt=mass('restoration_char_stock_t_t'),restoration_char_annual_equivalent_mt=mass('restoration_char_t_t')))
    return pd.DataFrame(nrows),pd.DataFrame(crows)

def save(fig,filename):
    f=R/filename; fig.savefig(f,dpi=600,facecolor='white',bbox_inches='tight');plt.close(fig)
    with Image.open(f) as im: rgb=im.convert('RGB')
    rgb.save(f,dpi=(600,600),compression='tiff_lzw')

def plots(n,c):
    plt.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
    x=np.arange(3); z=n.loc[n.case=='optimistic_residue']; fig,ax=plt.subplots(figsize=(6.65,4.0),layout='constrained'); bottom=np.zeros(3)
    for col,name,color in [('aqueous_kt','Treated aqueous nutrients','#377d95'),('hydrochar_kt','HTL solids','#55896d'),('biochar_kt','Biomass biochar','#93ad7e'),('seaweed_kt','Seaweed amendment','#b9cead'),('external_mineral_kt','External mineral nutrients','#b88e56')]:
        vals=z[col].to_numpy();ax.bar(x,vals,bottom=bottom,label=name,color=color,width=.56);bottom+=vals
    ax.set_xticks(x,['Nitrogen (N)','Phosphorus (P)','Potassium (K)']);ax.set_ylabel('Plant-available elemental nutrient (kt/yr)');ax.set_ylim(0,125);ax.legend(loc='upper left',fontsize=8,ncol=2,frameon=False);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    for i,v in enumerate(bottom):ax.text(i,v+2,f'{v:.2f}',ha='center',fontsize=9)
    save(fig,'Fig8_NPK_balance.tif')
    z=c.set_index('case').loc['optimistic_residue']; fig,axs=plt.subplots(1,2,figsize=(6.65,3.8),layout='constrained')
    a=axs[0];vals=[z.crop_carbon_export_mt_c,z.retained_proxy_target_mt_c];a.bar([0,1],vals,color=['#7b8692','#387b8b'],width=.58);a.set_xticks([0,1],['Harvested\ncarbon','Retained-C\nproxy target']);a.set_ylabel('Carbon (Mt C/yr)');a.set_ylim(0,4.2);a.set_title('a  Harvest and target',loc='left',fontweight='bold',fontsize=10)
    for i,v in enumerate(vals):a.text(i,v+.08,f'{v:.3f}',ha='center',fontsize=9)
    a=axs[1]; bot=0.
    for val,label,color in [(z.internal_biochar_retained_mt_c,'Biomass biochar','#93ad7e'),(z.internal_hydrochar_retained_mt_c,'HTL solids','#55896d'),(z.other_internal_retained_mt_c,'Other internal','#b9cead'),(z.external_retained_mt_c,'Purchased biochar','#b88e56')]:
        if abs(val)<1e-10:continue
        a.bar([0],[val],bottom=bot,width=.55,color=color,label=label);bot+=val
    a.bar([1],[z.retained_proxy_target_mt_c],color='#387b8b',width=.55);a.set_xticks([0,1],['Retained C\nreplenishment','Proxy\ntarget']);a.set_ylim(0,.82);a.set_ylabel('Retained carbon (Mt C/yr)');a.legend(loc='upper left',fontsize=8,frameon=False);a.set_title('b  Proxy closure',loc='left',fontweight='bold',fontsize=10)
    for i,v in enumerate([bot,z.retained_proxy_target_mt_c]):a.text(i,v+.015,f'{v:.3f}',ha='center',fontsize=9)
    for a in axs:a.grid(axis='y',alpha=.15);a.set_axisbelow(True)
    save(fig,'Fig9_soil_carbon_balance.tif')

def main():
    n,c=balances(); n.to_csv(R/'v23_npk_balance.csv',index=False);c.to_csv(R/'v23_soil_carbon_balance.csv',index=False);plots(n,c)
if __name__=='__main__':main()
