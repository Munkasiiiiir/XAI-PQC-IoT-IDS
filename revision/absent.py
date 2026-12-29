"""Random-placement splits whose test fold lacks a class, and Table 4 scores if that class is left out instead of counted as zero. Reads pred/ and manifests/. Writes absent.json."""
import json,numpy as np,pandas as pd
from data import DS
def mf(y,p,k): return float(np.mean([2*((y==c)&(p==c)).sum()/max(1,((y==c).sum()+(p==c).sum())) for c in k]))
O={}
for d in DS:
    y,cl=pd.factorize(pd.read_csv(f'manifests/{d}_rows.csv.gz').label.astype(str),sort=True); n=len(cl); L=[]; Q={k:dict(zero=[],left_out=[]) for k in('lgb','rf')}
    for s in range(100,120):
        i=np.load(f'pred/idxr_{d}_{s}.npy'); a=np.unique(y[i]); L+=[[s,[cl[c] for c in range(n) if c not in a]]] if len(a)<n else []
        for k in Q: p=np.load(f'pred/D_{d}_{s}_multi_{k}.npy'); Q[k]['zero'].append(mf(y[i],p,range(n))); Q[k]['left_out'].append(mf(y[i],p,a))
    O[d]=dict(splits=L,**{k:{q:float(np.mean(v)) for q,v in z.items()} for k,z in Q.items()})
json.dump(O,open('absent.json','w'),indent=1); print(O)
