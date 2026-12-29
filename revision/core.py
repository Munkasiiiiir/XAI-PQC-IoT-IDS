"""Shared loader, coarse key and splits for the batch-1 checks."""
import sys, os, numpy as np, pandas as pd
ROOT=os.environ.get('RXIDS_ROOT',os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,ROOT+'/src')
from adapters import get_adapter
from sklearn.preprocessing import OrdinalEncoder, LabelEncoder
SEEDS=[42,123,2024,7,13,19,2025,2026]
isnum=pd.api.types.is_numeric_dtype
def frame(ds):
    a=get_adapter(ds)
    df=a.build_frame(); yb=df.pop('_y_bin').astype(int).to_numpy(); ym=df.pop('_y_multi').astype(str).reset_index(drop=True); X=df.reset_index(drop=True)
    for c in X.columns:
        if X[c].dtype==bool: X[c]=X[c].astype(int)
        elif not isnum(X[c]):
            conv=pd.to_numeric(X[c],errors='coerce'); nn=int(X[c].notna().sum())
            if nn and int(conv.notna().sum())>=.9*nn: X[c]=conv
    return X,yb,ym
def key(X,coarse=True,bins=20):
    K={}
    for c in X.columns:
        s=X[c]
        if isnum(s):
            s=s.astype(float)
            if coarse:
                m=s.median(); s=s.fillna(0. if pd.isna(m) else m)
                K[c]=s.round(10) if X[c].nunique(dropna=True)<=32 else pd.qcut(s,bins,labels=False,duplicates='drop')
            else: K[c]=s.round(10).fillna(-9.87654321e300)
        else: K[c]=s.where(s.notna(),'\x00NA').astype(str)
    return pd.factorize(pd.util.hash_pandas_object(pd.DataFrame(K),index=False))[0]
def split(ym,g,seed,variant='delta',n=5,order='sized',folds=False):
    y,cl=pd.factorize(ym); C=len(cl); G=g.max()+1
    M=np.zeros((G,C)); np.add.at(M,(g,y),1); tot=M.sum(0); w=1/tot**2; t=tot/n
    p=np.random.default_rng(seed).permutation(G); o=p[np.argsort(-M.sum(1)[p],kind='stable')]
    F=np.zeros((n,C)); a=np.zeros(G,int); base=(w*(F-t)**2).sum(1)
    for i in o:
        new=(w*(F+M[i]-t)**2).sum(1); f=int(np.argmin(new-base if variant=='delta' else new)); F[f]+=M[i]; base[f]=new[f]; a[i]=f
    fr=F.sum(1)/len(y); dev=np.abs(F/tot-1/n).max(1); ok=[f for f in range(n) if .15<=fr[f]<=.25] or list(range(n))
    T=min(ok,key=lambda f:(round(dev[f],3),abs(fr[f]-.2))); te=a[g]==T
    if folds: return a,T
    return np.where(~te)[0],np.where(te)[0],dict(zip(cl,(F[T]/tot))),fr[T]
def encode(X,ym,yb,tr,te):
    A,B=X.iloc[tr].copy(),X.iloc[te].copy(); num=[c for c in X if isnum(X[c])]; cat=[c for c in X if c not in num]
    med=A[num].median().fillna(0); A[num]=A[num].fillna(med); B[num]=B[num].fillna(med)
    if cat:
        for c in cat: A[c]=A[c].where(A[c].notna(),'missing').astype(str); B[c]=B[c].where(B[c].notna(),'missing').astype(str)
        e=OrdinalEncoder(handle_unknown='use_encoded_value',unknown_value=-1); A[cat]=e.fit_transform(A[cat]); B[cat]=e.transform(B[cat])
    le=LabelEncoder().fit(ym.iloc[tr])
    return dict(A=A.astype(float),B=B.astype(float),a=le.transform(ym.iloc[tr]),b=le.transform(ym.iloc[te]),ab=yb[tr],bb=yb[te],cl=list(le.classes_),cat=cat,num=num)
def split_r(ym,g,seed,sig=.5,n=5):
    """Same Section 4.2 target rule, but group order is jittered (log-normal) and ties broken at random."""
    y,cl=pd.factorize(ym); C=len(cl); G=g.max()+1; M=np.zeros((G,C)); np.add.at(M,(g,y),1); tot=M.sum(0); w=1/tot**2; t=tot/n
    r=np.random.default_rng(seed); o=np.argsort(-M.sum(1)*np.exp(r.normal(0,sig,G)))
    F=np.zeros((n,C)); a=np.zeros(G,int); base=(w*(F-t)**2).sum(1)
    for i in o:
        new=(w*(F+M[i]-t)**2).sum(1); f=int(np.argmin(new-base+1e-9*r.random(n))); F[f]+=M[i]; base[f]=new[f]; a[i]=f
    fr=F.sum(1)/len(y); dev=np.abs(F/tot-1/n).max(1); ok=[f for f in range(n) if .15<=fr[f]<=.25] or list(range(n))
    T=min(ok,key=lambda f:(round(dev[f],3),abs(fr[f]-.2))); te=a[g]==T
    return np.where(~te)[0],np.where(te)[0],dict(zip(cl,F[T]/tot)),fr[T]
