"""Issue 36: peak resident memory in a fresh process per model. usage: mem.py (spawns itself)."""
import sys,json,os,subprocess
if len(sys.argv)>1:
    import resource,pickle,numpy as np; fi,k,mode=sys.argv[1:]; d=pickle.load(open('tim/m/'+fi,'rb')); B,Z=d['B'],d['B'][d['al']]; 
    if k=='lgb': import lightgbm as lgb; m=lgb.Booster(model_str=d['lgb']); s=lgb.Booster(model_str=d['lgb_sl'][0])
    elif k=='xgb': import xgboost as xgb; m=xgb.Booster(); m.load_model(bytearray(d['xgb'])); s=xgb.Booster(); s.load_model(bytearray(d['xgb_sl'][0]))
    else: m=d['prf']
    r0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if mode=='predict': {'lgb':lambda:m.predict(B,num_threads=1),'xgb':lambda:m.predict(xgb.DMatrix(B)),'prf':lambda:m.predict_proba(B.astype(np.float32))}[k]()
    elif mode=='explain': {'lgb':lambda:s.predict(Z,pred_contrib=True,num_threads=1),'xgb':lambda:s.predict(xgb.DMatrix(Z),pred_contribs=True),'prf':lambda:__import__('shap').TreeExplainer(m).shap_values(Z[:50].astype(np.float32),check_additivity=False)}[k]()
    print(json.dumps(dict(base_mb=r0/1024,peak_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)))
else:
    o={f'{f[:-4]}|{k}|{m}':json.loads(subprocess.run([sys.executable,'mem.py',f,k,m],capture_output=True,text=True).stdout.strip().splitlines()[-1]) for f in sorted(os.listdir('tim/m')) if f.endswith('.pkl') for k in('lgb','xgb','prf') for m in('load','predict','explain')}; json.dump(o,open('tim/mem.json','w'),indent=1)
