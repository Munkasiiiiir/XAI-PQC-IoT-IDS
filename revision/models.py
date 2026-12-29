import numpy as np, lightgbm as lgb, xgboost as xgb, time
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.utils.class_weight import compute_sample_weight
C=dict(learning_rate=.05,num_leaves=63,subsample=.8,colsample_bytree=.8,class_weight='balanced',deterministic=True,force_row_wise=True,verbosity=-1)
def make(k,task,sd,nj=2):
    b=task=='binary'
    if k=='lgb': return lgb.LGBMClassifier(n_estimators=300 if b else 400,random_state=sd,n_jobs=nj,**C)
    if k=='rf': return RandomForestClassifier(n_estimators=200 if b else 250,class_weight='balanced_subsample',random_state=sd,n_jobs=nj)
    if k=='xgb': return xgb.XGBClassifier(n_estimators=300 if b else 400,max_depth=6,learning_rate=.05,subsample=.8,colsample_bytree=.8,tree_method='hist',n_jobs=nj,random_state=sd,verbosity=0)
def fit(k,task,D,sd,mask=None,cols=None,A=None,B=None):
    A=D['A']; y=D['ab'] if task=='binary' else D['a']
    if mask is not None: A=A.iloc[mask]; y=y[mask]
    if cols is not None: A=A[cols]
    A=A.to_numpy(np.float32) if k=='rf' else A.to_numpy()
    t=time.time(); u,yy=np.unique(y,return_inverse=True); m=make(k,task,sd)
    if k=='xgb': m.fit(A,yy,sample_weight=compute_sample_weight('balanced',yy))
    else: m.fit(A,yy)
    m._u=u; return m,time.time()-t
def pred(m,D,cols=None):
    B=D['B'] if cols is None else D['B'][cols]; return m._u[np.asarray(m.predict(B.to_numpy())).astype(int)]
def score(m,D,task,cols=None,full=False):
    y=D['bb'] if task=='binary' else D['b']; p=pred(m,D,cols); n=2 if task=='binary' else len(D['cl'])
    pc=f1_score(y,p,average=None,labels=range(n),zero_division=0); return (float(pc.mean()),pc,p) if full else float(pc.mean())
