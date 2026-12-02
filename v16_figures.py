"""Programmatic V16 seasonal dispatch figure, no AI imagery."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent
rows=list(csv.DictReader((R/'v16_monthly.csv').open()))
fig,axs=plt.subplots(2,1,figsize=(6.8,6.1),sharex=True)
for ax,case,title in zip(axs,['connected18_hemp','summer_dryers_idle_hemp'],['a  Scheduled dryer demand','b  Dryers idle: heat diverted to MED']):
 r=[x for x in rows if x['case']==case];m=np.arange(1,13);bottom=np.zeros(12)
 for key,label,col in [('greenhouse_mwh','Greenhouses','#387a5b'),('prawn_mwh','Prawns','#4b8cb1'),('dryer_mwh','Dryers','#c19450'),('med_mwh','MED distillation','#325b83'),('rejected_mwh','Unused eligible heat','#c6c6c6')]:
  y=np.array([float(x[key])/1000 for x in r]);ax.bar(m,y,bottom=bottom,label=label,color=col,width=.75);bottom+=y
 ax.set_ylim(0,260);ax.set_title(title,loc='left',fontsize=10);ax.set_ylabel('Heat (GWh/month)',fontsize=9);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);ax.tick_params(labelsize=8);ax.spines[['top','right']].set_visible(False)
axs[-1].set_xticks(range(1,13),['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']);h,l=axs[0].get_legend_handles_labels();fig.legend(h,l,ncol=3,loc='upper center',bbox_to_anchor=(.5,.995),frameon=False,fontsize=8);fig.subplots_adjust(left=.13,right=.98,top=.88,bottom=.08,hspace=.28)
fig.savefig(R/'Fig6.svg');fig.savefig(R/'Fig6.tif',dpi=600,facecolor='white');plt.close(fig)
with Image.open(R/'Fig6.tif') as im: im.convert('RGB').save(R/'Fig6_rgb.tif',dpi=(600,600),compression='tiff_lzw')
(R/'Fig6_rgb.tif').replace(R/'Fig6.tif')
