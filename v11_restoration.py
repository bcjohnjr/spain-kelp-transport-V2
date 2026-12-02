"""Conditional degraded-land restoration scenarios. No field validation or fossil-carbon soil credit."""
from v11_model import run,write,B,A

def main():
    rows=[];alloc=[]
    base,_=run('matched',residues=False,crops=())
    configs=[('central',{}),('optimistic',{'bamboo_y':22,'bamboo_w':3500,'bamboo_field':600}),('stretch',{'bamboo_y':30,'bamboo_w':2500,'bamboo_field':500,'bamboo_harvest':15})]
    for label,bc in configs:
        for dose,yg,ws in [(0,0,0),(5,0,.10),(10,0,.15),(10,.10,.10),(10,.20,.20),(20,.25,.20)]:
            for carbon_price in (0,400):
                b={**bc,'restoration_rate':dose,'restoration_yield_gain':yg,'restoration_water_save':ws}
                name=f'{label}_char{dose}_yield{yg}_water{ws}_cp{carbon_price}'
                r,al=run(name,bc=b,price=carbon_price)
                r.update(base_yield_t_ha=bc.get('bamboo_y',B['bamboo_y']),yield_gain=yg,water_reduction=ws,saving_beur=base['system_beur']-r['system_beur'],emissions_delta_mt=r['lifecycle_mt']-base['lifecycle_mt']);rows.append(r);alloc.extend(dict(case=name,**x) for x in al)
                print(name,round(r['system_beur'],4),round(r['lifecycle_mt'],4),round(r['bamboo_mt'],3),round(r['hemp_mt'],3),round(r['restoration_char_mt'],4),flush=True)
    write('v11_restoration_scenarios.csv',rows);write('v11_restoration_allocations.csv',alloc)
if __name__=='__main__':main()
