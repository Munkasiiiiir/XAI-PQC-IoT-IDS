"""Batch 4 (second issue list). usage: jobs4.py KINDS e.g. O or K or NR. Resumable, one JSON per job in res/.
O = detection after removing the features that best predict the dropped ToN-IoT destination port. K = tuning on all eight seeds.
N = XGBoost depth 9 on UNSW-NB15. R = missing near-duplicate runs: five control subsets everywhere, and forest and XGBoost on UNSW-NB15 at every radius."""
import os,sys
os.environ['RXTIER']='FULL'
from jobs2 import *
import jobs
def O_(ds,sd,k=5):
    X,yb,ym,g,tr,te,D=D0(ds,sd); raw=pd.read_csv(ROOT+'/datasets/ToN_IoT/train_test_network.csv',low_memory=False).drop_duplicates().reset_index(drop=True); pt=raw['dst_port'].astype(str)
    top20=pt.value_counts().index[:20]; u,c=np.unique(pt.where(pt.isin(top20),'other'),return_inverse=True); al=list(X.columns); r=np.random.default_rng(sd)
    def probe(cols):
        m=lgb.LGBMClassifier(n_estimators=100,random_state=sd,n_jobs=NJ,**{**jobs.models.C,'class_weight':None}); m.fit(D['A'][cols].to_numpy(),c[tr]); p=m.predict(D['B'][cols].to_numpy()); return m,dict(acc=float((p==c[te]).mean()),macro=float(f1_score(c[te],p,average='macro',zero_division=0)))
    m,o0=probe(al); gi=dict(zip(al,m.booster_.feature_importance('gain').tolist())); strong=sorted(al,key=lambda q:-gi[q])[:k]; rest=[q for q in al if q not in strong and X[q].nunique()>1]; rnd=list(map(str,r.choice(rest,k,replace=False)))
    o=dict(gain=gi,probe=o0,strong=strong,random=rnd)
    for nm,dr in(('strong',strong),('random',rnd)):
        cols=[q for q in al if q not in dr]; o[f'probe_{nm}']=probe(cols)[1]
        for t in TASKS:
            for q in('lgb','rf','xgb'): o[f'{t}|{nm}|{q}']=S(F(q,t,D,sd,cols=cols),D,t,cols)
    return o
def N_(ds,sd):
    """XGBoost depth 9 on UNSW-NB15 multi-class, the seeds missing from H."""
    X,yb,ym,g,tr,te,D=D0(ds,sd); m=make('xgb','multi',sd,NJ).set_params(max_depth=9); m.fit(D['A'].to_numpy(),D['a'],sample_weight=compute_sample_weight('balanced',D['a'])); m._u=np.arange(20); return {'multi|xgb|9':dict(macro=S(m,D,'multi')['macro'],nodes=nodes(m,'xgb'))}
RAD=[.01,.03,.05,.1,.2]
def _near(ds,sd):
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); D=encode(X,ym,yb,tr,te); f=f'tim/dt_{ds}_{sd}.npy'
    if not os.path.exists(f):
        m,s=D['A'].mean(),D['A'].std().replace(0,1); a=((D['A']-m)/s).to_numpy(np.float32); b=((D['B']-m)/s).to_numpy(np.float32); ua,ia=np.unique(a,axis=0,return_inverse=True)
        d=NearestNeighbors(n_neighbors=1,n_jobs=1).fit(np.unique(b,axis=0)).kneighbors(ua)[0].ravel()[ia.ravel()]; np.save(f'{f}.{os.getpid()}.npy',d); os.replace(f'{f}.{os.getpid()}.npy',f)
    return D,np.load(f)
def R0_(ds,sd):
    """Forest and XGBoost on UNSW-NB15 multi-class at the four radii C_ skipped: purged, and the same first control subset as C_."""
    D,dt=_near(ds,sd); r=np.random.default_rng(sd); o={}
    for q in RAD:
        keep=np.where(dt>q)[0]; cnt=np.bincount(D['a'][keep],minlength=len(D['cl'])); ctl=np.concatenate([r.choice(np.where(D['a']==i)[0],n,replace=False) for i,n in enumerate(cnt)]); o[f'{q}|kept']=len(keep)/len(dt)
        if q==.1: continue
        for k in('rf','xgb'):
            for nm,ix in(('purged',keep),('control',ctl)): o[f'{q}|multi|{k}|{nm}']=S(F(k,'multi',D,sd,mask=ix),D,'multi')['macro']
    return o
def _ctl(ds,sd,j):
    """control subset j (1 to 4) at every radius where it is missing."""
    D,dt=_near(ds,sd); o={}
    for q in(RAD if ds=='unsw_nb15' else [x for x in RAD if x!=.1]):
        cnt=np.bincount(D['a'][dt>q],minlength=len(D['cl'])); r=np.random.default_rng([sd,j,int(q*1000)]); ix=np.concatenate([r.choice(np.where(D['a']==i)[0],n,replace=False) for i,n in enumerate(cnt)])
        for t in TASKS:
            for k in('lgb','rf','xgb'): o[f'{q}|{t}|{k}|control{j}']=S(F(k,t,D,sd,mask=ix),D,t)['macro']
    return o
R1_=lambda ds,sd:_ctl(ds,sd,1)
R2_=lambda ds,sd:_ctl(ds,sd,2)
R3_=lambda ds,sd:_ctl(ds,sd,3)
R4_=lambda ds,sd:_ctl(ds,sd,4)
def M_(ds,sd,step=.01,reps=5):
    """Perturbation on the rank scale: every numeric feature moves one percentile of its training distribution up or down (random sign). Ties are broken by a uniform draw inside the tied block, so a value that fills many percentiles usually stays put. Also half and five percentiles, and the old noise (1% of SD) for comparison."""
    X,yb,ym,g,tr,te,D=D0(ds,sd); A=D['A'].to_numpy(); B=D['B'].to_numpy(); al=list(X.columns); num=[al.index(f) for f in D['num']]; Fs=np.sort(A[:,num],0); n=len(Fs); r=np.random.default_rng(sd+99); o={}; sdv=A.std(0)
    def shift(Z,st):
        N=Z.copy()
        for j,c in enumerate(num):
            lo=np.searchsorted(Fs[:,j],Z[:,c],'left'); hi=np.searchsorted(Fs[:,j],Z[:,c],'right'); u=lo+r.random(len(Z))*(hi-lo); v=u+r.choice([-1,1],len(Z))*st*n; N[:,c]=Fs[np.clip(v,0,n-1).astype(int),j]
        return N
    for t in TASKS:
        K=nk(D,t); m=F('lgb',t,D,sd); ph=m.predict(B); a=alerts(m,D,t,sd,ph=ph); Z=B[a]; c=ph[a]; i=np.arange(len(a)); ci=np.zeros(len(a),int) if K==1 else c; T5=top(contrib(m,Z,K)[i,ci])
        for nm,f in[(str(st),lambda st=st:shift(Z,st)) for st in(.005,step,.05)]+[('sd1',lambda:np.c_[[Z[:,q]+(r.normal(size=len(Z))*.01*sdv[q] if q in num else 0) for q in range(Z.shape[1])]].T)]:
            v=[]
            for _ in range(reps): N=f(); q=m.predict(N); v.append((float((q!=c).mean()),jac(T5,top(contrib(m,N,K)[i,ci])),float(((q!=c)&(q==nid(D,t))).mean()),float((N!=Z).sum(1).mean())))
            o[f'{t}|{nm}']=dict(zip(('flip','jaccard','to_normal','changed'),map(float,np.mean(v,0))))
        del m
    return o
def T8_(ds,sd):
    """Repeat of the A_ detection fits, compared with the stored predictions of the first run."""
    X,yb,ym,g,tr,te,D=D0(ds,sd); b=json.load(open(f'res/A_{ds}_{sd}.json'))['out']; o={'same_test_rows':bool((np.load(f'pred/idx_{ds}_{sd}.npy')==te).all())}
    for t in TASKS:
        for k in('lgb','rf','xgb'): m=F(k,t,D,sd); p=pred(m,D); q=np.load(f'pred/A_{ds}_{sd}_{t}_{k}.npy'); s=S(m,D,t); o[f'{t}|{k}']=dict(macro=s['macro'],first=b[f'{t}|{k}']['macro'],rows_differ=int((p!=q).sum()),n=len(p)); del m
    return o
T9_=T8_
if __name__=='__main__':
    FN={k[:-1]:v for k,v in globals().items() if re.fullmatch(r'[A-Z]\d?_',k)}
    Q=dict(M=[('M',d,s) for s in SEEDS for d in DS],T8=[(k,'ton_iot',42) for k in('T8','T9')],O=[('O','ton_iot',s) for s in SEEDS],K=[('K',d,s) for s in SEEDS for d in('unsw_nb15','edge_iiot','ton_iot')],N=[('N','unsw_nb15',s) for s in SEEDS[1:]],R=[('R0','unsw_nb15',s) for s in SEEDS]+[(f'R{j}',d,s) for j in(1,2,3,4) for s in SEEDS for d in('edge_iiot','unsw_nb15')])
    for k in sys.argv[1:]: work(Q[k],FN)
    print('DONE4',sys.argv[1:],flush=True)
