"""Paired V15 reoptimization: use sampled kelp CI in the LP emissions proxy.
The original V14 files remain available for numerical comparison. Gross fuel
potential and proxy electricity factors remain distinct from ex-post lifecycle accounting.
"""
import csv
from v14_model import solve, BASE
from v11_model import write

def run_pair(name, p):
    p={**p,'kelp_lp_dynamic':True}
    r,_,_=solve(name,**p)
    b,_,_=solve(name+'_reference',residues=False,**p)
    r.update(reference_beur=b['system_beur'],reference_mt=b['lifecycle_mt'],paired_saving_beur=b['system_beur']-r['system_beur'],paired_emissions_delta_mt=r['lifecycle_mt']-b['lifecycle_mt'])
    return r

def main():
    with open('v14_uncertainty.csv',newline='') as f: rows=list(csv.DictReader(f))
    out=[]
    for i,old in enumerate(rows):
        p={k:float(old['input_'+k]) for k in BASE if k not in ('vehicle_objective','kelp_lp_dynamic')}
        p.update({k:int(p[k]) for k in ('n','k','rail')})
        r=run_pair(f'mc_{i}',p)
        r.update(v14_cost_beur=float(old['system_beur']),v14_saving_beur=float(old['paired_saving_beur']),v14_emissions_delta_mt=float(old['paired_emissions_delta_mt']))
        out.append(r)
        if i%20==0: print('V15 paired draw',i,flush=True)
    write('v15_uncertainty.csv',out)
    write('v15_kelp_ci.csv',[run_pair('optimistic_design',{}),run_pair('kelp_ci_14',{'kelp_ci':14.}),run_pair('kelp_ci_32',{'kelp_ci':32.})])
if __name__=='__main__':main()
