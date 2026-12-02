import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
from PIL import Image
from pathlib import Path
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','font.family':'DejaVu Sans'})
s=pd.read_csv('v14_scenarios.csv').set_index('case'); m=pd.read_csv('v14_uncertainty.csv'); p=pd.read_csv('v14_price_results.csv'); c=s.loc['central']; ref=s.loc['central_reference']
def save(fig,n):
 fig.tight_layout(pad=1.5);fig.savefig(f'Fig{n}.svg',bbox_inches='tight');fig.savefig(f'Fig{n}.tif',dpi=600,facecolor='white',bbox_inches='tight'); im=Image.open(f'Fig{n}.tif').convert('RGB');im.save(f'Fig{n}.tif',dpi=(600,600),compression='tiff_lzw');plt.close(fig)
fig,ax=plt.subplots(figsize=(7,4.2)); mat=np.array([[s.loc[f'area_{a}_yield_{y}','system_beur'] for y in [5,10,15,20]] for a in [1000,5000,10000,15000,20000]]);im=ax.imshow(mat,aspect='auto',cmap='YlGnBu_r',vmin=53,vmax=65);ax.set_xticks(range(4),[5,10,15,20]);ax.set_yticks(range(5),['1,000','5,000','10,000','15,000','20,000']);ax.set_xlabel('Northern kelp yield (dry t/ha/yr)');ax.set_ylabel('National area ceiling (km²)');
for i in range(5):
 for j in range(4): ax.text(j,i,f'{mat[i,j]:.2f}',ha='center',va='center',color='white' if mat[i,j]<58 else '#111111',fontweight='bold')
fig.colorbar(im,ax=ax,label='Annual system cost (€bn)');save(fig,1)
fig,ax=plt.subplots(figsize=(7,4.3));labels=['Direct road/off-road','E-fuel electricity','Kelp refinery','Legacy rail','Other shared demand','HTGR process electricity']; vals=[c.direct_transport_twh,c.efuel_electricity_twh,c.kelp_refinery_electricity_twh,c.legacy_rail_twh,c.electricity_twh-c.direct_transport_twh-c.efuel_electricity_twh-c.kelp_refinery_electricity_twh-c.legacy_rail_twh,c.htgr_electric_twh];y=np.arange(len(labels));ax.barh(y,vals,color='#246c86');ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,160);ax.set_xlabel('Electricity delivered (TWh/yr)');
for i,v in enumerate(vals):ax.text(v+2,i,f'{v:.2f}',va='center');
save(fig,2)
fig,ax=plt.subplots(figsize=(7,4.6));ax.scatter(m.paired_saving_beur,m.paired_emissions_delta_mt,s=14,alpha=.5,color='#5a7291',label='160 paired uncertainty draws');ax.scatter([c.paired_saving_beur],[c.paired_emissions_delta_mt],marker='D',s=62,color='#b34b28',label='Central design',zorder=4);ax.axhline(0,color='black',lw=.8);ax.axvline(0,color='black',lw=.8);ax.set_xlabel('Savings against paired low-carbon reference (€bn/yr)');ax.set_ylabel('Emissions difference (Mt CO₂e/yr)');ax.legend(loc='lower right',fontsize=9);save(fig,3)
fig,ax=plt.subplots(figsize=(7,5));idx=[1,3,4,5,6,7];labels=['2025 alternative averages','30 Nov road + 2025 non-road','30 Nov road + Aug–Oct non-road','2025 road + Aug–Oct non-road','30 Nov local spot','30 Nov spot, lower bunker'];x=p.iloc[idx].net_saving_beur.to_numpy();y=np.arange(len(x));ax.barh(y,x,color=['#ad6746' if v<0 else '#367a72' for v in x],height=.54);ax.set_yticks(y,labels);ax.invert_yaxis();ax.axvline(0,color='black',lw=.8);ax.set_xlim(-18,8);ax.set_xlabel('Annualized savings against petroleum (€bn/yr)');
for i,v in enumerate(x):ax.text(v+(.35 if v>=0 else -.35),i,f'{v:+.2f}',ha='left' if v>=0 else 'right',va='center',fontsize=9)
save(fig,4)
fig,ax=plt.subplots(figsize=(7,4.3));xx=[1,1.25,1.5,2.0,3.0,5.0];yy=[c.system_beur]+[s.loc[f'vehicle_{x}','system_beur'] for x in xx[1:]];ax.plot(xx,yy,'o-',color='#246c86',label='Reoptimized system');ax.axhline(p.iloc[6].fossil_system_beur,color='#a54b37',ls='--',label='30 Nov spot comparator');ax.axhline(p.iloc[4].fossil_system_beur,color='#5c773b',ls=':',label='Alternative trailing proxy');ax.set_xlabel('Multiplier of all four vehicle purchase premia');ax.set_ylabel('Annual cost (€bn)');ax.legend(fontsize=9);save(fig,5)
