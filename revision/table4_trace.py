"""Every score behind Table 4, one line per fit: the split file, the prediction file, their SHA-256 and the macro-F1. usage: table4_trace.py OUT.csv
The mean and SD of each (dataset, task, splits, learner) are the cells of Table 4. Needs only pred/ and manifests/."""
import sys,csv,hashlib,numpy as np,pandas as pd
from data import N,DS
h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
def mf(y,p,n): return float(np.mean([2*((y==c)&(p==c)).sum()/max(1,(y==c).sum()+(p==c).sum()) for c in range(n)]))
w=csv.writer(open(sys.argv[1],'w',newline='')); w.writerow('dataset task splits learner seed macro_f1 split_file split_sha256 prediction_file prediction_sha256'.split()); G={}
for d in DS:
    lab=pd.read_csv(f'manifests/{d}_rows.csv.gz').label.astype(str); Y={'binary':(lab.str.lower()!='normal').astype(int).to_numpy(),'multi':pd.factorize(lab,sort=True)[0]}
    for t in Y:
        for nm,K,I,ss in(('8 reported','A','idx',[42,123,2024,7,13,19,2025,2026]),('20 random','D','idxr',range(100,120))):
            for k in('lgb','rf','xgb'):
                if K=='D' and k=='xgb': continue
                for s in ss: a,b=f'pred/{I}_{d}_{s}.npy',f'pred/{K}_{d}_{s}_{t}_{k}.npy'; v=mf(Y[t][np.load(a)],np.load(b),Y[t].max()+1); G.setdefault((d,t,nm,k),[]).append(v); w.writerow([N[d],t,nm,k,s,f'{v:.5f}',a,h(a),b,h(b)])
for k,v in G.items(): print(f"{N[k[0]]}, {k[1]}, {k[2]}, {k[3]}: {np.mean(v):.3f} ± {np.std(v,ddof=1):.3f}")
