"""Edge-IIoTset without the 11 capture-artefact fields on a split regrouped after the fields are gone. Shown in the supplement only: the fold is unusable (see the text). usage: freshsplit.py SEED... -> res/FS_edge_iiot_SEED.json, pred/FS_*"""
import sys; from jobs import *
for sd in map(int,sys.argv[1:]):
    X,yb,ym,_,_=data('edge_iiot'); Xa=X[[c for c in X if c not in ART]]; g=key(Xa); tr,te,fr,f=split(ym,g,sd); D=encode(Xa,ym,yb,tr,te); np.save(f'pred/FSidx_edge_iiot_{sd}.npy',te.astype(np.int32)); o=dict(seed=sd,groups=int(g.max()+1),test_rows=len(te),test_groups=int(len(np.unique(g[te]))),absent=[k for k,v in fr.items() if v==0])
    for t in TASKS:
        y=D['bb'] if t=='binary' else D['b']; here=np.unique(y); mj=np.bincount(D['ab'] if t=='binary' else D['a']).argmax(); n=2 if t=='binary' else len(D['cl'])
        o[f'{t}|majority']=float(f1_score(y,np.full(len(y),mj),average=None,labels=range(n),zero_division=0).mean())
        for k in('lgb','rf'): r=S(F(k,t,D,sd),D,t,save=f'FS_edge_iiot_{sd}_{t}_{k}'); p=np.load(f'pred/FS_edge_iiot_{sd}_{t}_{k}.npy'); r['macro_present']=float(f1_score(y,p,average=None,labels=range(n),zero_division=0)[here].mean()); o[f'{t}|{k}']=r; print(sd,t,k,r['macro'],r['macro_present'],flush=True)
    json.dump(dict(job='FS',dataset='edge_iiot',seed=sd,out=o),open(f'res/FS_edge_iiot_{sd}.json','w'),indent=1)
