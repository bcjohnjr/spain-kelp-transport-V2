"""Data-derived graphical abstract (no generated artwork)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none','svg.hashsalt':'spain-v15-ga','axes.spines.top':False,'axes.spines.right':False})
m=pd.read_csv('v15_uncertainty.csv'); c=pd.read_csv('v15_kelp_ci.csv').iloc[0]; p=pd.read_csv('v14_price_results.csv').set_index('case');
fig,axs=plt.subplots(1,3,figsize=(11.8,4.7),gridspec_kw={'width_ratios':[1.0,1.3,1.3]});fig.subplots_adjust(left=.075,right=.975,bottom=.22,top=.76,wspace=.55)
fig.text(.075,.93,'Spanish transport: resource constraints and cost–emissions trade-offs',fontsize=17,fontweight='bold');fig.text(.075,.85,'Annual paired screening model | 160 assumption draws; optimistic case shown separately',fontsize=11)
a=axs[0]; a.barh([0,1],[c.kelp_hc_twh,c.fuel_twh],color=['#2e7380','#b68b47'],height=.5);a.set_yticks([0,1],['Kelp','Residues']);a.invert_yaxis();a.set_xlim(0,100);a.set_xlabel('Liquid fuel (TWh/yr)');a.set_title('Optimistic inputs',fontsize=12,fontweight='bold');
for i,v in enumerate([c.kelp_hc_twh,c.fuel_twh]):a.text(v+2,i,f'{v:.1f}',va='center',fontsize=10)
a=axs[1];q=m.system_beur.quantile([.05,.5,.95]);ys=[0,1,2];vs=[p.loc['2025 harmonized alternative','fossil_system_beur'],p.loc['30 Nov local spot','fossil_system_beur'],c.system_beur];a.scatter(vs,ys,marker='o',color=['#7b8490','#7b8490','#b68b47'],s=42,zorder=3);a.errorbar(q.iloc[1],3,xerr=[[q.iloc[1]-q.iloc[0]],[q.iloc[2]-q.iloc[1]]],fmt='o',color='#2e7380',capsize=4);a.set_yticks([0,1,2,3],['2025 oil','Nov oil','Optimistic','Ensemble']);a.invert_yaxis();a.set_xlim(32,106);a.set_xlabel('Cost (€bn/yr)');a.set_title('Total system cost',fontsize=12,fontweight='bold')
a=axs[2];a.scatter(m.paired_saving_beur,m.paired_emissions_delta_mt,s=12,alpha=.55,color='#2e7380');a.scatter([c.paired_saving_beur],[c.paired_emissions_delta_mt],marker='D',color='#b68b47',s=45);a.axhline(0,color='#555555',linewidth=.8);a.set_xlabel('Paired savings (€bn/yr)');a.set_ylabel('Emissions difference (Mt/yr)');a.set_title('Residue effect',fontsize=12,fontweight='bold');fig.text(.075,.065,'All 160 draws save vs matched low-carbon references; 157 raise emissions; none beats November petroleum.',fontsize=10,fontweight='bold');fig.savefig('Graphical_Abstract.svg',metadata={'Date':None});fig.savefig('Graphical_Abstract.tif',dpi=600,facecolor='white');im=Image.open('Graphical_Abstract.tif').convert('RGB');im.save('Graphical_Abstract.tif',dpi=(600,600),compression='tiff_lzw');plt.close(fig)
