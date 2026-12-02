import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
from PIL import Image
from pathlib import Path
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','font.family':'DejaVu Sans','svg.hashsalt':'spain-v18'})
s=pd.read_csv('v18_scenarios.csv').set_index('case'); m=pd.read_csv('v17_uncertainty.csv'); p=pd.read_csv('v18_price_results.csv'); c=s.loc['central']
def save(fig,n):
 fig.tight_layout(pad=1.5);fig.savefig(f'Fig{n}.svg',bbox_inches='tight',metadata={'Date':None});fig.savefig(f'Fig{n}.tif',dpi=600,facecolor='white',bbox_inches='tight'); im=Image.open(f'Fig{n}.tif').convert('RGB');im.save(f'Fig{n}.tif',dpi=(600,600),compression='tiff_lzw');plt.close(fig)
fig,ax=plt.subplots(figsize=(6.7,4.2)); mat=np.array([[s.loc[f'area_{a}_yield_{y}','system_beur'] for y in [5,10,15,20]] for a in [1000,5000,10000,15000,20000]]);im=ax.imshow(mat,aspect='auto',cmap='YlGnBu_r',vmin=float(mat.min()),vmax=float(mat.max()));ax.set_xticks(range(4),[5,10,15,20]);ax.set_yticks(range(5),['1,000','5,000','10,000','15,000','20,000']);ax.set_xlabel('Northern kelp yield (dry t/ha/yr)');ax.set_ylabel('National area ceiling (km²)');
fig.colorbar(im,ax=ax,label='Annual system cost (€bn)');save(fig,1)
fig,ax=plt.subplots(figsize=(7,4.3));labels=['Direct road/off-road','E-fuel electricity','Kelp refinery','Legacy rail','Other shared demand','HTGR process electricity']; vals=[c.direct_transport_twh,c.efuel_electricity_twh,c.kelp_refinery_electricity_twh,c.legacy_rail_twh,c.electricity_twh-c.direct_transport_twh-c.efuel_electricity_twh-c.kelp_refinery_electricity_twh-c.legacy_rail_twh,c.htgr_electric_twh];y=np.arange(len(labels));ax.barh(y,vals,color='#246c86');ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,160);ax.set_xlabel('Electricity delivered (TWh/yr)');
for i,v in enumerate(vals):ax.text(v+2,i,f'{v:.2f}',va='center');
save(fig,2)
fig,ax=plt.subplots(figsize=(7,4.6));ax.scatter(m.paired_saving_beur,m.paired_emissions_delta_mt,s=14,alpha=.5,color='#5a7291',label='160 paired uncertainty draws');ax.scatter([c.paired_saving_beur],[c.paired_emissions_delta_mt],marker='D',s=62,color='#b34b28',label='Optimistic design',zorder=4);ax.axhline(0,color='black',lw=.8);ax.axvline(0,color='black',lw=.8);ax.set_xlabel('Savings against paired low-carbon reference (€bn/yr)');ax.set_ylabel('Emissions difference (Mt CO₂e/yr)');ax.legend(loc='lower right',fontsize=9);save(fig,3)
fig,ax=plt.subplots(figsize=(7,5));idx=[1,3,4,5,6,7];labels=['2025 alternative averages','30 Nov road + 2025 non-road','30 Nov road + Aug–Oct non-road','2025 road + Aug–Oct non-road','30 Nov local spot','30 Nov spot, lower bunker'];x=p.iloc[idx].net_saving_beur.to_numpy();y=np.arange(len(x));ax.barh(y,x,color=['#ad6746' if v<0 else '#367a72' for v in x],height=.54);ax.set_yticks(y,labels);ax.invert_yaxis();ax.axvline(0,color='black',lw=.8);ax.set_xlim(-20,8);ax.set_xlabel('Annualized savings against petroleum (€bn/yr)');
for i,v in enumerate(x):ax.text(v+(.35 if v>=0 else -.35),i,f'{v:+.2f}',ha='left' if v>=0 else 'right',va='center',fontsize=9)
save(fig,4)
fig,ax=plt.subplots(figsize=(7,4.3));xx=[1,1.25,1.5,2.0,3.0,5.0];yy=[c.system_beur]+[s.loc[f'vehicle_{x}','system_beur'] for x in xx[1:]];ax.plot(xx,yy,'o-',color='#246c86',label='Optimistic design, reoptimized');ax.axhline(p.iloc[6].fossil_system_beur,color='#a54b37',ls='--',label='30 Nov spot comparator');ax.axhline(p.iloc[4].fossil_system_beur,color='#5c773b',ls=':',label='Alternative trailing proxy');ax.set_xlabel('Multiplier of all four vehicle purchase premia');ax.set_ylabel('Annual cost (€bn)');ax.legend(fontsize=9);save(fig,5)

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


# Main graphical abstract: paired effect and absolute full-service costs.
fig,axs=plt.subplots(1,2,figsize=(6.75,3.9),layout='constrained')
axs[0].scatter(e.paired_saving_beur,e.paired_emissions_delta_mt,s=12,alpha=.55,color='#487b96',edgecolors='none');axs[0].axhline(0,color='#888888',lw=.8);axs[0].set(xlabel='Residue savings (€bn/yr)',ylabel='Emissions change (Mt CO₂e/yr)');axs[0].set_title('a   160 retained-fleet pairs\n156 raise screening emissions',loc='left',fontsize=9,fontweight='bold')
q=e.system_beur.quantile([.05,.5,.95]); ax=axs[1]; ax.scatter([39.860966,57.800893,r.loc['retain_0.5_45.0'].system_beur],[0,1,2],color=['#777777','#777777','#41795a'],s=34);ax.errorbar(q.iloc[1],3,xerr=[[q.iloc[1]-q.iloc[0]],[q.iloc[2]-q.iloc[1]]],fmt='o',color='#487b96',capsize=4);ax.set_yticks(range(4),['2025 petroleum','Nov petroleum','Optimistic design','Ensemble']);ax.invert_yaxis();ax.set(xlim=(32,105),xlabel='Annual cost (€bn/yr)');ax.set_title('b   Full-service annual cost\nEnsemble: 5th–95th percentiles',loc='left',fontsize=9,fontweight='bold');ax.tick_params(axis='y',labelsize=8);ax.grid(axis='x',alpha=.15)
save(fig,'Graphical_Abstract_V18')
