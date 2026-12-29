"""Batch 5 (third issue list). usage: jobs5.py. Resumable, one JSON per job in res/.
K9 = exact repeat of the ToN-IoT seed 13 tuning run. K8 = why that seed is low: every LightGBM candidate refitted on the full training fold, with training loss and test F1 per class, and the selected forest.
T8, T9 = two repeats of the reported detection fits on UNSW-NB15 and Edge-IIoTset (ToN-IoT was repeated in batch 4)."""
import os
os.environ['RXTIER']='FULL'
from jobs4 import *
from jobs2 import K_
K9_=K_
def K8_(ds,sd):
    """two processes; training loss on 20,000 fixed training rows after 25, 50, 100, 200 and all rounds."""
    import ast; from joblib import Parallel,delayed
    X,yb,ym,g,tr,te,D=D0(ds,sd); A=D['A'].to_numpy(); ix=np.random.default_rng(0).choice(len(A),20000,replace=False); y=D['a'][ix]
    ls=lambda p:float(-np.log(np.clip(p[np.arange(len(p)),y],1e-15,1)).mean())
    def fit(a,b):
        m=make('lgb','multi',sd,NJ).set_params(num_leaves=a,n_estimators=b); m.fit(A,D['a']); m._u=np.arange(20); q=S(m,D,'multi'); p=m.predict_proba(A[ix])
        return f'lgb|{a}|{b}',dict(macro=q['macro'],pc=q['pc'],finite=bool(np.isfinite(p).all()),train_loss=ls(p),curve={str(n):ls(m.predict_proba(A[ix],num_iteration=n)) for n in(25,50,100,200) if n<b})
    def rf():
        best=ast.literal_eval(json.load(open(f'res/K_{ds}_{sd}.json'))['out']['multi|rf']['best']); m=make('rf','multi',sd,NJ).set_params(**best); m.fit(A.astype(np.float32),D['a']); m._u=np.arange(20); q=S(m,D,'multi'); return 'rf',dict(macro=q['macro'],pc=q['pc'])
    o=dict(Parallel(n_jobs=2)([delayed(rf)()]+[delayed(fit)(a,b) for b in(400,200) for a in(15,31,63,127)]))
    for n,z in(('test_n','b'),('train_n','a')): o[n]=dict(zip(D['cl'],np.bincount(D[z],minlength=len(D['cl'])).tolist()))
    return o
if __name__=='__main__':
    FN={k[:-1]:v for k,v in globals().items() if re.fullmatch(r'[A-Z]\d?_',k)}
    work([('K9','ton_iot',13),('T8','unsw_nb15',42),('T9','unsw_nb15',42),('T8','edge_iiot',42),('T9','edge_iiot',42),('K8','ton_iot',13)],FN); print('DONE5',flush=True)
