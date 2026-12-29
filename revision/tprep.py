"""Train and store the seed-42 models for the timing campaign (Issues 17, 19-24, 33, 36), verify slices, and time the unconstrained forests that are too big to store."""
import sys,os,json,pickle,time,re
os.environ.setdefault('RXTIER','MIN')
from jobs2 import *
import shap,hashlib
from treeslice import *
def prep(ds,t,sd=42):
    fn=f'tim/m/{ds}_{t}.pkl'
    if os.path.exists(fn): return
    X,yb,ym,g,tr,te,D=D0(ds,sd); B=D['B'].to_numpy(); K=nk(D,t); out=dict(ds=ds,t=t,K=K,B=B,cl=D['cl'],names=list(X.columns)); chk={}
    m=F('lgb',t,D,sd); x=F('xgb',t,D,sd); p=other('prf',t,sd).fit(D['A'].to_numpy(np.float32),D['ab'] if t=='binary' else D['a']); f=F('rf',t,D,sd)
    ph=m.predict(B); a=alerts(m,D,t,sd,ph=ph); Z=B[a]; Z5=Z[:50]; cls=ph[a]; out.update(al=a,cls=cls)
    C=list(range(K)) if K>1 else [0]; full=contrib(m,Z5,K); xf=xcontrib(x,Z5,K); sl=[lslice(m.booster_,K,c) for c in C]; xs=[xslice(x.get_booster(),c,K) for c in C]
    chk['lgb_slice_maxdiff']=max(float(np.abs(np.asarray(s.predict(Z5,pred_contrib=True))[:,:-1]-full[:,c]).max()) for c,s in zip(C,sl))
    chk['xgb_slice_maxdiff']=max(float(np.abs(s.predict(xgb.DMatrix(Z5),pred_contribs=True)[:,:-1]-xf[:,c]).max()) for c,s in zip(C,xs))
    q=np.asarray(shap.TreeExplainer(m.booster_).shap_values(Z5)); q=q if q.ndim==3 else q[...,None]; chk['lgb_native_vs_shap']=float(max(np.abs(q[:,:,c]-full[:,c]).max() for c in C)); q=np.asarray(shap.TreeExplainer(x.get_booster()).shap_values(Z5)); q=q if q.ndim==3 else q[...,None]; chk['xgb_native_vs_shap']=float(max(np.abs(q[:,:,c]-xf[:,c]).max() for c in C))
    n=50 if ds=='ton_iot' else 3; Q=np.asarray(shap.TreeExplainer(f).shap_values(Z5[:n].astype(np.float32),check_additivity=False)); cc=C[-1] if K>1 else 1; rs=rfslice(f,cc); w=np.asarray(shap.TreeExplainer(rs).shap_values(Z5[:n].astype(np.float32),check_additivity=False)); chk['rf_slice_maxdiff']=float(np.abs(w.reshape(n,-1)-Q[:,:,cc]).max())
    e=shap.TreeExplainer(f); es=shap.TreeExplainer(rs); W=Z[:n].astype(np.float32); r=[]
    for _ in range(3 if ds=='ton_iot' else 1):
        s=time.perf_counter(); e.shap_values(W,check_additivity=False); u=time.perf_counter(); es.shap_values(W,check_additivity=False); v=time.perf_counter(); r.append(((u-s)/n*1e3,(v-u)/n*1e3))
    out['rf_time']=dict(n_alerts=n,all_ms=float(np.median([z[0] for z in r])),slice_ms=float(np.median([z[1] for z in r]))); s=time.perf_counter(); f.predict(B.astype(np.float32)); out['rf_time']['infer_ms']=(time.perf_counter()-s)/len(B)*1e3
    out['nodes']={k:nodes(mm,k) if k!='prf' else int(sum(e.tree_.node_count for e in p.estimators_)) for k,mm in [('lgb',m),('xgb',x),('prf',p),('rf',f)]}
    del f,e,es,rs
    out['check']=chk; out['lgb']=m.booster_.model_to_string(); out['xgb']=bytes(x.get_booster().save_raw('ubj')); out['lgb_sl']=[s.model_to_string() for s in sl]; out['xgb_sl']=[bytes(s.save_raw('ubj')) for s in xs]; out['prf']=p
    pickle.dump(out,open(fn,'wb')); json.dump(dict(check=chk,rf_time=out['rf_time'],nodes=out['nodes']),open(f'tim/prep_{ds}_{t}.json','w')); print('prep',ds,t,chk,out['rf_time'],flush=True)
if __name__=='__main__':
    for ds in DS:
        for t in TASKS: prep(ds,t)
