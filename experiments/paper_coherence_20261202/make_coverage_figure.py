"""Plot verified cached diagnostic aggregates; no model/data inference."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2]
d=json.loads((ROOT/'reports/paper_coherence_20261202/input_capacity_audit.json').read_text())['results']
keys=['class2/non_msg','class3/non_msg','class3/all']
labels=['Klasse 2 buiten MSG (n=108)','Klasse 3 buiten MSG (n=108)','Klasse 3 totaal (n=300)']
L=np.array([d[k]['baseline_mrr25'] for k in keys]);R=np.array([d[k]['pool_recall_and_free_ranking_oracle_mrr'] for k in keys])
fig,ax=plt.subplots(figsize=(8,4.7));y=np.arange(3)
ax.barh(y,L,color='#25485d',label='Gerealiseerde MRR@25');ax.barh(y,R-L,left=L,color='#86b3be',label='Rangschikkingsruimte tot oracle');ax.barh(y,1-R,left=R,color='#d6d5d0',label='Waarheid ontbreekt uit top60')
for i in range(3):
 for left,v in [(0,L[i]),(L[i],R[i]-L[i]),(R[i],1-R[i])]:ax.text(left+v/2,i,f'{v:.3f}',ha='center',va='center',fontsize=9,color='white' if left==0 else '#172b35')
ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,1);ax.set_xlabel('Ontleding van maximaal mogelijke querybijdrage',labelpad=10)
ax.spines[['top','right']].set_visible(False)
fig.legend(loc='lower center',bbox_to_anchor=(.5,.025),ncol=1,frameon=False,fontsize=9)
fig.suptitle('Vaste V26e-top60: dekking en rangschikking apart',x=.02,ha='left',fontsize=12,fontweight='bold')
fig.subplots_adjust(left=.32,right=.98,top=.84,bottom=.40)
p=ROOT/'docs/monografie_20261119/figuren'
for ext in ['png','svg']:fig.savefig(p/f'fig97_dekking_rangschikking.{ext}',dpi=180,bbox_inches='tight')
plt.close(fig)
