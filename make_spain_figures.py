"""Generate new figures and source-data CSVs directly from scenario outputs."""
from pathlib import Path
import json,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parent
R={i['case']:i for i in json.loads((ROOT/'spain_results.json').read_text())}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
def save(fig,stem):
    fig.savefig(ROOT/(stem+'.svg'),bbox_inches='tight');fig.savefig(ROOT/(stem+'.tif'),dpi=600,bbox_inches='tight',pil_kwargs={'compression':'tiff_lzw'});fig.savefig(ROOT/(stem+'.png'),dpi=180,bbox_inches='tight');plt.close(fig)
def main():
    names=['matched_no_crop','central','soec_only','soil_soc_proxy','soil_soc_proxy_limited_char','strict','drought_60pct','original']
    labels=['No crop fuel (matched)','Crop HTL + methane pyrolysis','Crop HTL + steam electrolysis','Soil-C proxy + extra biochar','Soil-C proxy, char constrained','Evidence-restricted inventory','60% crop availability','Inherited residue-FT comparator']
    fig,ax=plt.subplots(figsize=(8,4.7),layout='constrained');vals=[R[n]['system_beur'] for n in names];y=np.arange(len(names));ax.barh(y,vals,color=['#8c8c8c','#28776c','#557da3','#4d9d80','#b88e56','#779eab','#b88e56','#8c8c8c']);ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,72);ax.set_xlabel('Annual system cost (billion EUR)');ax.axvline(R['central']['fossil_oct2026_beur'],color='#555555',ls='--',lw=1);ax.axvline(R['central']['fossil_2025_beur'],color='#999999',ls=':',lw=1);ax.text(R['central']['fossil_oct2026_beur'],1.015,'Oct 2026 fossil',ha='right',transform=ax.get_xaxis_transform(),fontsize=9);ax.text(R['central']['fossil_2025_beur'],1.015,'2025 fossil',ha='right',transform=ax.get_xaxis_transform(),fontsize=9);[ax.text(v+.5,j,f'{v:.2f}',va='center',fontsize=9) for j,v in enumerate(vals)];save(fig,'Fig1_costs')
    c=R['central'];fig,ax=plt.subplots(figsize=(7.1,3.8),layout='constrained');left=np.zeros(3);keys=['aqueous','hydrochar','biochar','seaweed','mineral'];labels=['Treated HTL liquid','HTL solids','Biomass biochar','Seaweed','External N–P–K'];colors=['#2d827c','#73aaa0','#a77c51','#8aa33f','#b5b5b5'];
    for key,label,color in zip(keys,labels,colors):
        vals=np.array([100*c['soil_'+k+'_'+key+'_kt']/c['soil_'+k+'_export_kt'] for k in ('n','p','k')]);ax.barh(np.arange(3),vals,left=left,label=label,color=color,edgecolor='white',linewidth=.5);left+=vals
    ax.set_yticks(np.arange(3),['N: 63.18 kt','P: 9.12 kt','K: 97.06 kt']);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel('Share of incremental nutrient export replaced (%)');ax.legend(loc='upper center',bbox_to_anchor=(.5,-.22),ncol=2,frameon=False,fontsize=9);save(fig,'Fig2_nutrients')
    from spain_htl import A,physics
    gas=np.linspace(15,75,121);fig,ax=plt.subplots(figsize=(7,4.2),layout='constrained');
    for capex,color in [(1500,'#5d97a6'),(2500,'#28776c'),(4500,'#b17f4b')]:
        a={**A,'reactor_capex_eur_kwth':capex}; ax.plot(gas,[physics({**a,'gas_eur_mwh_lhv':v},'pyro')['h2_eur_kg'] for v in gas],color=color,label=f'Pyrolysis, €{capex:,}/kWth');ax.plot(gas,[physics(a,'soec')['h2_eur_kg']]*len(gas),color=color,ls='--',label=f'SOEC, €{capex:,}/kWth')
    ax.axvline(35,color='#555555',ls=':',lw=1);ax.set_xlabel('Delivered natural gas price (EUR/MWh LHV)');ax.set_ylabel('Hydrogen cost (EUR/kg H₂)');ax.legend(fontsize=8,frameon=False,ncol=2);save(fig,'Fig3_hydrogen')
if __name__=='__main__':main()
