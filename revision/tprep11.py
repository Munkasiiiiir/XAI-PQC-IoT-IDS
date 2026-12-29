"""Item 11: seed-42 Edge-IIoTset models trained without the 11 artefact fields, bundled like tprep.py (no unconstrained forest). The original Edge-IIoTset bundles are linked next to them, so both are timed in the same sessions:
tprep11.py; for i in 0..9: RXM=tim/m11 RXO=af python3 tses.py $i"""
import os
os.environ.setdefault('RXTIER','MIN')
from jobs2 import *
from treeslice import *
os.makedirs('tim/m11',exist_ok=True); ds='edge_iiot'; X,yb,ym,g,tr,te,D=D0(ds,42); keep=[c for c in X.columns if c not in ART]; D['A'],D['B']=D['A'][keep],D['B'][keep]; D['num']=[c for c in D['num'] if c in keep]; D['cat']=[c for c in D['cat'] if c in keep]; info={}
for t in TASKS:
    B=D['B'].to_numpy(); K=nk(D,t); m=F('lgb',t,D,42); x=F('xgb',t,D,42); p=other('prf',t,42).fit(D['A'].to_numpy(np.float32),D['ab'] if t=='binary' else D['a']); a=alerts(m,D,t,42); Z=B[a]; C=list(range(K)) if K>1 else [0]; sl=[lslice(m.booster_,K,c) for c in C]; xs=[xslice(x.get_booster(),c,K) for c in C]; full=contrib(m,Z[:50],K); xf=xcontrib(x,Z[:50],K)
    chk=dict(lgb=max(float(np.abs(np.asarray(s.predict(Z[:50],pred_contrib=True))[:,:-1]-full[:,c]).max()) for c,s in zip(C,sl)),xgb=max(float(np.abs(s.predict(xgb.DMatrix(Z[:50]),pred_contribs=True)[:,:-1]-xf[:,c]).max()) for c,s in zip(C,xs)))
    pickle.dump(dict(ds=ds,t=t,K=K,B=B,cl=D['cl'],names=keep,al=a,cls=m.predict(B)[a],lgb=m.booster_.model_to_string(),xgb=bytes(x.get_booster().save_raw('ubj')),lgb_sl=[s.model_to_string() for s in sl],xgb_sl=[bytes(s.save_raw('ubj')) for s in xs],prf=p),open(f'tim/m11/{ds}_{t}_af.pkl','wb'))
    if not os.path.exists(f'tim/m11/{ds}_{t}.pkl'): os.symlink(f'../m/{ds}_{t}.pkl',f'tim/m11/{ds}_{t}.pkl')
    info[t]=dict(features=len(keep),slice_check=chk,nodes=dict(lgb=nodes(m,'lgb'),xgb=nodes(x,'xgb')),macro=dict(lgb=S(m,D,t)['macro'],xgb=S(x,D,t)['macro'])); print(t,info[t],flush=True)
json.dump(info,open('tim/prep_af.json.tmp','w')); os.rename('tim/prep_af.json.tmp','tim/af_info.json')
