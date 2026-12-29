"""Summaries for Issues 1-10 -> batch1_summary.json and printed tables."""
import json,glob,os,numpy as np,pandas as pd
from itertools import combinations
from scipy import stats
R={}
for f in glob.glob('res/*_*.json'):
    if f.endswith('.json'): d=json.load(open(f)); R[d['job'],d['dataset'],d['seed']]=d['out']
def G(j,ds): return {s:o for (a,b,s),o in sorted(R.items()) if a==j and b==ds}
DS=['ton_iot','unsw_nb15','edge_iiot']; T=['binary','multi']; ms=lambda v:f'{np.mean(v):.4f}±{np.std(v,ddof=1) if len(v)>1 else 0:.4f}'
def nb(d,r=.25):
    d=np.array(d);k=len(d);m=d.mean();s=np.sqrt((1/k+r)*d.var(ddof=1)); return m,2*stats.t.sf(abs(m/s),k-1),m-stats.t.ppf(.975,k-1)*s,m+stats.t.ppf(.975,k-1)*s
def holm(p):
    p=np.array(p);o=np.argsort(p);a=np.maximum.accumulate((len(p)-np.arange(len(p)))*p[o]).clip(max=1);q=np.empty(len(p));q[o]=a;return q
def bh(p):
    p=np.array(p);o=np.argsort(p);n=len(p);a=np.minimum.accumulate((p[o]*n/np.arange(1,n+1))[::-1])[::-1].clip(max=1);q=np.empty(n);q[o]=a;return q
if __name__=='__main__':
    print('counts',pd.Series([(a,b) for a,b,_ in R]).value_counts().to_dict())
    print('\n#A base');rows=[]
    for ds in DS:
        A=G('A',ds)
        for t in T:
            print(ds,t,len(A),{k:ms([o[f'{t}|{k}']['macro'] for o in A.values()]) for k in['lgb','rf','xgb']},end=' ')
            if t=='binary': print({k:ms([o[f'{t}|{k}']['f1'] for o in A.values()]) for k in['lgb','rf']},end='')
            print()
            for mt in (['macro','f1'] if t=='binary' else ['macro']):
                if len(A)>2: rows.append((ds,t,mt,*nb([o[f'{t}|lgb'][mt]-o[f'{t}|rf'][mt] for o in A.values()])))
    if rows:
        h=holm([r[4] for r in rows]);b=bh([r[4] for r in rows])
        for r,x,y in zip(rows,h,b): print('det',r[:3],f'd={r[3]:+.4f} p={r[4]:.4f} holm={x:.4f} bh={y:.4f} CI[{r[5]:+.4f},{r[6]:+.4f}]')
    print('\n#faith');rows=[]
    for ds in DS:
        A=G('A',ds)
        for t in T:
            f=[o[f'{t}|faith'] for o in A.values()]
            print(ds,t,{q:round(np.mean([x[q]['drop'] for x in f]),4) for q in['local','random5','gain','perm','globalshap']},'logit',{q:round(np.mean([x[q]['logit'] for x in f]),3) for q in['local','random5','globalshap']},'flip',round(np.mean([x['local']['flip'] for x in f]),3))
            for q in['random5','gain','perm','globalshap']:
                d=[x['local']['drop']-x[q]['drop'] for x in f]
                if len(d)>2: rows.append((ds,t,q,np.mean(d),stats.ttest_1samp(d,0).pvalue,sum(np.array(d)>0),len(d)))
    if rows:
        h=holm([r[4] for r in rows]);
        for r,x in zip(rows,h): print('faith',r[:3],f'd={r[3]:+.4f} p={r[4]:.2g} holm={x:.2g} {r[5]}/{r[6]}')
    print('\n#1')
    for ds in DS:
        C=G('C',ds)
        if not C: continue
        for q in ['0.01','0.03','0.05','0.1','0.2']:
            print(ds,q,'kept',[round(o[q+'|kept'],3) for o in C.values()],'lost',[len(o[q+'|classes_lost']) for o in C.values()],{f'{t[0]}|{k}':(round(np.mean([o[f'{q}|{t}|{k}|purged'] for o in C.values()]),3),round(np.mean([o[f'{q}|{t}|{k}|control'] for o in C.values()]),3)) for t in T for k in['lgb','rf','xgb'] if f'{q}|{t}|{k}|purged' in next(iter(C.values()))})
    print('\n#2')
    for ds in DS:
        B=G('B',ds)
        for t in T:
            print(ds,t,len(B),{f'{n}|{k}':ms([o[f'{n}|{t}|{k}']['macro'] for o in B.values()]) for n in['random','exact'] for k in['lgb','rf']},{n:round(np.mean([o[n+'|shared_exact'] for o in B.values()]),4) for n in['random','exact']} if B else '')
    print('\n#3')
    for ds in DS:
        D=G('D',ds)
        for t in T:
            v=[(o[f'{t}|lgb']['macro'],o[f'{t}|rf']['macro']) for o in D.values() if f'{t}|lgb' in o]
            if v: v=np.array(v);d=v[:,0]-v[:,1]; print(ds,t,len(v),ms(v[:,0]),ms(v[:,1]),'diff',round(d.mean(),4),'wins',(d>0).sum(),'range',d.min().round(4),d.max().round(4))
        S=[set(np.load(f'pred/idxr_{ds}_{s}.npy')) for s in D]; 
        if len(S)>1: print(' jaccard new',np.mean([len(a&b)/len(a|b) for a,b in combinations(S,2)]).round(3))
    print('\n#5')
    E=G('E','unsw_nb15')
    for t in T: print(t,len(E),{k:ms([o[f'{t}|{k}']['macro'] for o in E.values()]) for k in['lgb','xgb','rf','et','prf','mlp']} if E else '', {k:round(np.mean([o[f'{t}|{k}']['f1'] for o in E.values()]),4) for k in ['lgb','rf','xgb']} if t=='binary' and E else '')
    print('\n#6'); Fm=G('F','edge_iiot'); A=G('A','edge_iiot')
    for t in T:
        for n in['drop11','drop8','top11other','random11']:
            for k in['lgb','rf']:
                v=[(o[f'{t}|{n}|{k}']['macro'],A[s][f'{t}|{k}']['macro']) for s,o in Fm.items() if f'{t}|{n}|{k}' in o]
                if v: v=np.array(v); print(t,n,k,len(v),ms(v[:,0]),'paired',ms(v[:,0]-v[:,1]))
        f=[o[f'{t}|faith'] for o in Fm.values()]
        if f: print(' faith free',t,{q:round(np.mean([x[q]['drop'] for x in f]),4) for q in['local','random5','gain','perm','globalshap']})
    print('\n#7/9')
    for ds in['ton_iot','unsw_nb15']:
        Gm=G('G',ds);A=G('A',ds)
        for t in T:
            for n in['suspects','random_match','proto_service']:
                for k in['lgb','rf']:
                    v=[o[f'{t}|{n}|{k}']['macro']-A[s][f'{t}|{k}']['macro'] for s,o in Gm.items() if f'{t}|{n}|{k}' in o]
                    if v: print(ds,t,n,k,len(v),ms(v))
            v=[o[f'{t}|proto_service|lgb']['macro']-o[f'{t}|proto_service|rf']['macro'] for o in Gm.values()]
            if v: print('  lgb-rf without proto/service',t,np.round(v,4))
    print('probe',{s:{k:round(x,3) for k,x in o.items()} for s,o in G('P','ton_iot').items()})
    print('\n#10')
    for ds in DS:
        I=G('I',ds);A=G('A',ds)
        for t in T:
            if not I or f'{t}|lgb_native' not in next(iter(I.values())): print(ds,I and next(iter(I.values())));continue
            sp=[];ov=[]
            for s,o in I.items():
                a=pd.Series(A[s][f'{t}|faith']['gshap']);b=pd.Series(o[f'{t}|lgb_native_gshap'])[a.index]; sp.append(stats.spearmanr(a,b)[0]); ov.append(len(set(a.nlargest(5).index)&set(b.nlargest(5).index)))
            print(ds,t,len(I),'lgb',np.mean([o[f'{t}|lgb_native']-A[s][f'{t}|lgb']['macro'] for s,o in I.items()]).round(4),'xgb',np.mean([o[f'{t}|xgb_native']-A[s][f'{t}|xgb']['macro'] for s,o in I.items()]).round(4),'rf',np.mean([o[f'{t}|rf_onehot']-A[s][f'{t}|rf']['macro'] for s,o in I.items()]).round(4),'mlp',np.mean([o[f'{t}|mlp_onehot']-o[f'{t}|mlp_ordinal'] for o in I.values()]).round(4),'spearman',np.round(sp,3),'top5',ov)
