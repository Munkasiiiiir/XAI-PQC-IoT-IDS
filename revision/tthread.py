"""Item 7: batched against single-alert TreeSHAP with one and with two threads, built-in routine and shap package, in fresh processes. usage: tthread.py (spawns itself: 10 sessions x 2 thread counts, random order)"""
import sys,os,json,subprocess,time
if len(sys.argv)==1:
    import random; random.seed(0)
    for s in range(10):
        q=[1,2]; random.shuffle(q)
        for n in q: subprocess.run([sys.executable,'tthread.py',str(s),str(n)],check=True,env={**os.environ,'OMP_NUM_THREADS':str(n),'OPENBLAS_NUM_THREADS':'1'})
    sys.exit()
import pickle,numpy as np,lightgbm as lgb,shap
s,n=map(int,sys.argv[1:]); C=sorted(os.sched_getaffinity(0)); os.sched_setaffinity(0,set(C[-n:])); pc=time.perf_counter; R=np.random.default_rng([s,n])
def med(f,r):
    v=[]
    for _ in range(r): t=pc(); f(); v.append(pc()-t)
    return float(np.median(v))*1e3
o={}; K=[f'{d}_{t}' for d in('ton_iot','unsw_nb15','edge_iiot') for t in('binary','multi')]
for k in R.permutation(K):
    d=pickle.load(open(f'tim/m/{k}.pkl','rb')); Z=d['B'][d['al']]; c=0 if d['K']==1 else int(np.bincount(d['cls'].astype(int)).argmax()); b=lgb.Booster(model_str=d['lgb_sl'][c]); a=lgb.Booster(model_str=d['lgb']); eb,ea=shap.TreeExplainer(b),shap.TreeExplainer(a); one=R.choice(len(Z),20,replace=False); N=len(Z); r={}
    J={'slice|built-in':lambda q:b.predict(q,pred_contrib=True,num_threads=n),'slice|shap':lambda q:eb.shap_values(q),'all|built-in':lambda q:a.predict(q,pred_contrib=True,num_threads=n),'all|shap':lambda q:ea.shap_values(q)}
    for q in R.permutation(list(J)): f=J[q]; f(Z[:2]); r[q+'|batch']=med(lambda:f(Z),3 if q[0]=='s' else 1)/N; r[q+'|single']=med(lambda:[f(Z[i:i+1]) for i in one],1)/20
    o[str(k)]=r
json.dump(dict(session=s,threads=n,utc=time.strftime('%FT%TZ',time.gmtime()),s=o),open(f'tim/thr_{s:02d}_{n}.json','w'),indent=1)
