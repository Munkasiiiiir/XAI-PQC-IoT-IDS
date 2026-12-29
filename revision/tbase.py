"""Issues 17, 18, 20: scoring time of ExtraTrees, MLP and the unconstrained forest, and forest TreeSHAP (all classes and one-class slice). Seed-42 models are trained into a temporary folder ($RXTMP), timed in ten fresh pinned processes in random order, then deleted. usage: tbase.py (spawns itself)"""
import sys,os,json,subprocess,tempfile,time
for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[k]='1'
SET=[(d,t) for d in('ton_iot','unsw_nb15','edge_iiot') for t in('binary','multi')]
if len(sys.argv)>1 and sys.argv[1]=='train':
    os.environ.setdefault('RXTIER','MIN')
    from jobs2 import *
    import joblib; Q=sys.argv[2]
    for ds,t in SET:
        X,yb,ym,g,tr,te,D=D0(ds,42); A=D['A'].to_numpy(np.float32); y=D['ab'] if t=='binary' else D['a']
        for k in('et','mlp'): joblib.dump(other(k,t,42).fit(A,y),f'{Q}/{ds}_{t}_{k}.joblib')
        joblib.dump(F('rf',t,D,42),f'{Q}/{ds}_{t}_rf.joblib'); print('trained',ds,t,flush=True)
elif len(sys.argv)>1:
    import pickle,joblib,shap,numpy as np; from treeslice import rfslice
    Q,sid=sys.argv[2],int(sys.argv[3]); pc=time.perf_counter; os.sched_setaffinity(0,{max(os.sched_getaffinity(0))})
    try: os.nice(-10)
    except Exception: pass
    def med(f,r):
        v=[]
        for _ in range(r): s=pc(); f(); v.append(pc()-s)
        return float(np.median(v))*1e3
    R=np.random.default_rng(1000+sid); o=dict(session=sid,utc=time.strftime('%FT%TZ',time.gmtime()),cfg='one pinned core, one thread',s={})
    for i in R.permutation(len(SET)):
        ds,t=SET[i]; d=pickle.load(open(f'tim/m/{ds}_{t}.pkl','rb')); B=d['B'].astype(np.float32); Z=B[d['al']]; cls=np.asarray(d['cls']); del d; one=R.choice(len(Z),5,replace=False); r={}
        for k in R.permutation(['et','mlp','rf']):
            m=joblib.load(f'{Q}/{ds}_{t}_{k}.joblib')
            if k!='mlp': m.n_jobs=1
            J={f'{k}|infer_test':(lambda:m.predict_proba(B),len(B),1),f'{k}|infer_single':(lambda:[m.predict_proba(Z[j:j+1]) for j in one],5,1)}
            if k=='rf':
                n=20 if ds=='ton_iot' else 3; c=int(np.bincount(cls.astype(int)).argmax()) if t=='multi' else 1; W=Z[cls==c][:n] if t=='multi' else Z[:n]; e=shap.TreeExplainer(m); es=shap.TreeExplainer(rfslice(m,c)); J['rf|all_shap']=(lambda:e.shap_values(W,check_additivity=False),len(W),1); J['rf|slice_shap']=(lambda:es.shap_values(W,check_additivity=False),len(W),1); r['n_alerts']=len(W)
            m.predict_proba(Z[:10])
            for q in R.permutation(list(J)): f,nn,rr=J[q]; r[str(q)]=med(f,rr)/nn
            m=e=es=J=f=None
        o['s'][f'{ds}_{t}']=r; print(sid,ds,t,r,flush=True)
    json.dump(o,open(f'tim/base_{sid:02d}.json','w'),indent=1)
else:
    with tempfile.TemporaryDirectory(dir=os.environ.get('RXTMP')) as q:
        subprocess.run([sys.executable,'tbase.py','train',q],check=True)
        for s in range(10): subprocess.run([sys.executable,'tbase.py','time',q,str(s)],check=True)
