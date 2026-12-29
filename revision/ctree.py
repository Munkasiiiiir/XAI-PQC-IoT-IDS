"""Compiled scoring: each stored model turned into C with Treelite/TL2cgen, one flow at a time, against the library call used in the main loop. usage: ctree.py build | ctree.py run SESSION"""
import sys,os,json,pickle,time
os.environ['OMP_NUM_THREADS']='1'
import numpy as np,treelite,tl2cgen,lightgbm as lgb,xgboost as xgb,ctypes
pc=time.perf_counter
def tl(d,k):
    if k=='lgb': return treelite.frontend.from_lightgbm(lgb.Booster(model_str=d['lgb']))
    b=xgb.Booster(); b.load_model(bytearray(d['xgb'])); j=json.loads(bytes(b.save_raw('json')))
    def strip(o):
        if isinstance(o,dict): return {q:strip(v) for q,v in o.items() if q!='cats'}
        return [strip(v) for v in o] if isinstance(o,list) else o
    j=strip(j); bs=j['learner']['learner_model_param']['base_score']; v=json.loads(bs) if bs.startswith('[') else [float(bs)]; assert len(v)==1 or max(map(abs,v))<1e-3,v; v=v if len(v)==1 else [0.0]; j['learner']['learner_model_param']['base_score']=repr(v[0]); return treelite.frontend.from_xgboost_json(json.dumps(j))
def build():
    os.makedirs('tim/ct',exist_ok=True); o={}
    for f in sorted(os.listdir('tim/m')):
        d=pickle.load(open('tim/m/'+f,'rb')); Z=d['B'][d['al']]
        for k in('lgb','xgb'):
            fn=f'tim/ct/{f[:-4]}_{k}.so'; t=time.time()
            if not os.path.exists(fn): tl2cgen.export_lib(tl(d,k),toolchain='gcc',libpath=fn,params={'parallel_comp':32,'quantize':0},nthread=2,options=['-O1'])
            p=tl2cgen.Predictor(fn,nthread=1); q=np.asarray(p.predict(tl2cgen.DMatrix(Z.astype(np.float32 if k=='xgb' else np.float64)))).reshape(len(Z),-1); r=np.asarray(lgb.Booster(model_str=d['lgb']).predict(Z) if k=='lgb' else (lambda b:(b.load_model(bytearray(d['xgb'])),b.predict(xgb.DMatrix(Z)))[1])(xgb.Booster())).reshape(len(Z),-1); o[f'{f[:-4]}|{k}']=dict(maxdiff=float(np.abs(q-r).max()),mb=os.path.getsize(fn)/2**20,build_s=time.time()-t); print(f,k,o[f'{f[:-4]}|{k}'],flush=True); json.dump(o,open('tim/ct_info.json','w'),indent=1)
def run(sid):
    os.sched_setaffinity(0,{max(os.sched_getaffinity(0))}); r=np.random.default_rng(sid+900); o={}
    try: os.nice(-10)
    except Exception: pass
    for f in r.permutation(sorted(os.listdir('tim/m'))):
        d=pickle.load(open('tim/m/'+f,'rb')); Z=d['B'][d['al']]; I=r.choice(len(Z),100,replace=False); lb=lgb.Booster(model_str=d['lgb']); xb=xgb.Booster(); xb.load_model(bytearray(d['xgb'])); xb.set_param({'nthread':1}); J={}
        for k in('lgb','xgb'):
            p=tl2cgen.Predictor(f'tim/ct/{f[:-4]}_{k}.so',nthread=1); T=np.float64 if k=='lgb' else np.float32; J[f'{k}|compiled']=lambda i,p=p,T=T:p.predict(tl2cgen.DMatrix(Z[i:i+1].astype(T)))
        J['lgb|library']=lambda i:lb.predict(Z[i:i+1],num_threads=1); J['xgb|library']=lambda i:xb.predict(xgb.DMatrix(Z[i:i+1],nthread=1))
        for k in r.permutation(list(J)):
            g=J[k]; [g(i) for i in I[:10]]; v=[]
            for i in I: t=pc(); g(i); v.append((pc()-t)*1e3)
            o[f'{f[:-4]}|{k}']=float(np.median(v))
    json.dump(o,open(f'tim/ct_{sid:02d}.json','w'))
if __name__=='__main__': build() if sys.argv[1]=='build' else run(int(sys.argv[2]))
