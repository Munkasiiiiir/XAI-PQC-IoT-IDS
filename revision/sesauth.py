"""Session-only signing: the node signs the session set-up once and the AES-GCM tag authenticates each alert. Timed next to per-alert signing. usage: sesauth.py SESSION
Set-up message: node id (8) | time in ms (8) | ML-KEM-768 ciphertext (1088) | ML-DSA-44 signature (2420) over version | SHA-256(collector key) | id | time | ciphertext.
Alert message: nonce (12) | AES-256-GCM(length (4) | envelope) | tag (16). The associated data hold the version and the SHA-256 of the set-up message, so an alert is bound to its session."""
import sys,os,json,pickle,time,hashlib,struct
for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[k]='1'
import numpy as np,lightgbm as lgb,xgboost as xgb,pqc
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
pc=time.perf_counter; V=b'ids-session/1'; NODE=b'node0001'
canon=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
kdf=lambda ss,tr:HKDF(algorithm=hashes.SHA256(),length=32,salt=V,info=tr).derive(ss)
def node_open(x,pkh):
    ct,ss=x.encaps(); body=NODE+struct.pack('>Q',int(time.time()*1000))+ct; m=body+x.sign(V+pkh+body); tr=hashlib.sha256(m).digest(); return m,AESGCM(kdf(ss,tr)),V+tr
def coll_open(x,pkh,m):
    body,g=m[:-2420],m[-2420:]; x.verify(V+pkh+body,g); ss=x.decaps(body[16:]); tr=hashlib.sha256(m).digest(); return AESGCM(kdf(ss,tr)),V+tr
def seal(a,ad,m): n=os.urandom(12); return n+a.encrypt(n,struct.pack('>I',len(m))+m,ad)
def unseal(a,ad,w): q=a.decrypt(w[:12],w[12:],ad); n,=struct.unpack('>I',q[:4]); assert n==len(q)-4; return q[4:]
def bad(f):
    try: f()
    except (AssertionError,InvalidTag): return True
    return False
def main(sid,n=100):
    os.sched_setaffinity(0,{max(os.sched_getaffinity(0))}); os.nice(-10); r=np.random.default_rng(sid+9000); x=pqc.Pre(); pkh=hashlib.sha256(b'collector key %d'%sid).digest(); out=dict(session=sid,utc=time.strftime('%FT%TZ',time.gmtime()),s={})
    env=lambda i:dict(schema='ids-alert/1',dataset='ton_iot',seed=42,task='multiclass',model_sha256='ab'*32,alert_id=i,timestamp_ms=int(time.time()*1000),class_id=3,class_name='injection',confidence=.998123,feature_digest_sha256='cd'*32,top_k_shap=[dict(feature=f,value=v) for f,v in [('src_ip_bytes',3.141593),('conn_state',-2.718282),('duration',1.414214),('src_bytes',.577216),('dst_ip_bytes',-.301030)]])
    # fixed test alert, as in pqc.py: [envelope, sign, encrypt, decrypt, verify]
    m,a,ad=node_open(x,pkh); b,bd=coll_open(x,pkh,m); assert ad==bd
    def signed(j):
        t=[pc()]; q=canon(j); t+=[pc()]; g=x.sign(q); t+=[pc()]; nn=os.urandom(12); w=nn+a.encrypt(nn,struct.pack('>I',len(q))+q+g,b'ids-alert/1'); t+=[pc()]; z=b.decrypt(nn,w[12:],b'ids-alert/1'); t+=[pc()]; l,=struct.unpack('>I',z[:4]); x.verify(z[4:4+l],z[4+l:]); t+=[pc()]; return t,w
    def tagged(j):
        t=[pc()]; q=canon(j); t+=[pc()]*2; w=seal(a,ad,q); t+=[pc()]; z=unseal(b,bd,w); t+=[pc()]*2; assert z==q; return t,w
    F=dict(signed=signed,tagged=tagged); fx={k:[] for k in F}; su=[]
    for i in range(n+10):
        t0=pc(); mm,_,_=node_open(x,pkh); t1=pc(); coll_open(x,pkh,mm); t2=pc()
        if i>=10: su.append([(t1-t0)*1e3,(t2-t1)*1e3])
        for k in r.permutation(list(F)):
            t,w=F[k](env(i))
            if i>=10: fx[k].append((np.diff(t)*1e3).tolist()); out[k+'_bytes']=len(w)
    out.update(fixed=fx,setup=su,setup_bytes=len(m))
    # rejection tests: one flipped bit anywhere, another session's key, another collector
    fl=lambda s,i:s[:i]+bytes([s[i]^1])+s[i+1:]; w=tagged(env(1))[1]; m2,a2,ad2=node_open(x,pkh)
    out['reject']=dict(setup=[sum(bad(lambda:coll_open(x,pkh,fl(m,i))) for i in range(len(m))),len(m)],alert=[sum(bad(lambda:unseal(b,bd,fl(w,i))) for i in range(len(w))),len(w)],other_session=bad(lambda:unseal(a2,ad2,w)),other_collector=bad(lambda:coll_open(x,b'\0'*32,m)))
    # whole path with scoring and explanation batched, both options on the same alerts
    for f in r.permutation(sorted(os.listdir('tim/m'))):
        d=pickle.load(open('tim/m/'+f,'rb')); d.pop('prf',None); K=d['K']; Z=d['B'][d['al']]; cls=d['cls']; c0=np.array([0]*len(Z) if K==1 else list(cls)); S=r.choice(len(Z),n,replace=False); sha=hashlib.sha256(d['lgb'].encode()).hexdigest()
        def ld(s): q=xgb.Booster(); q.load_model(bytearray(s)); q.set_param({'nthread':1}); return q
        need=sorted(set(c0[S])); L=lgb.Booster(model_str=d['lgb']); LS={c:lgb.Booster(model_str=d['lgb_sl'][c]) for c in need}; X=ld(d['xgb']); XS={c:ld(d['xgb_sl'][c]) for c in need}
        G={'lgb':(lambda q:L.predict(q,num_threads=1),lambda c,q:LS[c].predict(q,pred_contrib=True,num_threads=1)),'xgb':(lambda q:X.predict(xgb.DMatrix(q,nthread=1)),lambda c,q:XS[c].predict(xgb.DMatrix(q,nthread=1),pred_contribs=True))}
        for k in r.permutation(['lgb','xgb']):
            P,E=G[k]; P(Z[S]); [E(c,Z[S][:2]) for c in need]
            for o in r.permutation(list(F)):
                t=pc(); p=P(Z[S]); u=pc(); sv=np.zeros((len(Z),Z.shape[1]))
                for c in need: q=S[c0[S]==c]; sv[q]=np.asarray(E(c,Z[q]))[:,:-1]
                v=pc(); rows=[]
                for j,i in enumerate(S):
                    y=pc(); ix=np.argsort(-np.abs(sv[i]))[:5]; ci=int(cls[i]); e=dict(schema='ids-alert/1',dataset=d['ds'],seed=42,task=d['t'],model_sha256=sha,alert_id=int(i),timestamp_ms=int(time.time()*1000),class_id=ci,class_name=(d['cl'][ci] if K>1 else 'attack'),confidence=round(float(p[j] if K==1 else p[j][c0[i]]),6),feature_digest_sha256=hashlib.sha256(Z[i].astype(np.float32).tobytes()).hexdigest(),top_k_shap=[dict(feature=d['names'][q],value=round(float(sv[i][q]),6)) for q in ix]); y1=pc(); tt,_=F[o](e); h=np.diff(tt); y2=pc(); rows.append([(u-t)/n,(v-u)/n,y1-y+h[0],*h[1:]])
                out['s'][f'{f[:-4]}|{k}|{o}']=np.round(np.array(rows)*1e3,6).tolist()
    json.dump(out,open(f'tim/sauth_{sid:02d}.json','w')); print('session',sid,out['setup_bytes'],out['signed_bytes'],out['tagged_bytes'],out['reject'],flush=True)
if __name__=='__main__': main(int(sys.argv[1]))
