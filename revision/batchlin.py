"""Does explanation time grow linearly with batch size? usage: batchlin.py SESSION
same|B : B alerts of one class (the most frequent), one library call, as in tses.py. mixed|B : B alerts drawn at random, one call per class present, as in the alert loop. Five draws per size and session."""
import sys,os,json,pickle,time
for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[k]='1'
import numpy as np,lightgbm as lgb,xgboost as xgb
SZ=(1,2,4,8,16,24,32,64,128,200); pc=time.perf_counter
def main(sid):
    os.sched_setaffinity(0,{max(os.sched_getaffinity(0))}); os.nice(-10); r=np.random.default_rng(sid+8000); out=dict(session=sid,utc=time.strftime('%FT%TZ',time.gmtime()),s={},classes={})
    for f in r.permutation(sorted(os.listdir('tim/m'))):
        d=pickle.load(open('tim/m/'+f,'rb')); d.pop('prf',None); K=d['K']; Z=d['B'][d['al']]; c0=np.array([0]*len(Z) if K==1 else list(d['cls'])); u=sorted(set(c0)); top=max(u,key=lambda c:(c0==c).sum()); one=np.where(c0==top)[0]
        def ld(s): q=xgb.Booster(); q.load_model(bytearray(s)); q.set_param({'nthread':1}); return q
        L={c:lgb.Booster(model_str=d['lgb_sl'][c]) for c in u}; X={c:ld(d['xgb_sl'][c]) for c in u}
        G={'lgb':lambda c,q:L[c].predict(q,pred_contrib=True,num_threads=1),'xgb':lambda c,q:X[c].predict(xgb.DMatrix(q,nthread=1),pred_contribs=True)}
        for k in G: [G[k](c,Z[c0==c][:2]) for c in u]
        J=[(k,m,B) for k in G for m in('same','mixed') for B in SZ for _ in range(5)]
        for j in r.permutation(len(J)):
            k,m,B=J[j]; i=r.choice(one if m=='same' else len(Z),B,replace=True); cs=c0[i]; parts=[(c,Z[i[cs==c]]) for c in sorted(set(cs))]; t=pc()
            for c,q in parts: G[k](c,q)
            out['s'].setdefault(f'{f[:-4]}|{k}|{m}|{B}',[]).append((pc()-t)*1e3); out['classes'].setdefault(f'{f[:-4]}|{k}|{m}|{B}',[]).append(len(parts))
    json.dump(out,open(f'tim/blin_{sid:02d}.json','w')); print('session',sid,flush=True)
if __name__=='__main__': main(int(sys.argv[1]))
