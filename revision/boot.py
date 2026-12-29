"""Group-level bootstrap CIs of LightGBM-minus-RF macro-F1 from predictions already saved (no training)."""
from core import *
import pickle,json,glob,re
out={}
for ds in ['ton_iot','unsw_nb15','edge_iiot']:
    X,yb,ym,g,_=pickle.load(open(ds+'.pkl','rb')); 
    for t in ['binary','multi']:
        y=yb if t=='binary' else pd.factorize(ym,sort=True)[0]; C=y.max()+1; seeds=[s for s in SEEDS if glob.glob(f'pred/A_{ds}_{s}_{t}_rf.npy')]; B=1000; acc=np.zeros(B); pt=[]
        for s in seeds:
            te=np.load(f'pred/idx_{ds}_{s}.npy'); yt=y[te]; u,gi=np.unique(g[te],return_inverse=True); n=len(u); r=np.random.default_rng(s)
            W=np.vstack([np.ones(n)]+[np.bincount(r.integers(0,n,n),minlength=n) for _ in range(B)])  # weights
            f={}
            for k in ['lgb','rf']:
                p=np.load(f'pred/A_{ds}_{s}_{t}_{k}.npy'); F=0
                for c in range(C):
                    q=lambda m: W@np.bincount(gi,weights=m.astype(float),minlength=n)
                    tp,pp,ap=q((p==c)&(yt==c)),q(p==c),q(yt==c); d=pp+ap; F=F+np.divide(2*tp,d,out=np.zeros_like(d),where=d>0)
                f[k]=F/C
            d=f['lgb']-f['rf']; pt.append(d[0]); acc+=d[1:]
        acc/=len(seeds); lo,hi=np.percentile(acc,[2.5,97.5]); out[f'{ds}|{t}']=dict(n=len(seeds),diff=float(np.mean(pt)),lo=float(lo),hi=float(hi)); print(ds,t,out[f'{ds}|{t}'],flush=True)
json.dump(out,open('boot.json','w'),indent=1)
from an import holm,bh
P=[('ToN-IoT multi, macro-F1',.006),('UNSW-NB15 multi, macro-F1',.003),('Edge-IIoTset multi, macro-F1',.003),('ToN-IoT binary, macro-F1',.45),('ToN-IoT binary, F1',.45),('UNSW-NB15 binary, macro-F1',.90),('UNSW-NB15 binary, F1',.043),('Edge-IIoTset binary, macro-F1',.37),('Edge-IIoTset binary, F1',.19)]
a=[('ToN-IoT binary',.0221,.0332,.2139),('ToN-IoT multi',.0156,.0364,.00005),('UNSW-NB15 binary',.0004,.0001,.00005),('UNSW-NB15 multi',.0003,.0006,.00005),('Edge-IIoTset binary',.0002,.00005,.00005),('Edge-IIoTset multi',.00005,.00005,.00005)]
Q=[(n+', vs '+c,p) for n,*ps in a for c,p in zip(['gain','permutation','random-5'],ps)]
for L in (P,Q):
    v=[x[1] for x in L]
    for x,h,b in zip(L,holm(v),bh(v)): print(x[0],x[1],round(h,4),round(b,4))
