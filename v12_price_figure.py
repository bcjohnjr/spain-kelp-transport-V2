import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from v11_figures import export
with open('v12_current_price_results.csv') as f:r={(x['snapshot'],x['market']):x for x in csv.DictReader(f) if x['case']=='evidence_residue_low_emissions'}
with open('v12_scenarios.csv') as f:s=next(x for x in csv.DictReader(f) if x['case']=='evidence_residue_low_emissions')
labels=['2025 benchmark','30 Nov: road only','30 Nov: all price proxies','23 Nov: road + 30 Nov jet/marine','October: road only']
values=[float(s['matched_petroleum_2025_beur'])]+[float(r[x]['fossil_system_beur']) for x in [('daily_30nov','road_only'),('daily_30nov','road_jet_marine'),('weekly_23nov','road_jet_marine'),('october_official','road_only')]]
fig,ax=plt.subplots(figsize=(7.1,3.8));fig.subplots_adjust(left=.40,right=.93,top=.76,bottom=.18);cost=float(s['system_beur']);gross=float(s['gross_no_coproduct_credit_beur']);delta=[v-cost for v in values];ax.barh(labels,delta,color=['#a68854' if x<0 else '#508876' for x in delta]);ax.invert_yaxis();ax.axvline(0,color='.25',lw=1);ax.axvline(gross-cost,color='#a06e34',ls='--',label='Parity without coproduct credits');ax.set_xlim(-17,9);ax.set_xlabel('Petroleum cost minus balanced system (billion EUR/year)');ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),frameon=False,fontsize=8);ax.tick_params(labelsize=8);ax.grid(axis='x',alpha=.15)
for i,x in enumerate(delta):ax.text(x+(.3 if x>=0 else -.3),i,f'{x:+.2f}',va='center',ha='left' if x>=0 else 'right',fontsize=8)
export(fig,'V12_Fig4_current_prices')
