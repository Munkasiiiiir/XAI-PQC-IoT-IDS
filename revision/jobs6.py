"""Batch 6: how many SHAP values to carry. L1 = per split seed: fall in probability when the top k (own ranking or random) are replaced, and overlap of the top k after a one-percentile step. L2 = eight model seeds on the seed-42 split. usage: jobs6.py"""
import os
os.environ['RXTIER']='FULL'
from jobs4 import *
KS=(1,3,5,10)
def L1_(ds,sd):
    X,yb,ym,g,tr,te,D=D0(ds,sd); A=D['A'].to_numpy(); B=D['B'].to_numpy(); al=list(X.columns); num=[al.index(f) for f in D['num']]; Fs=np.sort(A[:,num],0); n=len(Fs); r=np.random.default_rng(sd+199); o={}
    rep=np.array([D['A'][f].median() if f in D['num'] else D['A'][f].mode().iloc[0] for f in al])
    def shift(Z):
        N=Z.copy()
        for j,c in enumerate(num): lo=np.searchsorted(Fs[:,j],Z[:,c],'left'); hi=np.searchsorted(Fs[:,j],Z[:,c],'right'); v=lo+r.random(len(Z))*(hi-lo)+r.choice([-1,1],len(Z))*.01*n; N[:,c]=Fs[np.clip(v,0,n-1).astype(int),j]
        return N
    for t in TASKS:
        K=nk(D,t); m=F('lgb',t,D,sd); P=m.predict_proba(B); ph=P.argmax(1); a=alerts(m,D,t,sd,ph=ph); Z=B[a]; c=ph[a]; i=np.arange(len(a)); ci=np.zeros(len(a),int) if K==1 else c; sv=contrib(m,Z,K)[i,ci]; p0=P[a][i,c]; N=[shift(Z) for _ in range(5)]; S=[contrib(m,q,K)[i,ci] for q in N]
        for k in KS:
            T=top(sv,k); W=np.array([r.choice(len(al),k,replace=False) for _ in i]); d={}
            for nm,s in(('own',T),('random',W)): q=Z.copy(); q[i[:,None],s]=rep[s]; d[nm]=float((p0-m.predict_proba(q)[i,c]).mean())
            o[f'{t}|{k}']=dict(d,jac=float(np.mean([jac(T,top(s,k)) for s in S])),share=float((np.sort(np.abs(sv),1)[:,-k:].sum(1)/np.abs(sv).sum(1)).mean()))
        del m
    return o
def L2_(ds,sd):
    X,yb,ym,g,tr,te,D=D0(ds,42); o={}; B=D['B'].to_numpy()
    for t in TASKS:
        K=nk(D,t); V=[]; a=None
        for q in range(8):
            m=F('lgb',t,D,500+q)
            if a is None: ph=m.predict(B); a=alerts(m,D,t,42,ph=ph); Z=B[a]; ci=np.zeros(len(a),int) if K==1 else ph[a]
            V.append(contrib(m,Z,K)[np.arange(len(a)),ci]); del m
        for k in KS: o[f'{t}|{k}']=float(np.mean([jac(top(V[u],k),top(V[w],k)) for u in range(8) for w in range(u)]))
    return o
if __name__=='__main__':
    FN={k[:-1]:v for k,v in globals().items() if re.fullmatch(r'[A-Z]\d?_',k)}; work([('L2',d,42) for d in('edge_iiot','ton_iot','unsw_nb15')]+[('L1',d,s) for s in SEEDS for d in('edge_iiot','ton_iot','unsw_nb15')],FN); print('DONE6',flush=True)
