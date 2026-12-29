from core import *
import pickle,json
from jobs import ART,CONST
from sklearn.metrics import roc_auc_score,f1_score
out={}
# 5
X,yb,ym,g,_=pickle.load(open('unsw_nb15.pkl','rb')); n=175341
h=pd.util.hash_pandas_object(X.astype(str),index=False); d=pd.DataFrame({'h':h,'b':yb,'m':ym}); q=d.groupby('h').agg(n=('b','size'),nb=('b','nunique'),nm=('m','nunique'))
out['5']=dict(rows=len(X),distinct=len(q),extra_dup_rows=int(len(X)-len(q)),rows_in_dup_groups=int(q.n[q.n>1].sum()),conflict_bin_groups=int((q.nb>1).sum()),conflict_bin_rows=int(q.n[q.nb>1].sum()),conflict_multi_groups=int((q.nm>1).sum()),conflict_multi_rows=int(q.n[q.nm>1].sum()),
 test_rows_seen_in_train=float(h[n:].isin(set(h[:n])).mean()),dup_train=int(n-h[:n].nunique()),dup_test=int(len(X)-n-h[n:].nunique()),attack_train=float(yb[:n].mean()),attack_test=float(yb[n:].mean()))
print(out['5'],flush=True)
# 6
X,yb,ym,g,_=pickle.load(open('edge_iiot.pkl','rb')); Xa=X[[c for c in X if c not in ART]]; ga=key(Xa); s=np.bincount(ga); r=[]
print('constant fields',[c for c in X if X[c].nunique(dropna=False)==1]); print('groups full',g.max()+1,'free',len(s),'top5',np.sort(s)[::-1][:5],np.round(np.sort(s)[::-1][:5]/len(X),3)); T=[]
for sd in SEEDS:
    tr,te,f,fr=split(ym,ga,sd); T.append(set(te)); cl=pd.factorize(ym)[1]
    y,_=pd.factorize(ym); G=len(s)
    r.append(dict(seed=sd,frac=float(fr),n_test_groups=int(len(np.unique(ga[te]))),attack_share_test=float(yb[te].mean()),attack_share_train=float(yb[tr].mean()),classfrac={k:round(float(v),3) for k,v in f.items()},
      const_attack_macro=float(f1_score(yb[te],np.ones(len(te),int),average='macro')),const_normal_macro=float(f1_score(yb[te],np.zeros(len(te),int),average='macro'))))
print(r[0]); print('fr',[round(x['frac'],4) for x in r]); from itertools import combinations
print('jaccard',min(len(a&b)/len(a|b) for a,b in combinations(T,2)),[round(x['const_attack_macro'],4) for x in r],[round(x['const_normal_macro'],4) for x in r],[round(x['attack_share_test'],3) for x in r])
out['6']=dict(groups=len(s),top=np.sort(s)[::-1][:10].tolist(),seeds=r)
# baselines on same split
b=[];mb=[]
for sd in SEEDS:
    tr,te,*_=split(ym,g,sd); b.append(f1_score(yb[te],np.ones(len(te),int),average='macro')); mj=ym.iloc[tr].mode()[0]; mb.append(f1_score(ym.iloc[te],[mj]*len(te),average='macro',zero_division=0))
print('same split const attack',np.mean(b),np.std(b),'majority multi',np.mean(mb)); out['6b']=dict(const_attack=b,majority_multi=mb)
# 7 AUC
for ds in ['ton_iot','unsw_nb15','edge_iiot']:
    X,yb,ym,g,_=pickle.load(open(ds+'.pkl','rb')); R=[]
    for c in X:
        s=X[c]
        if isnum(s): v=s.astype(float); v=v.fillna(v.median() if v.notna().any() else 0)
        else: v=pd.Series(pd.factorize(s.fillna('missing').astype(str),sort=True)[0])
        if v.nunique()<2: continue
        a=roc_auc_score(yb,v); R.append((c,round(a,4),round(max(a,1-a),4),int(X[c].nunique())))
    R.sort(key=lambda t:-t[2]); out['7_'+ds]=R; print(ds,R[:15])
json.dump(out,open('res_light.json','w'),indent=1,default=float)
