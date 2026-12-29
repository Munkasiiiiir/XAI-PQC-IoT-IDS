"""Issue 36: peak resident memory of the unconstrained forests. Each forest is trained, written to a temporary file, measured in fresh processes and deleted. usage: mem_rf.py (spawns itself)."""
import sys,json,os,subprocess,tempfile
if len(sys.argv)>1:
    mode,ds,t,p=sys.argv[1:]
    if mode=='train':
        os.environ.setdefault('RXTIER','MIN')
        from jobs2 import *
        import joblib; b=pickle.load(open(f'tim/m/{ds}_{t}.pkl','rb')); np.savez(p+'.npz',B=b['B'],al=b['al']); X,yb,ym,g,tr,te,D=D0(ds,42); m=F('rf',t,D,42); joblib.dump(m,p); print(nodes(m,'rf'),flush=True); sys.exit()
    import resource,joblib,numpy as np; d=np.load(p+'.npz'); B=d['B']; Z=B[d['al']]; m=joblib.load(p); m.n_jobs=1; rss=lambda:resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024; r0=rss()
    if mode=='predict': m.predict_proba(B.astype(np.float32))
    elif mode=='explain':
        import shap; shap.TreeExplainer(m).shap_values(Z[:50 if ds=='ton_iot' else 3].astype(np.float32),check_additivity=False)
    print(json.dumps(dict(base_mb=r0,peak_mb=rss())))
else:
    o=json.load(open('tim/mem.json'))
    for ds in ['ton_iot','unsw_nb15','edge_iiot']:
        for t in ['binary','multi']:
            if f'{ds}_{t}|rf|explain' in o: continue
            with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as q:
                run=lambda mode:subprocess.run([sys.executable,'mem_rf.py',mode,ds,t,q+'/rf.joblib'],capture_output=True,text=True,check=True).stdout.strip().splitlines()[-1]
                n=run('train')
                for mode in('load','predict','explain'): o[f'{ds}_{t}|rf|{mode}']=json.loads(run(mode)); print(ds,t,n,mode,o[f'{ds}_{t}|rf|{mode}'],flush=True)
            json.dump(o,open('tim/mem.json','w'),indent=1)
