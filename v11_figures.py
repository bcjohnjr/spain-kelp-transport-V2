"""Standalone V11 figures. SVG plus opaque RGB 600 dpi TIFF, no overlapping labels."""
import csv,io
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
ROOT=Path(__file__).resolve().parent

def read(name):
    return {r['case']:r for r in csv.DictReader((ROOT/name).open())}
def f(r,k):return float(r[k])
def export(fig,name):
    fig.savefig(ROOT/(name+'.svg'),bbox_inches=None,facecolor='white');buf=io.BytesIO();fig.savefig(buf,format='png',dpi=600,facecolor='white');buf.seek(0);Image.open(buf).convert('RGB').save(ROOT/(name+'.tif'),dpi=(600,600),compression='tiff_lzw');plt.close(fig)
def main():
    d=read('v11_scenarios.csv');r=read('v11_restoration_scenarios.csv');a=read('v11_additional_cases.csv');base=d['matched_no_terrestrial'];cost=f(base,'system_beur');em=f(base,'lifecycle_mt')
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    fig,ax=plt.subplots(figsize=(7.1,4.7));fig.subplots_adjust(left=.18,bottom=.20,right=.98,top=.77)
    for cap,mark in [(5000,'x'),(10000,'s'),(15000,'^'),(20000,'o')]:
        q=[v for k,v in d.items() if k.startswith(f'frontier_{cap}_')];ax.scatter([f(v,'lifecycle_mt')-em for v in q],[f(v,'system_beur')-cost for v in q],marker=mark,label=f'Kelp ceiling {cap:,} km²',s=30)
    for name,key,m in [('Restored, central','central_char10_yield0.2_water0.2_cp400','D'),('High-yield bamboo','stretch_char0_yield0_water0_cp400','*')]:
        v=r[key];ax.scatter(f(v,'lifecycle_mt')-em,f(v,'system_beur')-cost,marker=m,s=80,label=name)
    ax.axhline(0,color='0.5',lw=.8);ax.axvline(0,color='0.5',lw=.8);ax.set_xlabel('Change in screening emissions (Mt CO₂e/year)');ax.set_ylabel('Change in system cost (billion EUR/year)');ax.legend(loc='lower left',bbox_to_anchor=(0,1.015),fontsize=8,ncol=2,frameon=False,borderaxespad=0);ax.grid(alpha=.15);export(fig,'Fig1_cost_emissions')
    keys=['central_char0_yield0_water0_cp400','central_char5_yield0_water0.1_cp400','central_char10_yield0.2_water0.2_cp400','central_char20_yield0.25_water0.2_cp400'];labels=['No amendment','5 t/ha; 0% yield; 10% water','10 t/ha; 20% yield; 20% water','20 t/ha; 25% yield; 20% water'];q=[r[k] for k in keys];fig,ax=plt.subplots(figsize=(7.1,3.5));fig.subplots_adjust(left=.48,bottom=.2,right=.95,top=.92);ax.barh(labels,[cost-f(v,'system_beur') for v in q],color='#426985');ax.invert_yaxis();ax.set_xlabel('Annual saving vs matched reference (billion EUR)');ax.set_xlim(0,1.65);ax.grid(axis='x',alpha=.15);export(fig,'Fig2_restoration_savings')
    fig,ax=plt.subplots(figsize=(7.1,3.5));fig.subplots_adjust(left=.32,bottom=.2,right=.95,top=.92);q=[a['residue_HTL_unconstrained_char'],a['residue_FT_unconstrained_char']];ax.barh(['HTL','Fischer–Tropsch'],[cost-f(v,'system_beur') for v in q],color=['#426985','#8d8d8d']);ax.invert_yaxis();ax.set_xlabel('Annual saving vs matched reference (billion EUR)');ax.set_xlim(0,2.2);ax.grid(axis='x',alpha=.15);export(fig,'Fig3_matched_residue_pathways')
if __name__=='__main__':main()
