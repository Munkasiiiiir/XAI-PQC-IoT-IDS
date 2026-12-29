"""Envelope size and cost against the number of SHAP values carried (k), JSON and CBOR, on the stored seed-42 models. usage: kenv.py SESSION"""
import sys,os,json,pickle,time,hashlib,struct,cbor2,numpy as np,lightgbm as lgb,pqc
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
pc=time.perf_counter; sid=int(sys.argv[1]); os.sched_setaffinity(0,{max(os.sched_getaffinity(0))}); os.nice(-10); r=np.random.default_rng(sid+700); x=pqc.Pre(); aes=AESGCM(os.urandom(32)); canon=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode(); o={}
for f in r.permutation(sorted(os.listdir('tim/m'))):
    d=pickle.load(open('tim/m/'+f,'rb')); K=d['K']; Z=d['B'][d['al']]; cls=d['cls']; c0=[0]*len(Z) if K==1 else list(map(int,cls)); sl={c:lgb.Booster(model_str=d['lgb_sl'][c]) for c in set(c0)}; P=lgb.Booster(model_str=d['lgb']).predict(Z); h=hashlib.sha256(d['lgb'].encode()).digest(); T={k:[] for k in(1,3,5,10)}
    SV=[np.asarray(sl[c0[i]].predict(Z[i:i+1],pred_contrib=True))[0,:-1] for i in range(100)]
    for i in range(100):
        for k in r.permutation(list(T)):
            sv=SV[i]; t0=pc(); ix=np.argsort(-np.abs(sv))[:k]; ci=int(cls[i]); fd=hashlib.sha256(Z[i].astype(np.float32).tobytes()).digest(); p=round(float(P[i] if K==1 else P[i][ci]),6)
            v=dict(schema='ids-alert/1',dataset=d['ds'],seed=42,task=d['t'],model_sha256=h.hex(),alert_id=i,timestamp_ms=int(time.time()*1000),class_id=ci,class_name=(d['cl'][ci] if K>1 else 'attack'),confidence=p,feature_digest_sha256=fd.hex(),top_k_shap=[dict(feature=d['names'][j],value=round(float(sv[j]),6)) for j in ix]); m=canon(v); t1=pc(); g=x.sign(m); t2=pc(); nn=os.urandom(12); w=nn+aes.encrypt(nn,struct.pack('>I',len(m))+m+g,b'ids-alert/1'); q=aes.decrypt(nn,w[12:],b'ids-alert/1'); t3=pc(); a,=struct.unpack('>I',q[:4]); x.verify(q[4:4+a],q[4+a:]); json.loads(q[4:4+a]); t4=pc()
            cb=cbor2.dumps([1,d['ds'],42,d['t'],h,i,v['timestamp_ms'],ci,p,fd,[[int(j),float(np.float32(sv[j]))] for j in ix]],canonical=True); T[k].append([(b-a_)*1e3 for a_,b in zip((t0,t1,t2,t3),(t1,t2,t3,t4))]+[len(m),len(w),len(cb)])
    for k in T: o[f'{f[:-4]}|{k}']=np.median(np.array(T[k]),0).tolist()
json.dump(o,open(f'tim/kenv_{sid:02d}.json','w'))
