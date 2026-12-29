"""Resource-capped host (cgroup v1), not device timing. usage: cap.py cpu SESSION | cap.py mem | cap.py one FILE LEARNER (internal).
cpu: the whole alert loop, one alert at a time, one pinned core, with the CPU quota set to 100, 50 or 25% of that core (100 ms period), interleaved in random order. mem: a fresh process per model under 256 MB to 2 GB."""
import sys,os,json,pickle,time,hashlib,struct,subprocess
for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[k]='1'
CG='/sys/fs/cgroup'; pc=time.perf_counter
import numpy as np
def w(p,v): open(p,'w').write(str(v))
def loop(d,k,S5,x,aes,only=None):
    """returns rows of [score, explain, envelope, sign, encrypt, decrypt, verify] in ms"""
    import numpy as np
    K=d['K']; Z=d['B'][d['al']]; cls=d['cls']; c0=[0]*len(Z) if K==1 else list(cls); need=sorted({c0[i] for i in S5})
    if k=='lgb':
        import lightgbm as lgb; m=lgb.Booster(model_str=d['lgb']); sl={c:lgb.Booster(model_str=d['lgb_sl'][c]) for c in need}; P=lambda q:m.predict(q,num_threads=1); E=lambda c,q:sl[c].predict(q,pred_contrib=True,num_threads=1)
    elif k=='xgb':
        import xgboost as xgb
        def ld(b): z=xgb.Booster(); z.load_model(bytearray(b)); z.set_param({'nthread':1}); return z
        m=ld(d['xgb']); sl={c:ld(d['xgb_sl'][c]) for c in need}; P=lambda q:m.predict(xgb.DMatrix(q,nthread=1)); E=lambda c,q:sl[c].predict(xgb.DMatrix(q,nthread=1),pred_contribs=True)
    else:
        import shap; m=d[k]; ex=shap.TreeExplainer(m); P=lambda q:m.predict_proba(q.astype(np.float32))[:, 1 if K==1 else slice(None)]
        def E(c,q): v=np.asarray(ex.shap_values(q.astype(np.float32),check_additivity=False)); return np.c_[v.reshape(1,q.shape[1],-1)[:,:,c if K>1 else 1],[0]]
    sha=hashlib.sha256(d['lgb'].encode()).hexdigest() if 'lgb' in d else '0'*64; canon=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    for i in S5[:3]: P(Z[i:i+1]); E(c0[i],Z[i:i+1])
    R=[]
    for i in S5:
        t0=pc(); p=P(Z[i:i+1])[0]; t1=pc(); sv=np.asarray(E(c0[i],Z[i:i+1]))[0,:-1]; t2=pc(); ix=np.argsort(-np.abs(sv))[:5]; ci=int(cls[i])
        v=dict(schema='ids-alert/1',dataset=d['ds'],seed=42,task=d['t'],model_sha256=sha,alert_id=int(i),timestamp_ms=int(time.time()*1000),class_id=ci,class_name=(d['cl'][ci] if K>1 else 'attack'),confidence=round(float(p if K==1 else p[c0[i]]),6),feature_digest_sha256=hashlib.sha256(Z[i].astype(np.float32).tobytes()).hexdigest(),top_k_shap=[dict(feature=d['names'][j],value=round(float(sv[j]),6)) for j in ix])
        msg=canon(v); t3=pc(); g=x.sign(msg); t4=pc(); nn=os.urandom(12); W=nn+aes.encrypt(nn,struct.pack('>I',len(msg))+msg+g,b'ids-alert/1'); t5=pc(); q=aes.decrypt(nn,W[12:],b'ids-alert/1'); t6=pc(); a,=struct.unpack('>I',q[:4]); x.verify(q[4:4+a],q[4+a:]); y=json.loads(q[4:4+a]); assert y['schema']=='ids-alert/1' and y['model_sha256']==sha; t7=pc()
        R.append([(b-a_)*1e3 for a_,b in zip((t0,t1,t2,t3,t4,t5,t6),(t1,t2,t3,t4,t5,t6,t7))])
    return R
def pin():
    os.sched_setaffinity(0,{max(os.sched_getaffinity(0))})
    try: os.nice(-10)
    except Exception: pass
def cpu(sid,n=100):
    import numpy as np,pqc
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    pin(); r=np.random.default_rng(sid+500); x=pqc.Pre(); aes=AESGCM(os.urandom(32)); out=dict(session=sid,utc=time.strftime('%FT%TZ',time.gmtime()),n=n,s={}); g=CG+'/cpu/rxcap'; os.makedirs(g,exist_ok=True); w(g+'/cpu.cfs_period_us',100000); w(g+'/cpu.cfs_quota_us',-1); w(g+'/cgroup.procs',os.getpid())
    try:
        for f in r.permutation(sorted(os.listdir('tim/m'))):
            d=pickle.load(open('tim/m/'+f,'rb')); d.pop('prf',None); S5=r.choice(len(d['al']),n,replace=False)
            for k in r.permutation(['lgb','xgb']):
                for q in r.permutation([100,50,25]):
                    w(g+'/cpu.cfs_quota_us',int(q)*1000); st=open(g+'/cpu.stat').read(); t=pc(); R=loop(d,k,S5,x,aes); el=pc()-t; w(g+'/cpu.cfs_quota_us',-1); out['s'][f'{f[:-4]}|{k}|{q}']=np.round(R,5).tolist()
    finally: w(CG+'/cpu/cgroup.procs',os.getpid()); os.rmdir(g)
    json.dump(out,open(f'tim/cap_{sid:02d}.json','w')); print('session',sid,flush=True)
def one(f,k):
    import numpy as np,resource,pqc
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    d=pickle.load(open(f,'rb')); d['B']=d['B'][d['al']]; d['al']=np.arange(len(d['B'])); x=pqc.Pre(); R=loop(d,k,list(range(50)),x,AESGCM(os.urandom(32))); a=np.array(R); print(json.dumps(dict(ok=True,med=float(np.median(a.sum(1))),peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)))
def mem():
    """each learner gets a file holding only its own model, so the cap is not spent on the others"""
    out={}; import numpy as np; T='tim/capm'; os.makedirs(T,exist_ok=True)
    for f in sorted(os.listdir('tim/m')):
        d=pickle.load(open('tim/m/'+f,'rb')); base={k:d[k] for k in('ds','t','K','B','al','cls','cl','names')}; base['B']=d['B'][d['al']]; base['al']=np.arange(len(d['al']))
        for k,ks in(('lgb',('lgb','lgb_sl')),('xgb',('xgb','xgb_sl')),('prf',('prf',)),('rf',())):
            q=dict(base,**{j:d[j] for j in ks}); fn=f'{T}/x.pkl'
            if k=='rf':
                import subprocess as sp; r=sp.run([sys.executable,'cap.py','rf',f,fn],capture_output=True,text=True); assert r.returncode==0,r.stderr[-500:]
            else: pickle.dump(q,open(fn,'wb'))
            for mb in(256,512,1024,2048,None):
                g=CG+'/memory/rxcap'; os.makedirs(g,exist_ok=True); w(g+'/memory.limit_in_bytes',-1 if mb is None else mb<<20)
                r=subprocess.run([sys.executable,'cap.py','one',fn,k],capture_output=True,text=True,preexec_fn=lambda:w(g+'/cgroup.procs',os.getpid()),timeout=1500); s=r.stdout.strip().splitlines(); res=json.loads(s[-1]) if r.returncode==0 and s else dict(ok=False,rc=r.returncode,err=r.stderr[-200:]); res['cg_peak']=int(open(g+'/memory.max_usage_in_bytes').read())/2**20; os.rmdir(g); out[f'{f[:-4]}|{k}|{mb}']=res; print(f[:-4],k,mb,res,flush=True)
            os.remove(fn); json.dump(out,open('tim/capmem.json','w'),indent=1)
def rf(f,fn):
    from jobs2 import D0,np; from models import make
    d=pickle.load(open('tim/m/'+f,'rb')); X,yb,ym,g,tr,te,D=D0(d['ds'],42); m=make('rf',d['t'],42,2); m.fit(D['A'].to_numpy(np.float32),D['ab'] if d['t']=='binary' else D['a']); m.n_jobs=1
    q={k:d[k] for k in('ds','t','K','cls','cl','names')}; q['B']=d['B'][d['al']]; q['al']=np.arange(len(d['al'])); q['rf']=m; pickle.dump(q,open(fn,'wb'),protocol=5)
if __name__=='__main__': {'cpu':lambda:cpu(int(sys.argv[2])),'mem':mem,'one':lambda:one(sys.argv[2],sys.argv[3]),'rf':lambda:rf(sys.argv[2],sys.argv[3])}[sys.argv[1]]()
