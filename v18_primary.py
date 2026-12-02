"""V18: paired deterministic sensitivities on the primary retained-fleet allocation.
The V17 paired ensemble is reused unchanged; no new random sampling.
"""
import v17_retention as r, v14_model as v, v16_benefits as io
import pandas as pd

def main():
    historical=pd.read_csv('v14_scenarios.csv')
    rows=[]
    for _, old in historical.iterrows():
        name=old['case']
        if name.endswith('_reference') or name=='v13_reproduction': continue
        kw={k:float(old['input_'+k]) for k in v.BASE if k not in ('vehicle_objective','kelp_lp_dynamic')}
        for k in ('n','k','rail'): kw[k]=int(kw[k])
        rows.append(r.pair(name,**kw))
    io.write('v18_scenarios.csv',rows)
    c=next(x for x in rows if x['case']=='central')
    prices=pd.read_csv('v14_price_results.csv')
    prices['net_saving_beur']=prices.fossil_system_beur-c['system_beur']
    prices['no_credit_saving_beur']=prices.fossil_system_beur-c['gross_no_coproduct_credit_beur']
    prices.to_csv('v18_price_results.csv',index=False)
    thresholds=[]
    for name in (r.PA,r.PS):
        target=float(prices.loc[prices.case==name,'fossil_system_beur'].iloc[0]); lo,hi=0.,5.
        for _ in range(24):
            mid=(lo+hi)/2
            x=r.solve('parity',**{k:v.BASE[k]*mid for k in ('car','van','bet_truck','ers_truck')})
            if x['system_beur']<target: lo=mid
            else: hi=mid
        thresholds.append(dict(case=name,fossil_beur=target,vehicle_multiplier=(lo+hi)/2))
    io.write('v18_vehicle_parity.csv',thresholds)
if __name__=='__main__':main()
