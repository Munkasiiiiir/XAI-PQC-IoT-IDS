"""Refit one seed of Table 4 from the raw files and compare split and predictions with the stored ones. Run prepare_data.py first. usage: refit_check.py [SEED]"""
import sys; from jobs import *
sd=int(sys.argv[1]) if len(sys.argv)>1 else 42; bad=0
for ds in('ton_iot','unsw_nb15','edge_iiot'):
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); D=encode(X,ym,yb,tr,te); ok=np.array_equal(te,np.load(f'pred/idx_{ds}_{sd}.npy')); bad+=not ok; print(ds,'split identical' if ok else 'SPLIT DIFFERS',flush=True)
    for t in TASKS:
        for k in('lgb','rf','xgb'):
            r=S(F(k,t,D,sd),D,t,save='_refit'); p,q=np.load('pred/_refit.npy'),np.load(f'pred/A_{ds}_{sd}_{t}_{k}.npy'); y=D['bb'] if t=='binary' else D['b']; m=float(f1_score(y,q,average='macro',zero_division=0)); n=int((p!=q).sum()); print(f"{ds} {t} {k}: macro-F1 {r['macro']:.5f}, stored {m:.5f}, {n} of {len(p):,} predictions differ",flush=True)
os.remove('pred/_refit.npy'); sys.exit(bad)
