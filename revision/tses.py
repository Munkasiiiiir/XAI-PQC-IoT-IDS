"""Issues 17, 19, 21, 24, 33: one pinned, interleaved timing session. usage: tses.py SESSION_ID"""
import sys,os,json,pickle,time,hashlib,platform,struct
for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[k]='1'
import numpy as np,lightgbm as lgb,xgboost as xgb,shap,pqc
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes
import importlib
pc=time.perf_counter
def med(f,r=3):
    v=[]
    for _ in range(r): t=pc(); f(); v.append(pc()-t)
    return float(np.median(v))*1e3
def main(sid):
    if hasattr(os,'sched_setaffinity'): os.sched_setaffinity(0,{max(os.sched_getaffinity(0))})
    try: os.nice(-10)
    except Exception: pass
    R=np.random.default_rng(sid); out=dict(session=sid,utc=time.strftime('%FT%TZ',time.gmtime()),host=platform.platform(),cfg='one pinned core, one thread',s={})
    X=pqc.Pre(); C=pqc.C44(); W=importlib.import_module('pqcrypto.sign.ml_dsa_44'); wp,ws=W.keygen(); e=ec.generate_private_key(ec.SECP256R1()); ep=e.public_key(); H=ec.ECDSA(hashes.SHA256())
    BK={'OpenSSL':(X.sign,X.verify),'scalar C':(C.sign,C.verify),'pqcrypto':(lambda m:W.sign(ws,m),lambda m,g:W.verify(wp,m,g)),'classical':(lambda m:e.sign(m,H),lambda m,g:ep.verify(g,m,H))}; aes=AESGCM(os.urandom(32))
    MD=os.environ.get('RXM','tim/m'); fs=sorted(f for f in os.listdir(MD) if f.endswith('.pkl'))
    for fi in R.permutation(fs):
        d=pickle.load(open(MD+'/'+fi,'rb')); K=d['K']; B=d['B']; Z=B[d['al']]; cls=d['cls']; o={}; ln=lgb.Booster(model_str=d['lgb']); xb=xgb.Booster(); xb.load_model(bytearray(d['xgb'])); xb.set_param({'nthread':1})
        ls=[lgb.Booster(model_str=s) for s in d['lgb_sl']]; xs=[]
        for s in d['xgb_sl']: b=xgb.Booster(); b.load_model(bytearray(s)); b.set_param({'nthread':1}); xs.append(b)
        c0=[0]*len(Z) if K==1 else list(cls); u=sorted(set(c0)); by={c:np.where(np.array(c0)==c)[0] for c in u}; n=len(Z); one=R.choice(n,20,replace=False)
        P1=dict(num_threads=1); L={}
        LP=lambda q:ln.predict(q,num_threads=1); XP=lambda q:xb.predict(xgb.DMatrix(q,nthread=1)); LS=lambda c,q:ls[c].predict(q,pred_contrib=True,num_threads=1); XS=lambda c,q:xs[c].predict(xgb.DMatrix(q,nthread=1),pred_contribs=True)
        el={c:shap.TreeExplainer(ls[c]) for c in u}; ex={c:shap.TreeExplainer(xs[c]) for c in u}; ea=shap.TreeExplainer(ln); exa=shap.TreeExplainer(xb); pr=d['prf']; ep_=shap.TreeExplainer(pr); Zf=Z.astype(np.float32); Bf=B.astype(np.float32)
        def grp(f): return lambda:[f(c,Z[by[c]]) for c in u]
        def sg(f): return lambda:[f(c0[i],Z[i:i+1]) for i in one]
        J={'lgb|infer_test':(lambda:LP(B),len(B),1),'xgb|infer_test':(lambda:XP(B),len(B),1),'prf|infer_test':(lambda:pr.predict_proba(Bf),len(B),1),'lgb|infer_200':(lambda:LP(Z),n,3),'xgb|infer_200':(lambda:XP(Z),n,3),'prf|infer_200':(lambda:pr.predict_proba(Zf),n,3),
         'lgb|slice_native':(grp(LS),n,3),'xgb|slice_native':(grp(XS),n,3),'lgb|slice_shap':(grp(lambda c,q:el[c].shap_values(q)),n,1),'xgb|slice_shap':(grp(lambda c,q:ex[c].shap_values(q)),n,1),'lgb|all_native':(lambda:ln.predict(Z,pred_contrib=True,num_threads=1),n,1),'xgb|all_native':(lambda:xb.predict(xgb.DMatrix(Z,nthread=1),pred_contribs=True),n,1),'prf|all_shap':(lambda:ep_.shap_values(Zf[:50],check_additivity=False),min(50,n),1),
         'lgb|infer_single':(lambda:[LP(Z[i:i+1]) for i in one],20,1),'xgb|infer_single':(lambda:[XP(Z[i:i+1]) for i in one],20,1),'prf|infer_single':(lambda:[pr.predict_proba(Zf[i:i+1]) for i in one[:5]],5,1),'lgb|slice_native_single':(sg(LS),20,1),'xgb|slice_native_single':(sg(XS),20,1),'lgb|slice_shap_single':(sg(lambda c,q:el[c].shap_values(q)),20,1),'xgb|slice_shap_single':(sg(lambda c,q:ex[c].shap_values(q)),20,1),'lgb|all_native_single':(lambda:[ln.predict(Z[i:i+1],pred_contrib=True,num_threads=1) for i in one],20,1),'xgb|all_native_single':(lambda:[xb.predict(xgb.DMatrix(Z[i:i+1],nthread=1),pred_contribs=True) for i in one],20,1)}
        for q in (1,8,32,128,200):
            for nm,f in(('lgb',LS),('xgb',XS)): c=max(by,key=lambda c:len(by[c])); z=np.resize(Z[by[c]],(q,Z.shape[1])); J[f'{nm}|service_{q}']=(lambda f=f,c=c,z=z:f(c,z),1,3)
        for k in R.permutation(list(J)): f,nn,r=J[k]; f() if r>1 else None; o[k]=med(f,r)/nn
        # measured whole loop, 100 alerts per backend, learner and mode
        canon=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode(); sha=hashlib.sha256(d['lgb'].encode()).hexdigest(); S5=R.choice(n,min(100,n),replace=False); lp={}
        def body(i,p,sv,bk):
            t0=pc(); ix=np.argsort(-np.abs(sv))[:5]; ci=int(cls[i]); v=dict(schema='ids-alert/1',dataset=d['ds'],seed=42,task=d['t'],model_sha256=sha,alert_id=int(i),timestamp_ms=int(time.time()*1000),class_id=ci,class_name=(d['cl'][ci] if K>1 else 'attack'),confidence=round(float(p),6),feature_digest_sha256=hashlib.sha256(Z[i].astype(np.float32).tobytes()).hexdigest(),top_k_shap=[dict(feature=d['names'][j],value=round(float(sv[j]),6)) for j in ix])
            m=canon(v); t1=pc(); g=BK[bk][0](m); t2=pc(); nn=os.urandom(12); w=nn+aes.encrypt(nn,struct.pack('>I',len(m))+m+g,b'ids-alert/1'); t3=pc(); q=aes.decrypt(nn,w[12:],b'ids-alert/1'); t4=pc(); a,=struct.unpack('>I',q[:4]); BK[bk][1](q[4:4+a],q[4+a:]); y=json.loads(q[4:4+a]); assert y['schema']=='ids-alert/1' and y['model_sha256']==sha; t5=pc(); return [t1-t0,t2-t1,t3-t2,t4-t3,t5-t4],len(w)
        for nm,PF,SF in(('lgb',LP,LS),('xgb',XP,XS)):
            for bk in R.permutation(list(BK)):
                rows=[]
                for i in S5: t=pc(); p=PF(Z[i:i+1])[0]; a=pc(); sv=np.asarray(SF(c0[i],Z[i:i+1]))[0,:-1]; b=pc(); s,wl=body(i,p if K==1 else p[c0[i]],sv,bk); rows.append([a-t,b-a]+s)
                lp[f'{nm}|{bk}|single']=(np.array(rows)*1e3).tolist(); lp[f'{nm}|{bk}|wire']=wl
                t=pc(); p=PF(Z[S5]); a=pc(); sv=np.zeros((n,Z.shape[1])); 
                for c in u: q=[i for i in S5 if c0[i]==c]; q and sv.__setitem__(q,np.asarray(SF(c,Z[q]))[:,:-1])
                b=pc(); rows=[[ (a-t)/len(S5),(b-a)/len(S5)]+body(i,p[j] if K==1 else p[j][c0[i]],sv[i],bk)[0] for j,i in enumerate(S5)]; lp[f'{nm}|{bk}|batched']=(np.array(rows)*1e3).tolist()
        o['loop']=lp; out['s'][fi[:-4]]=o
    json.dump(out,open(f"tim/{os.environ.get('RXO','ses')}_{sid:02d}.json",'w'))
if __name__=='__main__': main(int(sys.argv[1]))
