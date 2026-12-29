"""Batch 2 job runner: Issues 11-16, 18, 24-29, 37, 44. Resumable, one JSON per job in res/."""
import sys,os,json,time,re,pickle,tempfile,traceback
os.environ.setdefault('RXTIER','MIN')
from jobs import *
from jobs import _c
from scipy.stats import spearmanr,rankdata
from scipy.cluster.hierarchy import linkage,fcluster
from scipy.spatial.distance import squareform
from sklearn.metrics import precision_recall_fscore_support,average_precision_score
from sklearn.isotonic import IsotonicRegression
HOST='second host: 2-core Xeon, Linux'
def D0(ds,sd):
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); return X,yb,ym,g,tr,te,encode(X,ym,yb,tr,te)
def nid(D,t): return 0 if t=='binary' else D['cl'].index('normal')
def alerts(m,D,t,sd,n=200,ph=None):
    ph=m.predict(D['B'].to_numpy()) if ph is None else ph; r=np.random.default_rng(sd); a=np.where(ph!=nid(D,t))[0]; return r.choice(a,min(n,len(a)),replace=False)
def nk(D,t): return 1 if t=='binary' else len(D['cl'])
def xcontrib(x,X,K):
    c=np.asarray(x.get_booster().predict(xgb.DMatrix(X),pred_contribs=True)); return c.reshape(len(X),K,-1)[:,:,:-1] if K>1 else c[:,None,:-1]
def top(v,k=5): return np.argsort(-np.abs(v),1,kind='stable')[:,:k]
def jac(a,b): return float(np.mean([len(set(x)&set(y))/len(set(x)|set(y)) for x,y in zip(a,b)]))
def ovl(a,b): return float(np.mean([len(set(x)&set(y))/len(x) for x,y in zip(a,b)]))
def nodes(m,k):
    if k=='lgb': 
        t=m.booster_.trees_to_dataframe if 0 else None; s=m.booster_.model_to_string(); L=[int(v) for v in re.findall(r'^num_leaves=(\d+)$',s,re.M)]; return int(sum(2*l-1 for l in L))
    if k=='rf': return int(sum(e.tree_.node_count for e in m.estimators_))
    return int(sum(len(json.loads(j) and re.findall('"nodeid"',j)) for j in m.get_booster().get_dump(dump_format='json')))
def H_(ds,sd):
    """13: capacity sweep on the frozen configuration."""
    X,yb,ym,g,tr,te,D=D0(ds,sd); o={}; b=json.load(open(f'res/A_{ds}_{sd}.json'))['out']
    for t in TASKS:
        y=D['ab'] if t=='binary' else D['a']
        for k,vals,par in [('lgb',[7,15,31,127,255],'num_leaves'),('rf',[6,8,12],'max_depth'),('xgb',[3,9],'max_depth')]:
            for v in vals:
                if ds=='unsw_nb15' and t=='multi' and k=='xgb' and v==9 and sd!=42: continue
                m=make(k,t,sd,NJ).set_params(**{par:v}); A=D['A'].to_numpy(np.float32) if k=='rf' else D['A'].to_numpy()
                m.fit(A,y,**({'sample_weight':compute_sample_weight('balanced',y)} if k=='xgb' else {})); m._u=np.arange(20)
                s=S(m,D,t); o[f'{t}|{k}|{v}']=dict(macro=s['macro'],nodes=nodes(m,k)); del m
        o[f'{t}|lgb|63']=dict(macro=b[f'{t}|lgb']['macro']); o[f'{t}|rf|None']=dict(macro=b[f'{t}|rf']['macro']); o[f'{t}|xgb|6']=dict(macro=b[f'{t}|xgb']['macro'])
    return o
def K_(ds,sd):
    """12 and 18: grouped 3-fold tuning on a group subsample, then one refit on the full training fold."""
    from sklearn.model_selection import StratifiedGroupKFold
    X,yb,ym,g,tr,te,D=D0(ds,sd); r=np.random.default_rng(sd); gt=g[tr]; u=r.permutation(np.unique(gt)); sz=np.bincount(gt,minlength=g.max()+1)[u]; keep=u[np.cumsum(sz)<=max(40000,sz[0])]; ix=np.where(np.isin(gt,keep))[0]
    miss=[c for c in range(len(D['cl'])) if (D['a'][ix]==c).sum()<30]
    if miss: ix=np.unique(np.r_[ix,*[r.choice(np.where(D['a']==c)[0],min(300,(D['a']==c).sum()),replace=False) for c in miss]])
    cfg={'lgb':[dict(num_leaves=a,n_estimators=b) for a in(15,31,63,127) for b in(200,400)],'rf':[dict(max_depth=a,min_samples_leaf=b,max_features=c) for a in(None,12) for b in(1,5) for c in('sqrt',.3)],
      'xgb':[dict(max_depth=a,n_estimators=b) for a in(3,6,9) for b in(200,400)]+[dict(max_depth=6,n_estimators=100),dict(max_depth=12,n_estimators=200)],
      'mlp':[dict(hidden_layer_sizes=(h,),alpha=a,learning_rate_init=l) for h in(64,128,256) for a,l in((1e-4,1e-3),(1e-3,3e-3))]}
    o={'n_cv_rows':len(ix)}
    def mk(k,t,c):
        if k=='mlp': m=other('mlp',t,sd); m[-1].set_params(**c); return m
        return make(k,t,sd,NJ).set_params(**c)
    def ft(m,k,A,y): 
        u,yy=np.unique(y,return_inverse=True); A=A.astype(np.float32) if k in('rf','mlp') else A
        m.fit(A,yy,**({'sample_weight':compute_sample_weight('balanced',yy)} if k=='xgb' else {})); m._u=u; return m
    A=D['A'].to_numpy(); B=D['B'].to_numpy()
    for t in TASKS:
        y=D['ab'] if t=='binary' else D['a']; yt=D['bb'] if t=='binary' else D['b']; n=2 if t=='binary' else len(D['cl'])
        folds=list(StratifiedGroupKFold(3,shuffle=True,random_state=sd).split(ix,D['a'][ix],gt[ix]))
        for k,cs in cfg.items():
            sc=[]
            for c in cs:
                v=[]
                for a,b in folds:
                    m=ft(mk(k,t,c),k,A[ix[a]],y[ix[a]]); lb=np.unique(y[ix[b]]); v.append(f1_score(y[ix[b]],m._u[m.predict(A[ix[b]]).astype(int)],average='macro',labels=lb,zero_division=0))
                sc.append(float(np.mean(v)))
            j=int(np.argmax(sc)); m=ft(mk(k,t,cs[j]),k,A,y); o[f'{t}|{k}']=dict(cv=[round(s,4) for s in sc],configs=[str(c) for c in cs],best=str(cs[j]),test=float(f1_score(yt,m._u[m.predict(B).astype(int)],average='macro',labels=range(n),zero_division=0)))
            if k=='mlp': m=ft(other('mlp',t,sd),k,A,y); o[f'{t}|mlp']['frozen_test']=float(f1_score(yt,m._u[m.predict(B).astype(int)],average='macro',labels=range(n),zero_division=0)); 
    if ds!='unsw_nb15' or True:
        for t in TASKS: m=other('et',t,sd).fit(A.astype(np.float32),D['ab'] if t=='binary' else D['a']); m._u=np.arange(20); o[f'{t}|et']=S(m,D,t)['macro']
    return o
def shuffle_leaves(b,seed):
    r=np.random.default_rng(seed); s=b.model_to_string(); return lgb.Booster(model_str=re.sub(r'^(leaf_value=)(.+)$',lambda m:m.group(1)+' '.join(r.permutation(m.group(2).split())),s,flags=re.M))
def X_(ds,sd):
    """24 (slice, faithfulness), 25 null band, 26 clusters, 28 interventional, 29 stability/noise."""
    import shap
    X,yb,ym,g,tr,te,D=D0(ds,sd); o={}; al=list(X.columns); B=D['B'].to_numpy(); A=D['A']; r=np.random.default_rng(sd+7)
    rep=np.array([A[f].median() if f in D['num'] else A[f].mode().iloc[0] for f in al])
    cs=A.iloc[r.choice(len(A),min(20000,len(A)),replace=False)]; nz=[j for j,c in enumerate(al) if cs[c].nunique()>1]; R=np.abs(np.nan_to_num(np.corrcoef(rankdata(cs.to_numpy()[:,nz],axis=0).T))); np.fill_diagonal(R,1); L=linkage(squareform(np.clip(1-R,0,None),checks=False),'average')
    for t in TASKS:
        K=nk(D,t); m=F('lgb',t,D,sd); P=m.predict_proba(B); ph=P.argmax(1); a=alerts(m,D,t,sd,ph=ph); Z=B[a]; c=ph[a]; i=np.arange(len(a)); ci=np.zeros(len(a),int) if K==1 else c
        sv=contrib(m,Z,K); loc=sv[i,ci]; gl=np.abs(sv).mean((0,1))
        G=[np.abs((lambda q:q.reshape(len(Z),K,-1)[:,:,:-1])(np.asarray(shuffle_leaves(m.booster_,1000*sd+q).predict(Z,pred_contrib=True)))).mean((0,1)) for q in range(20)]
        ob=[spearmanr(gl,q)[0] for q in G]; pw=[spearmanr(G[u],G[v])[0] for u in range(20) for v in range(u)]
        o[f'{t}|null']=dict(obs=float(np.mean(ob)),null_mean=float(np.mean(pw)),null_p5=float(np.percentile(pw,5)),null_p95=float(np.percentile(pw,95)))
        p0=P[a][i,c]; raw=lambda q:(lambda s:np.c_[-s,s] if K==1 else s)(np.asarray(m.booster_.predict(q,raw_score=True))); r0=raw(Z)[i,c]; T5=top(loc)
        for th in (.7,.5):
            f=fcluster(L,1-th,'distance'); cl=np.arange(len(al))+1000; cl[nz]=f; grp=[np.where(cl==cl[j])[0] for j in range(len(al))]; Q,W=Z.copy(),Z.copy(); sz=[]
            for q in i: s=np.unique(np.concatenate([grp[j] for j in T5[q]])); sz.append(len(s)); Q[q,s]=rep[s]; w=r.choice(len(al),len(s),replace=False); W[q,w]=rep[w]
            o[f'{t}|cluster{th}']=dict(size_mean=float(np.mean(sz)),size_max=int(max(sz)),n_clusters=int(len(np.unique(cl))),drop=float((p0-m.predict_proba(Q)[i,c]).mean()),random=float((p0-m.predict_proba(W)[i,c]).mean()),logit=float((r0-raw(Q)[i,c]).mean()),logit_random=float((r0-raw(W)[i,c]).mean()))
        # noise
        num=[al.index(f) for f in D['num']]; sdv=A.std().to_numpy(); N=Z.copy(); N[:,num]+=r.normal(size=(len(Z),len(num)))*.01*sdv[num]; ln=contrib(m,N,K)[i,ci]; o[f'{t}|noise']=dict(jaccard=jac(T5,top(ln)),flip=float((m.predict(N)!=c).mean()))
        # xgb: slice-equivalent class attribution, faithfulness, agreement
        x=F('xgb',t,D,sd); PX=x.predict_proba(B); px=PX.argmax(1); sx=xcontrib(x,Z,K); o[f'{t}|agree_lgb_xgb']=jac(T5,top(sx[i,ci]))
        ax=alerts(x,D,t,sd,ph=px); ZX=B[ax]; cx=px[ax]; ix=np.zeros(len(ax),int) if K==1 else cx; lx=xcontrib(x,ZX,K)[i[:len(ax)],ix]; j=np.arange(len(ax)); q0=PX[ax][j,cx]
        for nm,s in [('local',top(lx)),('random5',np.array([r.choice(len(al),5,replace=False) for _ in j])),('globalshap',np.tile(np.argsort(-np.abs(xcontrib(x,ZX,K)).mean((0,1)))[:5],(len(j),1)))]:
            q=ZX.copy(); q[j[:,None],s]=rep[s]; q1=x.predict_proba(q); o[f'{t}|xgbfaith|{nm}']=dict(drop=float((q0-q1[j,cx]).mean()),flip=float((q1.argmax(1)!=cx).mean()))
        # interventional, 200 alerts, 100 training rows as background
        if sd==42:
            bg=A.to_numpy()[r.choice(len(A),100,replace=False)]; tt=time.time(); n=200
            e=shap.TreeExplainer(m.booster_,data=bg,feature_perturbation='interventional'); v=np.asarray(e.shap_values(Z[:n],check_additivity=False)); v=v if v.ndim==3 else v[...,None]
            if v.shape[0]!=n: v=np.moveaxis(v,0,-1)
            iv=v[np.arange(n),:,ci[:n] if v.shape[2]>1 else 0]; gi=np.abs(v).mean((0,2)); q={}
            for k in range(1,11):
                w=[len(set(x1)&set(y1))/k for x1,y1 in zip(top(loc[:n],k),top(iv,k))]; bs=[np.mean(r.choice(w,n)) for _ in range(1000)]; q[k]=dict(per_alert=float(np.mean(w)),lo=float(np.percentile(bs,2.5)),hi=float(np.percentile(bs,97.5)),glob=len(set(np.argsort(-gl)[:k])&set(np.argsort(-gi)[:k]))/k)
            o[f'{t}|interv']=dict(n=n,background='100 training rows, uniform without replacement',secs=round(time.time()-tt,1),spearman=float(spearmanr(gl,gi)[0]),k=q)
        del m,x
    return o
def Y_(ds,sd):
    """29: eight model seeds on the seed-42 split; per-alert top-5 Jaccard."""
    X,yb,ym,g,tr,te,D=D0(ds,42); o={}; B=D['B'].to_numpy()
    for t in TASKS:
        K=nk(D,t); T=[]; a=None
        for q in range(8):
            m=F('lgb',t,D,500+q)
            if a is None: ph=m.predict(B); a=alerts(m,D,t,42,ph=ph); Z=B[a]; ci=np.zeros(len(a),int) if K==1 else ph[a]
            T.append(top(contrib(m,Z,K)[np.arange(len(a)),ci])); del m
        v=[jac(T[u],T[w]) for u in range(8) for w in range(u)]; o[t]=dict(mean=float(np.mean(v)),min=min(v),max=max(v))
    return o
def V_(ds,sd):
    """37: thresholds and isotonic calibration on a grouped validation fold."""
    X,yb,ym,g,_=data(ds); tr,te,*_=split(ym,g,sd); gt=pd.factorize(g[tr])[0]; a,v,*_=split(ym.iloc[tr].reset_index(drop=True),gt,sd+1); D=encode(X,ym,yb,tr[a],np.r_[tr[v],te]); n=len(v); o={}
    for k in ['lgb','xgb']:
        m=F(k,'binary',D,sd); p=m.predict_proba(D['B'].to_numpy())[:,1]; pv,pt=p[:n],p[n:]; yv,yt=D['bb'][:n],D['bb'][n:]
        ece=lambda q:float(sum(abs(q[z].mean()-yt[z].mean())*z.mean() for z in [(np.clip((q*10).astype(int),0,9)==j) for j in range(10)] if z.any())); iso=IsotonicRegression(out_of_bounds='clip').fit(pv,yv); o[f'{k}|ece']=[ece(pt),ece(iso.predict(pt))]; o[f'{k}|ap']=float(average_precision_score(yt,pt)); _p,_r,_=__import__('sklearn.metrics',fromlist=['x']).precision_recall_curve(yt,pt); o[f'{k}|pr']=[float(_p[_r>=q].max()) for q in np.linspace(0,1,101)]
        for f in (.001,.01,.05):
            th=np.quantile(pv[yv==0],1-f,method='higher'); tp,fp=float((pt[yt==1]>th).mean()),float((pt[yt==0]>th).mean()); o[f'{k}|fpr{f}']=dict(tpr=tp,fpr=fp,precision={str(q):(q*tp/(q*tp+(1-q)*fp) if tp+fp else None) for q in(.005,.01,.02,.05,.1,.5)},alerts_per_1000={str(q):1000*(q*tp+(1-q)*fp) for q in(.005,.01,.02,.05,.1,.5)})
        h=np.histogram(pt,10,(0,1)); o[f'{k}|reliability']=[(int(z.sum()),float(pt[z].mean()) if z.any() else None,float(yt[z].mean()) if z.any() else None) for z in [(np.clip((pt*10).astype(int),0,9)==j) for j in range(10)]]
    return o
def Q_(ds,sd):
    """15: neighbourhood mixing, precision/recall and merged-class retrain (UNSW-NB15)."""
    X,yb,ym,g,tr,te,D=D0(ds,sd); r=np.random.default_rng(sd); m0,s0=D['A'].mean(),D['A'].std().replace(0,1); Z=((D['A']-m0)/s0).to_numpy(np.float32); nn=NearestNeighbors(n_neighbors=11,n_jobs=NJ).fit(Z); o={'mix':{}}
    for i,c in enumerate(D['cl']):
        w=np.where(D['a']==i)[0]; w=r.choice(w,min(500,len(w)),replace=False); q=nn.kneighbors(Z[w],return_distance=False)[:,1:]; l=D['a'][q]; o['mix'][c]=dict(diff=float((l!=i).mean()),top={D['cl'][k]:round(float((l==k).mean()),3) for k in np.argsort(-np.bincount(l.ravel(),minlength=len(D['cl'])))[:3]})
    p=np.load(f'pred/A_{ds}_{sd}_multi_lgb.npy'); pr,rc,f,_=precision_recall_fscore_support(D['b'],p,labels=range(len(D['cl'])),zero_division=0); o['pr']={c:(round(float(x),4),round(float(y),4)) for c,x,y in zip(D['cl'],pr,rc)}
    M={'analysis','backdoor','dos'}; mp=np.array([D['cl'].index('dos') if c in M else i for i,c in enumerate(D['cl'])]); D['a'],D['b']=mp[D['a']],mp[D['b']]; m=F('lgb','multi',D,sd); q=pred(m,D); lb=np.unique(mp); pc=f1_score(D['b'],q,average=None,labels=lb); o['merged']=dict(macro=float(pc.mean()),merged_f1=float(pc[list(lb).index(D['cl'].index('dos'))]),same_model_other7=float(np.mean([z for z,l in zip(pc,lb) if l!=D['cl'].index('dos')])))
    return o
def T_(ds,sd):
    """44: binary transfer on a coarse shared feature map."""
    def mp(d):
        X=data(d)[0]; z=pd.DataFrame(index=X.index); num=lambda c:pd.to_numeric(X[c],errors='coerce').astype(float)
        if d=='ton_iot': z['dur'],z['sb'],z['db'],z['sp'],z['dp']=num('duration'),num('src_ip_bytes'),num('dst_ip_bytes'),num('src_pkts'),num('dst_pkts'); pr=X['proto'].astype(str).str.lower(); sv=X['service'].astype(str).str.lower()
        elif d=='unsw_nb15': z['dur'],z['sb'],z['db'],z['sp'],z['dp']=num('dur'),num('sbytes'),num('dbytes'),num('spkts'),num('dpkts'); pr=X['proto'].astype(str).str.lower(); sv=X['service'].astype(str).str.lower()
        else:
            z['dur']=np.nan; z['sb']=num('tcp.len')+num('http.content_length').fillna(0)*0; z['db']=np.nan; z['sp']=1.; z['dp']=np.nan
            tcp=(num('tcp.ack').fillna(0)!=0)|(num('tcp.seq').fillna(0)!=0)|(num('tcp.checksum').fillna(0)!=0); ic=num('icmp.checksum').fillna(0)!=0; pr=pd.Series(np.where(tcp,'tcp',np.where(ic,'icmp','udp')),X.index); sv=pd.Series('-',X.index); mq=X['mqtt.protoname'].astype(str); sv[mq.str.contains('MQTT')]='mqtt'; sv[num('dns.qry.name.len').fillna(0)>0]='dns'; sv[~X['http.request.method'].astype(str).isin(['0','0.0','nan','<NA>'])]='http'
        for q in('tcp','udp','icmp'): z['p_'+q]=(pr==q).astype(float)
        for q in('http','dns','mqtt'): z['s_'+q]=sv.str.contains(q).astype(float)
        return z.astype(float),data(d)[1],data(d)[2],data(d)[3]
    E={}; o={}
    for d in DS: E[d]=mp(d)
    r=np.random.default_rng(sd)
    for d in DS:
        z,yb,ym,g=E[d]; tr,te,*_=split(ym,g,sd); med=z.iloc[tr].median().fillna(0)
        for k in['lgb','rf','xgb']:
            m=make(k,'binary',sd,NJ); A=z.iloc[tr]; y=yb[tr]; m.fit((A.fillna(med) if k=='rf' else A).to_numpy(np.float32),y,**({'sample_weight':compute_sample_weight('balanced',y)} if k=='xgb' else {}))
            for e in DS:
                q,w=E[e][0],E[e][1]
                if e==d: q,w=q.iloc[te],w[te]
                p=m.predict((q.fillna(med) if k=='rf' else q).to_numpy(np.float32)); o[f'{d}>{e}|{k}']=[float(f1_score(w,p,average='macro')),float(f1_score(w,p)),float(max(f1_score(w,np.ones(len(w)),average='macro',zero_division=0),f1_score(w,np.zeros(len(w)),average='macro',zero_division=0)))]
    return o
def U_(ds,sd):
    """11: permutation null for the single-feature AUC sentinel (200 permutations)."""
    X,yb,*_=data(ds); Z=[];nm=[]
    for c in X:
        s=X[c]; v=s.astype(float).fillna(s.median() if s.notna().any() else 0) if isnum(s) else pd.Series(pd.factorize(s.fillna('missing').astype(str),sort=True)[0]).astype(float)
        if v.nunique()>1: Z.append(rankdata(v)); nm.append(c)
    Z=np.array(Z); n1=yb.sum(); n0=len(yb)-n1; auc=lambda y:(Z@y-n1*(n1+1)/2)/(n1*n0); a=auc(yb.astype(float)); s=np.maximum(a,1-a); r=np.random.default_rng(0); nu=[]
    for _ in range(200): b=auc(r.permutation(yb).astype(float)); nu.append(float(np.maximum(b,1-b).max()))
    q=np.argsort(-s); return dict(null_p999=float(np.percentile(nu,99.9)),null_max=max(nu),n_features=len(nm),n_above=int((s>np.percentile(nu,99.9)).sum()),top=[(nm[i],round(float(a[i]),4),round(float(s[i]),4)) for i in q[:15]])
S3=[42,123,2024]
J2=[('I',d,s) for d,n in zip(DS,(2,2,1)) for s in S3[:n]]+[('U',d,0) for d in DS]+[('Q','unsw_nb15',s) for s in S3]+[('X',d,42) for d in DS]+[('V',d,s) for s in S3 for d in DS]+[('T','ton_iot',s) for s in S3]+[('H',d,42) for d in DS]+[('Y',d,42) for d in DS]+[('K',d,42) for d in DS]+[('X',d,s) for s in S3[1:] for d in DS]+[('H',d,s) for s in S3[1:] for d in DS]
def work(J,FN):
    for k,ds,sd in J:
        fn=f'res/{k}_{ds}_{sd}.json'; lk=fn+'.lock'
        if os.path.exists(fn): continue
        try: os.close(os.open(lk,os.O_CREAT|os.O_EXCL))
        except FileExistsError: continue
        t=time.time()
        try: out=FN[k](ds,sd)
        except Exception: print('FAIL',k,ds,sd,traceback.format_exc(),flush=True); continue
        json.dump(dict(job=k,dataset=ds,seed=sd,host=HOST,utc=time.strftime('%FT%TZ',time.gmtime()),secs=round(time.time()-t,1),out=out),open(fn+'.tmp','w'),default=float); os.rename(fn+'.tmp',fn); print(k,ds,sd,round(time.time()-t),flush=True)
if __name__=='__main__': work(J2,{k:globals()[k+'_'] for k in 'HKXYVQTUI'})
