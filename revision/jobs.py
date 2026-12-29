"""Batch 1 job runner (Issues 1-10). usage: jobs.py worker_id n_workers. Resumable; one JSON per job in res/."""
import sys,json,os,pickle,time,platform
from core import *
from models import *
import models
from sklearn.model_selection import train_test_split
from sklearn.neighbors import NearestNeighbors
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
NJ=1
_c={}
def data(ds):
    if ds not in _c: _c.clear(); _c[ds]=pickle.load(open(ds+'.pkl','rb'))
    return _c[ds]
TASKS=['binary','multi']
ART=['tcp.ack','tcp.ack_raw','tcp.seq','tcp.checksum','icmp.checksum','icmp.seq_le','icmp.unused','udp.stream','udp.time_delta','mbtcp.trans_id','mbtcp.unit_id']
CONST=['icmp.unused','mbtcp.trans_id','mbtcp.unit_id']
def F(k,task,D,sd,**kw):
    A=D['A'] if kw.get('cols') is None else D['A'][kw['cols']]; y=D['ab'] if task=='binary' else D['a']
    if kw.get('mask') is not None: A=A.iloc[kw['mask']]; y=y[kw['mask']]
    u,yy=np.unique(y,return_inverse=True); 
    if len(u)<2: return None
    m=make(k,task,sd,NJ); A=A.to_numpy(np.float32) if k=='rf' else A.to_numpy()
    if k=='xgb': m.fit(A,yy,sample_weight=compute_sample_weight('balanced',yy))
    else: m.fit(A,yy)
    m._u=u; return m
def S(m,D,task,cols=None,save=None):
    y=D['bb'] if task=='binary' else D['b']; n=2 if task=='binary' else len(D['cl'])
    p=np.full(len(y),0) if m is None else pred(m,D,cols); pc=f1_score(y,p,average=None,labels=range(n),zero_division=0)
    if save: np.save('pred/'+save+'.npy',p.astype(np.uint8))
    r={'macro':round(float(pc.mean()),5)}
    if task=='binary': r['f1']=round(float(pc[1]),5)
    else: r['pc']=dict(zip(D['cl'],pc.round(4).tolist()))
    return r
def contrib(m,X,K):
    c=np.asarray(m.booster_.predict(X,pred_contrib=True)); 
    return c.reshape(len(X),K,-1)[:,:,:-1] if K>1 else c[:,None,:-1]
def faith(m,D,task,sd,cols=None,n=200):
    cols=cols or list(D['A'].columns); A,B=D['A'][cols],D['B'][cols]; Bn=B.to_numpy(); P=m.predict_proba(Bn); ph=P.argmax(1); nid=0 if task=='binary' else D['cl'].index('normal')
    r=np.random.default_rng(sd); al=np.where(ph!=nid)[0]; al=r.choice(al,min(n,len(al)),replace=False); X=Bn[al]; c=ph[al]; K=1 if task=='binary' else P.shape[1]
    sv=contrib(m,X,K); loc=sv[np.arange(len(X)),0 if K==1 else c]
    rep=np.array([A[f].median() if f in D['num'] else A[f].mode().iloc[0] for f in cols])
    glob=np.argsort(-np.abs(sv).mean((0,1)))[:5]
    gain=np.argsort(-m.booster_.feature_importance('gain'))[:5]
    pi=r.choice(len(Bn),1000,replace=False); yb_=(D['bb'] if task=='binary' else D['b'])[pi]; b0=f1_score(yb_,ph[pi],average='macro'); imp=np.zeros(len(cols))
    for f in range(len(cols)):
        for _ in range(2):
            Z=Bn[pi].copy(); Z[:,f]=r.permutation(Z[:,f]); imp[f]+=b0-f1_score(yb_,m.predict_proba(Z).argmax(1),average='macro')
    perm=np.argsort(-imp)[:5]
    sets=dict(local=np.argsort(-np.abs(loc),1)[:,:5],random5=np.array([r.choice(len(cols),5,replace=False) for _ in X]),gain=np.tile(gain,(len(X),1)),perm=np.tile(perm,(len(X),1)),globalshap=np.tile(glob,(len(X),1)))
    raw=lambda Z:(lambda q:np.c_[-q,q] if K==1 else q)(np.asarray(m.booster_.predict(Z,raw_score=True)))
    i=np.arange(len(X)); p0=P[al][i,c]; r0=raw(X)[i,c]; out={'n':len(X),'global_top5':[cols[j] for j in glob]}
    for q,ix in sets.items():
        Z=X.copy(); Z[i[:,None],ix]=rep[ix]; p1=m.predict_proba(Z); out[q]=dict(drop=float((p0-p1[i,c]).mean()),flip=float((p1.argmax(1)!=c).mean()),logit=float((r0-raw(Z)[i,c]).mean()))
    out['gshap']=dict(zip(cols,np.abs(sv).mean((0,1)).round(6).tolist())); return out
def A_(ds,sd):
    X,yb,ym,g,_=data(ds); tr,te,fr,f=split(ym,g,sd); D=encode(X,ym,yb,tr,te); o={'frac':{k:round(v,4) for k,v in fr.items()},'tefrac':f}
    np.save(f'pred/idx_{ds}_{sd}.npy',te.astype(np.int32))
    for t in TASKS:
        for k in ['lgb','rf','xgb']:
            m=F(k,t,D,sd); o[f'{t}|{k}']=S(m,D,t,save=f'A_{ds}_{sd}_{t}_{k}')
            if k=='lgb': o[f'{t}|faith']=faith(m,D,t,sd); o[f'{t}|gain']=dict(zip(D['A'].columns,m.booster_.feature_importance('gain').round(1).tolist()))
            del m
    return o
def B_(ds,sd):
    X,yb,ym,g,ge=data(ds); o={}
    for nm in ['random','exact']:
        if nm=='random': tr,te=train_test_split(np.arange(len(X)),test_size=.2,stratify=ym,random_state=sd)
        else: tr,te,*_=split(ym,ge,sd)
        D=encode(X,ym,yb,tr,te); o[nm+'|shared_exact']=float(np.isin(ge[te],ge[tr]).mean())
        for t in TASKS:
            for k in ['lgb','rf']: o[f'{nm}|{t}|{k}']=S(F(k,t,D,sd),D,t)
    return o
def C_(ds,sd):
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); D=encode(X,ym,yb,tr,te); m,s=D['A'].mean(),D['A'].std().replace(0,1)
    a=((D['A']-m)/s).to_numpy(np.float32); b=((D['B']-m)/s).to_numpy(np.float32); ua,ia=np.unique(a,axis=0,return_inverse=True); ub=np.unique(b,axis=0)
    dt=NearestNeighbors(n_neighbors=1,n_jobs=NJ).fit(ub).kneighbors(ua)[0].ravel()[ia.ravel()]; o={}
    r=np.random.default_rng(sd)
    for q in [.01,.03,.05,.1,.2]:
        keep=np.where(dt>q)[0]; cnt=np.bincount(D['a'][keep],minlength=len(D['cl'])); ctl=np.concatenate([r.choice(np.where(D['a']==i)[0],n,replace=False) for i,n in enumerate(cnt)])
        o[f'{q}|kept']=len(keep)/len(tr); o[f'{q}|classes_lost']=[c for c,n in zip(D['cl'],cnt) if n==0]
        for t in TASKS:
            for k in ['lgb','rf','xgb']:
                if ds=='unsw_nb15' and t=='multi' and k!='lgb' and q!=.1: continue
                for nm,ix in [('purged',keep),('control',ctl)]: o[f'{q}|{t}|{k}|{nm}']=S(F(k,t,D,sd,mask=ix),D,t)['macro']
    return o
def D_(ds,sd):
    X,yb,ym,g,_=data(ds); tr,te,fr,f=split_r(ym,g,sd); D=encode(X,ym,yb,tr,te); o={'frac':{k:round(v,4) for k,v in fr.items()}}; np.save(f'pred/idxr_{ds}_{sd}.npy',te.astype(np.int32))
    for t in TASKS:
        if ds=='unsw_nb15' and t=='multi' and sd>=120: continue
        for k in ['lgb','rf']: o[f'{t}|{k}']=S(F(k,t,D,sd),D,t,save=f'D_{ds}_{sd}_{t}_{k}')
    return o
def other(k,t,sd):
    n=200 if t=='binary' else 250
    if k=='et': return ExtraTreesClassifier(n_estimators=n,max_depth=12,min_samples_leaf=2,class_weight='balanced_subsample',random_state=sd,n_jobs=NJ)
    if k=='prf': return RandomForestClassifier(n_estimators=n,max_depth=8,min_samples_leaf=5,class_weight='balanced_subsample',random_state=sd,n_jobs=NJ)
    return make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(64,),batch_size=1024,max_iter=200,early_stopping=True,n_iter_no_change=5,validation_fraction=.1,random_state=sd))
def E_(ds,sd):
    X,yb,ym,g,ge=data(ds); n=175341; tr,te=np.arange(n),np.arange(n,len(X)); D=encode(X,ym,yb,tr,te); o={'test_vectors_in_train':float(np.isin(ge[te],ge[tr]).mean()),'ntest':len(te)}
    for t in TASKS:
        for k in ['lgb','xgb','rf','et','prf','mlp']:
            if k in('lgb','xgb','rf'): m=F(k,t,D,sd)
            else: m=other(k,t,sd); m.fit(D['A'].to_numpy(np.float32),D['ab'] if t=='binary' else D['a']); m._u=np.arange(20)
            o[f'{t}|{k}']=S(m,D,t); del m
    return o
def F_(ds,sd):
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); D=encode(X,ym,yb,tr,te); al=list(X.columns); o={}; b=json.load(open(f'res/A_{ds}_{sd}.json'))['out']; r=np.random.default_rng(sd)
    rest=[c for c in al if c not in ART]
    for t in TASKS:
        V={'drop11':ART}
        if sd in SEEDS[:4]:
            gi=b[f'{t}|gain']; V['drop8']=[c for c in ART if c not in CONST]; V['top11other']=sorted(rest,key=lambda c:-gi[c])[:11]; V['random11']=list(r.choice(rest,11,replace=False))
        for nm,dr in V.items():
            cols=[c for c in al if c not in dr]; o[f'{t}|{nm}|dropped']=list(map(str,dr))
            for k in ['lgb','rf']:
                m=F(k,t,D,sd,cols=cols); o[f'{t}|{nm}|{k}']=S(m,D,t,cols)
                if nm=='drop11' and k=='lgb': o[f'{t}|faith']=faith(m,D,t,sd,cols)
    return o
def G_(ds,sd):
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); D=encode(X,ym,yb,tr,te); al=list(X.columns); r=np.random.default_rng(sd); o={}
    sus=['stcpb','dtcpb'] if ds=='unsw_nb15' else ['conn_state','src_ip_bytes','duration']; ps=['proto','service']
    V={'suspects':sus,'random_match':list(r.choice([c for c in al if c not in sus+ps and X[c].nunique()>1],len(sus),replace=False)),'proto_service':ps}
    for t in TASKS:
        for nm,dr in V.items():
            cols=[c for c in al if c not in dr]; o[f'{t}|{nm}|dropped']=list(map(str,dr))
            for k in ['lgb','rf']:
                if ds=='unsw_nb15' and k=='rf' and nm!='proto_service': continue
                o[f'{t}|{nm}|{k}']=S(F(k,t,D,sd,cols=cols),D,t,cols)
    return o
def P_(ds,sd):
    X,yb,ym,g,_=data(ds); raw=pd.read_csv(ROOT+'/datasets/ToN_IoT/train_test_network.csv',low_memory=False).drop_duplicates().reset_index(drop=True); pt=raw['dst_port'].astype(str)
    top=pt.value_counts().index[:20]; y=pt.where(pt.isin(top),'other'); tr,te,*_=split(ym,g,sd); D=encode(X,ym,yb,tr,te); u,c=np.unique(y,return_inverse=True)
    m=lgb.LGBMClassifier(n_estimators=100,random_state=sd,n_jobs=NJ,**{**models.C,'class_weight':None}); m.fit(D['A'].to_numpy(),c[tr]); p=m.predict(D['B'].to_numpy()); mj=np.bincount(c[tr]).argmax()
    return dict(acc=float((p==c[te]).mean()),macro=float(f1_score(c[te],p,average='macro',zero_division=0)),maj_acc=float((c[te]==mj).mean()),maj_macro=float(f1_score(c[te],np.full(len(te),mj),average='macro',zero_division=0)),classes=len(u))
def I_(ds,sd):
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); D=encode(X,ym,yb,tr,te); cat=D['cat']; al=list(X.columns); b=json.load(open(f'res/A_{ds}_{sd}.json'))['out']; o={'cat':cat}
    if not cat: return o
    ci=[al.index(c) for c in cat]; A,B=D['A'].to_numpy(),D['B'].to_numpy()
    oh=OneHotEncoder(handle_unknown='ignore',sparse_output=False,dtype=np.float32,min_frequency=20).fit(D['A'][cat]); f=lambda Q:np.c_[Q[D['num']].to_numpy(np.float32),oh.transform(Q[cat])]; OA,OB=f(D['A']),f(D['B'])
    Ac,Bc=D['A'].copy(),D['B'].copy()
    for c in cat: L=np.sort(Ac[c].unique()).astype(int); Ac[c]=pd.Categorical(Ac[c].astype(int),L); Bc[c]=pd.Categorical(Bc[c].astype(int),L)
    for t in TASKS:
        y=D['ab'] if t=='binary' else D['a']; yt=D['bb'] if t=='binary' else D['b']; sc=lambda p:round(float(f1_score(yt,p,average='macro',labels=range(2 if t=='binary' else len(D['cl'])),zero_division=0)),5)
        m=make('lgb',t,sd,NJ); m.fit(A,y,categorical_feature=ci); o[f'{t}|lgb_native']=sc(m.predict(B)); m._u=None
        ph=m.predict(B); nid=0 if t=='binary' else D['cl'].index('normal'); r=np.random.default_rng(sd); a=np.where(ph!=nid)[0]; a=r.choice(a,200,replace=False); K=1 if t=='binary' else len(D['cl'])
        o[f'{t}|lgb_native_gshap']=dict(zip(al,np.abs(contrib(m,B[a],K)).mean((0,1)).round(6).tolist()))
        x=xgb.XGBClassifier(**{**make('xgb',t,sd,NJ).get_params(),'enable_categorical':True}); x.fit(Ac,y,sample_weight=compute_sample_weight('balanced',y)); o[f'{t}|xgb_native']=sc(x.predict(Bc)); del x
        w=make('rf',t,sd,NJ).fit(OA,y); o[f'{t}|rf_onehot']=sc(w.predict(OB)); del w
        for nm,a1,b1 in [('mlp_ordinal',A.astype(np.float32),B.astype(np.float32)),('mlp_onehot',OA,OB)]: q=other('mlp',t,sd).fit(a1,y); o[f'{t}|{nm}']=sc(q.predict(b1))
    return o
DS=['ton_iot','edge_iiot','unsw_nb15']
MIN=dict(C=(4,2,1),B=(3,2,2),E=(0,0,2),G=(3,0,2),P=(3,0,0),I=(2,2,1),D=(10,6,3),F=(0,8,0))
FULL=dict(C=(8,8,8),B=(8,8,8),E=(0,0,8),G=(8,0,8),P=(8,0,0),I=(8,8,8),D=(20,20,20),F=(0,8,0))
def tier(q):
    o=[]
    for i in range(20):
        for k in 'FCBEGPID':
            for ds,n in zip(DS,q[k]):
                if i<n: o.append((k,ds,100+i if k=='D' else SEEDS[i]))
    return o
J=[('A',ds,s) for s in SEEDS for ds in DS]+tier(MIN); 
if os.environ.get('RXTIER')!='MIN': J+=[x for x in tier(FULL) if x not in J]
if __name__=='__main__':
    FN={k:globals()[k+'_'] for k in 'ABCDEFGPI'}
    for k,ds,sd in J:
        fn=f'res/{k}_{ds}_{sd}.json'; lk=fn+'.lock'
        if os.path.exists(fn): continue
        if k in 'FI':
            while not os.path.exists(f'res/A_{ds}_{sd}.json'): time.sleep(5)
        try: os.close(os.open(lk,os.O_CREAT|os.O_EXCL))
        except FileExistsError: continue
        t=time.time()
        try: out=FN[k](ds,sd)
        except Exception as e:
            import traceback; print('FAIL',k,ds,sd,traceback.format_exc(),flush=True); continue
        json.dump(dict(job=k,dataset=ds,seed=sd,host='second host: 2-core Xeon, Linux',utc=time.strftime('%FT%TZ',time.gmtime()),secs=round(time.time()-t,1),versions=dict(python=platform.python_version(),lightgbm=lgb.__version__,xgboost=xgb.__version__,numpy=np.__version__),out=out),open(fn+'.tmp','w')); os.rename(fn+'.tmp',fn); print(k,ds,sd,round(time.time()-t),flush=True)
