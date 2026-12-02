"""Frozen 2026 road-price peak and non-road monthly proxy scenarios; not a forecast."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from v12_model import fossil
from v12_current_prices import road_prices
from v14_prices import conv
R=Path(__file__).resolve().parent

def calculate():
    s=pd.read_csv(R/'v20_scenarios.csv').set_index('case').loc['central']; u=pd.read_csv(R/'v20_uncertainty.csv'); cost=float(s.system_beur); gross=float(s.gross_no_coproduct_credit_beur)
    base=pd.read_csv(R/'v20_price_results.csv').set_index('case').loc['2025 harmonized alternative']; p25={k:float(base['price_'+k+'_eur_mwh']) for k in ('ldv_gasoline','ldv_diesel','hdv','offroad','aviation','shipping')}
    peak=road_prices(1.180,1.420); peak.update(aviation=p25['aviation'],shipping=p25['shipping'])
    sep=dict(peak,aviation=conv('jet',4.388),shipping=conv('marine',862.5))
    octo=dict(road_prices(1.1928,1.3866),aviation=conv('jet',4.483),shipping=conv('marine',908.))
    cases=[('2025 harmonized average',p25),('28 Sep road peak; 2025 nonroad',peak),('28 Sep road peak; Sep nonroad proxies',sep),('October monthly inputs',octo)]
    rows=[]
    for name,p in cases:
        f=fossil(p); c=f['fossil_system_beur']; rows.append(dict(case=name,**{f'price_{k}_eur_mwh':v for k,v in p.items()},**f,optimistic_beur=cost,no_credit_beur=gross,saving_beur=c-cost,saving_no_credit_beur=c-gross,saving_pct=100*(c-cost)/c,ensemble_draws_beating=int((u.system_beur<c).sum()),ensemble_n=len(u)))
    df=pd.DataFrame(rows); lo=df.iloc[0].fossil_system_beur; mix=[]
    for _,r in df.iloc[1:].iterrows():
        hi=r.fossil_system_beur
        for q in sorted(set([0,.25,.5,.75,1,(cost-lo)/(hi-lo),(gross-lo)/(hi-lo)])):
            avg=lo+q*(hi-lo);mix.append(dict(high_case=r['case'],high_price_fraction=q,average_petroleum_beur=avg,optimistic_beur=cost,saving_beur=avg-cost,saving_no_credit_beur=avg-gross))
    return df,pd.DataFrame(mix)

def main():
    d,m=calculate(); d.to_csv(R/'v24_peak_prices.csv',index=False);m.to_csv(R/'v24_price_persistence.csv',index=False)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False}); fig,ax=plt.subplots(figsize=(6.65,3.8),layout='constrained'); labels=['2025 averages','Sep road peak only','Sep peak + monthly proxies','October monthly inputs']; v=d.saving_beur.to_numpy();ax.barh(labels,v,color=['#a65d45' if x<0 else '#36796e' for x in v]);ax.axvline(0,color='black',lw=.8);ax.set_xlim(-19,17);ax.invert_yaxis();ax.set_xlabel('Annualized savings vs petroleum (€bn/yr)');
    for i,x in enumerate(v):ax.text(x+(.3 if x>=0 else -.3),i,f'{x:+.2f}',ha='left' if x>=0 else 'right',va='center')
    f=R/'Fig11_petroleum_peak.tif';fig.savefig(f,dpi=600,facecolor='white');plt.close(fig)
    with Image.open(f) as im: rgb=im.convert('RGB')
    rgb.save(f,dpi=(600,600),compression='tiff_lzw')
if __name__=='__main__':main()
