"""V17 figures drawn from solver results; labels outside plotted marks."""
from pathlib import Path
import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
R=Path(__file__).resolve().parent
r=pd.read_csv(R/'v17_retention.csv').set_index('case'); e=pd.read_csv(R/'v17_uncertainty.csv');w=pd.read_csv(R/'v17_water.csv').set_index('case')
def save(fig,name):
 fig.savefig(R/(name+'.svg'));fig.savefig(R/(name+'.tif'),dpi=600,facecolor='white');plt.close(fig)
 p=R/(name+'.tif');im=Image.open(p).convert('RGB');im.save(p,dpi=(600,600),compression='tiff_lzw')
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
fig,axs=plt.subplots(2,1,figsize=(6.75,5.7),gridspec_kw={'height_ratios':[1.15,1]},layout='constrained')
for share,mark,col in [(0,'o','#777777'),(.25,'s','#76a0b6'),(.5,'D','#315b7a'),(1,'^','#437e5c')]:
 sub=r[(r.allocation_share==share)&r.index.str.startswith('retain_')].sort_values('opportunity_eur_mwh');axs[0].plot(sub.opportunity_eur_mwh,sub.system_beur,marker=mark,color=col,label=f'{share:.0%} available')
axs[0].set(xlabel='Nuclear electricity opportunity price (€/MWh)',ylabel='Annual cost (€ billion)',ylim=(53.15,54.45));axs[0].legend(ncol=2,frameon=False,loc='lower right',fontsize=8);axs[0].set_title('a   Existing-fleet availability and priced allocation',loc='left',fontweight='bold');axs[0].grid(alpha=.16)
sel=['Vandellos_MED_matched_RO','Vandellos_warm_RO'];vals=w.loc[sel].delivered_eur_m3;axs[1].barh(['Steam MED','Warm-feed RO'],vals,color=['#d39855','#5484a1'],height=.5);axs[1].set(xlim=(0,4.1),xlabel='Delivered irrigation water cost (€/m³)');axs[1].invert_yaxis();axs[1].set_title('b   Equal 4.65 million m³/year field delivery',loc='left',fontweight='bold');axs[1].grid(axis='x',alpha=.16)
save(fig,'Fig7')
fig,axs=plt.subplots(1,2,figsize=(6.75,3.8),layout='constrained')
# Main finding: paired uncertainty; secondary engineering trade-off.
axs[0].scatter(e.paired_saving_beur,e.paired_emissions_delta_mt,s=12,alpha=.55,color='#487b96',edgecolors='none');axs[0].axhline(0,color='#888888',lw=.8);axs[0].set(xlabel='Residue savings (€bn/yr)',ylabel='Emissions change (Mt CO₂e/yr)');axs[0].set_title('a   Retained-fleet ensemble\n160 paired assumptions',loc='left',fontsize=9,fontweight='bold')
keys=['retain_0.0_45.0','retain_0.5_45.0','retained_partial_2025'];labs=['No fleet allocation','Retain / allocate 50%','Partial bunker case'];colors=['#888888','#41795a','#c28c4c'];axs[1].barh(labs,r.loc[keys].system_beur,color=colors,height=.5);axs[1].axvline(39.860966,color='#777777',ls='--',lw=1);axs[1].set(xlim=(0,60),xlabel='Annual cost (€bn/yr)');axs[1].invert_yaxis();axs[1].set_title('b   Optimistic design options\nDashed: 2025 petroleum',loc='left',fontsize=9,fontweight='bold');axs[1].tick_params(axis='y',labelsize=8);axs[1].grid(axis='x',alpha=.15)
save(fig,'Graphical_Abstract_V17')
