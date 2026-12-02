"""Local design search (not exhaustive): fixed national LP re-solved per design."""
from spain_htl import run_case,write_csv,ROOT
from itertools import product

def main():
    rows=[]
    for n,k,r in product((0,18,36,72),(2500,3000,3500,4000),(0,1)):
        x,_=run_case(f'local_{n}_{k}_{r}',design=(n,k,r));rows.append({i:x[i] for i in ('case','smr_hubs','ers_km','rail_tranche','system_beur','supplier_beur','selected_mt','fuel_twh','kelp_km2','reactor_gwth')})
    write_csv(ROOT/'spain_local_designs.csv',rows);print('Local design minimum:',min(rows,key=lambda x:x['system_beur']))
if __name__=='__main__':main()
