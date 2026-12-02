"""Frozen public alternative benchmark series; not exact Mediterranean historical prices."""
import csv
from v12_model import PRICE25,fossil,write
from v12_current_prices import ROAD,road_prices,JET,MARINE,FX
from v14_model import solve,BASE
INPUT=[('jet','2025 annual',2.114,'USD/US gallon','EIA US Gulf Coast kerosene-type jet fuel FOB','https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EER_EPJK_PF4_RGC_DPG&f=A'),('jet','2026 Aug',3.724,'USD/US gallon','EIA US Gulf Coast kerosene-type jet fuel FOB','https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EER_EPJK_PF4_RGC_DPG&f=M'),('jet','2026 Sep',4.388,'USD/US gallon','EIA US Gulf Coast kerosene-type jet fuel FOB','https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EER_EPJK_PF4_RGC_DPG&f=M'),('jet','2026 Oct',4.483,'USD/US gallon','EIA US Gulf Coast kerosene-type jet fuel FOB','https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=EER_EPJK_PF4_RGC_DPG&f=M'),('marine','2025 annual',535.5,'USD/t','Ship & Bunker G20 VLSFO','https://shipandbunker.com/news/emea/999370-gibraltar-2025-bunker-calls-up-36-on-the-year'),('marine','2026 Aug',810.,'USD/t','Ship & Bunker G20 VLSFO','https://shipandbunker.com/news/apac/537117-analysis-singapore-bunker-sales-continue-at-record-pace-despite-hormuz-crisis'),('marine','2026 Sep',862.5,'USD/t','Ship & Bunker G20 VLSFO','https://staging.shipandbunker.com/news/apac/640099-analysis-singapore-bunker-sales-exceed-last-years-nine-month-record'),('marine','2026 Oct',908.,'USD/t','Ship & Bunker G20 VLSFO','https://staging.shipandbunker.com/news/apac/168254-analysis-singapore-october-bunker-sales-hit-2026-as-monthly-calls-for-bunkers-pass-4000')]
def conv(f,v):return v/FX/(3.785411784*.8*43.2/3600) if f=='jet' else v/FX/(40.4/3.6)
def main():
 write('v14_price_inputs.csv',[dict(fuel=f,period=p,value=v,unit=u,benchmark=b,url=url,eur_mwh_fixed_fx=conv(f,v)) for f,p,v,u,b,url in INPUT]);d={(f,p):conv(f,v) for f,p,v,*_ in INPUT};av={f:sum(d[f,'2026 '+m] for m in ['Aug','Sep','Oct'])/3 for f in ('jet','marine')};p25={**PRICE25,'aviation':d['jet','2025 annual'],'shipping':d['marine','2025 annual']};road=road_prices(*ROAD['daily_30nov']);p30={**road,'aviation':JET,'shipping':MARINE};cases=[('2025 legacy assumptions',PRICE25),('2025 harmonized alternative',p25),('30 Nov road + 2025 legacy nonroad',road),('30 Nov road + 2025 harmonized nonroad',{**road,'aviation':p25['aviation'],'shipping':p25['shipping']}),('30 Nov road + Aug-Oct alternative nonroad',{**road,'aviation':av['jet'],'shipping':av['marine']}),('2025 road + Aug-Oct alternative nonroad',{**PRICE25,'aviation':av['jet'],'shipping':av['marine']}),('30 Nov local spot',p30),('30 Nov local spot lower bunker',{**p30,'shipping':conv('marine',737.)})];r=next(x for x in csv.DictReader(open('v14_scenarios.csv')) if x['case']=='central');net=float(r['system_beur']);gross=float(r['gross_no_coproduct_credit_beur']);rows=[]
 for name,p in cases:
  x=fossil(p);c=x['fossil_system_beur'];rows.append(dict(case=name,**{f'price_{a}_eur_mwh':b for a,b in p.items()},**x,net_saving_beur=c-net,no_credit_saving_beur=c-gross))
 write('v14_price_results.csv',rows)
 threshold=[]
 for name,p in [cases[4],cases[6]]:
  target=fossil(p)['fossil_system_beur'];lo,hi=0.,5.
  for _ in range(24):
   mid=(lo+hi)/2;r,_,_=solve('threshold',**{k:BASE[k]*mid for k in ('car','van','bet_truck','ers_truck')});
   if r['system_beur']<target:lo=mid
   else:hi=mid
  threshold.append(dict(case=name,fossil_beur=target,vehicle_multiplier=(lo+hi)/2))
 write('v14_vehicle_parity.csv',threshold)
 for r in rows:print(r['case'],round(r['fossil_system_beur'],3),round(r['net_saving_beur'],3),round(r['no_credit_saving_beur'],3))
 print(threshold)
if __name__=='__main__':main()
