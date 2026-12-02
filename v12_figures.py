import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from v11_figures import export,read,f

def main():
 d=read('v12_scenarios.csv');b=d['matched_no_terrestrial'];cost=f(b,'system_beur');em=f(b,'lifecycle_mt')
 plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
 fig,ax=plt.subplots(figsize=(7.1,4.4));fig.subplots_adjust(left=.16,right=.97,bottom=.17,top=.75)
 for cap,mark in [(5000,'x'),(10000,'s'),(15000,'^'),(20000,'o')]:
  q=[v for k,v in d.items() if k.startswith(f'evidence_frontier_{cap}_')];ax.scatter([f(v,'lifecycle_mt')-em for v in q],[f(v,'system_beur')-cost for v in q],marker=mark,label=f'{cap:,} km² kelp ceiling')
 for name,key,mark in [('Balanced residues','evidence_residue_low_emissions','D'),('Conditional bamboo','conditional_restored_bamboo_low_emissions','*')]:
  r=d[key];ax.scatter(f(r,'lifecycle_mt')-em,f(r,'system_beur')-cost,marker=mark,s=75,label=name)
 ax.axhline(0,color='.5',lw=.8);ax.axvline(0,color='.5',lw=.8);ax.set_xlabel('Change in screening emissions (Mt CO₂e/year)');ax.set_ylabel('Change in annual cost (billion EUR)');ax.legend(loc='lower left',bbox_to_anchor=(0,1.015),ncol=2,fontsize=8,frameon=False);ax.grid(alpha=.15);export(fig,'V12_Fig1_cost_emissions')
 with open('v12_petroleum_price_surface.csv') as ff:q=list(csv.DictReader(ff))
 fig,ax=plt.subplots(figsize=(7.1,3.8));fig.subplots_adjust(left=.14,right=.97,bottom=.19,top=.80);ax.plot([f(r,'multiplier') for r in q],[f(r,'fossil_system_beur') for r in q],label='Matched conventional petroleum',lw=2);v=d['evidence_residue_low_emissions'];ax.axhline(f(v,'system_beur'),color='#34735d',label='Balanced residues');ax.axhline(f(v,'gross_no_coproduct_credit_beur'),color='#a06e34',ls='--',label='Without coproduct credits');ax.axvline(1,color='.5',lw=.8,ls=':');ax.set_xlabel('Multiplier of 2025 liquid-fuel prices');ax.set_ylabel('Annual cost (billion EUR)');ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncol=2,fontsize=8,frameon=False);ax.grid(alpha=.15);export(fig,'V12_Fig2_petroleum_parity')
 fig,ax=plt.subplots(figsize=(7.1,3.4));fig.subplots_adjust(left=.12,right=.96,bottom=.17,top=.80);labels=['N','P','K'];ext=[f(v,k.lower()+'_mineral_kt') for k in labels];rec=[f(v,k.lower()+'_export_kt')-e for k,e in zip(labels,ext)];ax.bar(labels,rec,label='Recovered / internal',color='#508876');ax.bar(labels,ext,bottom=rec,label='External mineral nutrients',color='#a68854');ax.set_ylabel('Elemental nutrients (kt/year)');ax.legend(loc='lower left',bbox_to_anchor=(0,1.02),ncol=2,fontsize=8,frameon=False);ax.grid(axis='y',alpha=.15);export(fig,'V12_Fig3_nutrient_balance')
if __name__=='__main__':main()
