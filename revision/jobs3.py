"""Batch 3: Z = fixed-configuration baselines (18), sizes in three metrics (16), label-permutation check (25), complexity records (23); plus the remaining seeds of batch 1 (items 1-3, 5, 9, 10) and K (12). Resumable."""
import os,sys
os.environ['RXTIER']='FULL'
from jobs2 import *
import jobs,joblib,gzip,io,fcntl
def comp(m,k):
    """compact bytes: per-tree arrays (feature int16, threshold f4, children i4, leaf values f4; leaf class vectors for forests), gzip-9."""
    b=io.BytesIO(); w=lambda a,t:b.write(np.asarray(a).astype(t).tobytes())
    if k in('rf','et','prf'):
        for e in m.estimators_:
            t=e.tree_; lf=t.children_left<0; v=t.value[:,0,:]; v=v/v.sum(1,keepdims=True); w(t.feature,'i2'); w(t.threshold[~lf],'f4'); w(t.children_left,'i4'); w(t.children_right,'i4'); w(v[lf][:,1:],'f4')
    elif k=='lgb':
        for ln in m.booster_.model_to_string().splitlines():
            a,_,q=ln.partition('=')
            if a in('split_feature','threshold','left_child','right_child','leaf_value') and q: w([float(z) for z in q.split()],dict(split_feature='i2',threshold='f4',leaf_value='f4').get(a,'i4'))
    else:
        for t in json.loads(m.get_booster().save_raw('json'))['learner']['gradient_booster']['model']['trees']: w(t['split_indices'],'i2'); w(t['split_conditions'],'f4'); w(t['left_children'],'i4'); w(t['right_children'],'i4')
    return len(gzip.compress(b.getvalue(),9))
def shape(m,k):
    if k=='lgb':
        ls=m.booster_.model_to_string(); L=[];Dp=[]
        lc=[[int(z) for z in q.split()] for q in re.findall(r'^left_child=(.*)$',ls,re.M)]; rc=[[int(z) for z in q.split()] for q in re.findall(r'^right_child=(.*)$',ls,re.M)]
        for l,rr in zip(lc,rc):
            st=[(0,1)] if l else []; n=0
            while st:
                i,h=st.pop()
                for c in(l[i],rr[i]):
                    if c<0: n+=1; Dp.append(h)
                    else: st.append((c,h+1))
            L.append(max(n,1))
        return dict(T=len(L),L=float(np.mean(L)),D=float(np.mean(Dp)),nodes=int(sum(2*l-1 for l in L)))
    if k=='xgb':
        T=json.loads(m.get_booster().save_raw('json'))['learner']['gradient_booster']['model']['trees']; n=[len(t['left_children']) for t in T]; return dict(T=len(T),L=float(np.mean([(q+1)/2 for q in n])),nodes=int(sum(n)))
    return dict(T=len(m.estimators_),L=float(np.mean([e.get_n_leaves() for e in m.estimators_])),D=float(np.mean([e.get_depth() for e in m.estimators_])),nodes=int(sum(e.tree_.node_count for e in m.estimators_)))
def jb(m):
    f=f'/tmp/jb_{os.getpid()}'; joblib.dump(m,f); s=os.path.getsize(f); os.remove(f); return s
def Z_(ds,sd):
    X,yb,ym,g,tr,te,D=D0(ds,sd); o={}; b=json.load(open(f'res/A_{ds}_{sd}.json'))['out']; A=D['A'].to_numpy(); B=D['B'].to_numpy(); r=np.random.default_rng(sd)
    for t in TASKS:
        y=D['ab'] if t=='binary' else D['a']; K=nk(D,t)
        for k in('et','prf','mlp'):
            m=other(k,t,sd).fit(A.astype(np.float32),y); m._u=np.arange(20); o[f'{t}|{k}']=S(m,D,t)
            if sd==42: o[f'{t}|size|{k}']=dict(joblib=jb(m)) if k=='mlp' else dict(joblib=jb(m),compact=comp(m,k),**shape(m,k))
        m=F('lgb',t,D,sd); o[f'{t}|shape|lgb']=shape(m,'lgb'); os.makedirs('tim/s',exist_ok=True); gzip.open(f'tim/s/{ds}_{t}_{sd}.txt.gz','wt',3).write(m.booster_.model_to_string())
        a=alerts(m,D,t,sd); np.save(f'tim/s/{ds}_{t}_{sd}.npy',B[a])
        q=lgb.LGBMClassifier(**{**m.get_params()}).fit(A,r.permutation(y)); gs=np.abs(contrib(q,B[a],K)).mean((0,1)); o[f'{t}|datarand_rho']=float(spearmanr(list(b[f'{t}|faith']['gshap'].values()),gs)[0]); del q
        if sd==42:
            o[f'{t}|size|lgb']=dict(joblib=jb(m),compact=comp(m,'lgb'),**shape(m,'lgb')); del m
            for k in('xgb','rf'): m=F(k,t,D,sd); o[f'{t}|size|{k}']=dict(joblib=jb(m),compact=comp(m,k),**shape(m,k)); del m
    return o
def W_(ds,sd):
    """Issue 1.3: four more random-subset controls (C_ holds the first), all radii on ToN-IoT and r = 0.1 on Edge-IIoTset."""
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); D=encode(X,ym,yb,tr,te); m,s=D['A'].mean(),D['A'].std().replace(0,1)
    a=((D['A']-m)/s).to_numpy(np.float32); b=((D['B']-m)/s).to_numpy(np.float32); ua,ia=np.unique(a,axis=0,return_inverse=True)
    dt=NearestNeighbors(n_neighbors=1,n_jobs=1).fit(np.unique(b,axis=0)).kneighbors(ua)[0].ravel()[ia.ravel()]; o={}
    for q in ([.01,.03,.05,.1,.2] if ds=='ton_iot' else [.1]):
        cnt=np.bincount(D['a'][dt>q],minlength=len(D['cl']))
        for j in range(1,5):
            r=np.random.default_rng([sd,j,int(q*1000)]); ix=np.concatenate([r.choice(np.where(D['a']==i)[0],n,replace=False) for i,n in enumerate(cnt)])
            for t in TASKS:
                for k in('lgb','rf','xgb'): o[f'{q}|{t}|{k}|control{j}']=S(F(k,t,D,sd,mask=ix),D,t)['macro']
    return o
if __name__=='__main__':
    FN={k:globals()[k+'_'] for k in 'ABCDEFGPIKZVTXHW'}
    rest=[j for j in jobs.J if not os.path.exists('res/%s_%s_%s.json'%j)]
    pr=lambda j:({'P':0,'E':1,'G':2,'B':3,'D':4,'I':5}.get(j[0],6 if j[1]=='ton_iot' else 8 if j[1]=='edge_iiot' else 9))
    Q=[('Z',d,s) for s in SEEDS for d in DS]+[('C','ton_iot',s) for s in SEEDS]+sorted(rest,key=pr); Q=list(dict.fromkeys(Q)); i=Q.index(('Z','ton_iot',2025)); K=[('K',d,s) for s in(123,2024) for d in DS]; Q=[q for q in Q if q[0]!='C' or q[1]=='ton_iot']+[(k,d,s) for k in 'V' for s in SEEDS for d in DS]+[('T','ton_iot',s) for s in SEEDS]+K+[('X',d,s) for s in SEEDS for d in DS]+[q for q in Q if q[0]=='C' and q[1]!='ton_iot']+[('H',d,s) for s in SEEDS for d in DS]+[('W',d,s) for s in SEEDS for d in('ton_iot','edge_iiot')]
    while True:
        left=[q for q in Q if not os.path.exists('res/%s_%s_%s.json.lock'%q) and not os.path.exists('res/%s_%s_%s.json'%q)]
        if not left: break
        big=open('/tmp/unsw.lock','w')
        try: fcntl.flock(big,fcntl.LOCK_EX|fcntl.LOCK_NB); ok=True
        except OSError: ok=False
        q=next((q for q in left if ok or q[1]!='unsw_nb15'),None)
        if q is None: time.sleep(20); big.close(); continue
        if q[1]!='unsw_nb15': big.close()
        work([q],FN)
        if not big.closed: big.close()
    print('DONE3',flush=True)
