"""Extra matched-feedstock and pumping / soil-supply sensitivities."""
from v11_model import run,write

def main():
    restored={'restoration_rate':10,'restoration_yield_gain':.2,'restoration_water_save':.2}
    specs=[('matched_15000_kelp',dict(bc={'kelp':15000},residues=False,crops=())),('matched_10000_kelp',dict(bc={'kelp':10000},residues=False,crops=())),('restored_solar_forced',dict(bc=restored,pumps=('solar',),price=400)),('restored_low_reservoir',dict(bc={**restored,'reservoir':.02},price=400)),('restored_cheap_pv',dict(bc={**restored,'reservoir':.02,'pv':25},price=400)),('restored_cheap_char',dict(bc=restored,ac={'external_biochar_eur_t':200},price=400)),('residue_FT_unconstrained_char',dict(crops=(),routes=('ft',),bc={'char':1.5})),('residue_HTL_unconstrained_char',dict(crops=(),routes=('pyro','soec'),bc={'char':1.5})),('restored_solar_15000_kelp',dict(bc={**restored,'kelp':15000,'reservoir':.02,'pv':25},price=400)),('restored_solar_10000_kelp',dict(bc={**restored,'kelp':10000,'reservoir':.02,'pv':25},price=400)),('restored_more_char',dict(bc={**restored,'char':1.0},price=400)),('restored_solar_high_lift',dict(bc={**restored,'lift':400,'reservoir':.02,'pv':25},price=400))]
    rows=[]
    for name,kw in specs:
        r,_=run(name,**kw);rows.append(r);print(name,r['system_beur'],r['lifecycle_mt'],r['bamboo_mt'],r['solar_pumping_twh'],flush=True)
    write('v11_additional_cases.csv',rows)
if __name__=='__main__':main()
