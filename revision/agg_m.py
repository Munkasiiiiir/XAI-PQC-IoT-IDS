"""Model-side summaries from res/*.json and pred/*.npy -> model_summary.json."""
import json,glob,os,pickle,numpy as np,pandas as pd
from itertools import combinations
from scipy import stats
from collections import defaultdict
from an import nb,holm,bh
R=defaultdict(dict)
for f in glob.glob('res/*.json'): j=json.load(open(f)); R[j['job'],j['dataset']][j['seed']]=j['out']
DS=['ton_iot','unsw_nb15','edge_iiot']; T=['binary','multi']; SEEDS=[42,123,2024,7,13,19,2025,2026]
def ms(v): v=np.array(v,float); return dict(m=float(v.mean()),sd=float(v.std(ddof=1)) if len(v)>1 else None,n=len(v),lo=float(v.min()),hi=float(v.max()))
M={'counts':{f'{a}|{b}':len(v) for (a,b),v in R.items()}}
# detection
det={}; fam=[]
for d in DS:
    A=R['A',d]; Z=R['Z',d]
    for t in T:
        for k in('lgb','rf','xgb'):
            det[f'{d}|{t}|{k}']={'macro':ms([o[f'{t}|{k}']['macro'] for o in A.values()])}
            if t=='binary': det[f'{d}|{t}|{k}']['f1']=ms([o[f'{t}|{k}']['f1'] for o in A.values()])
        for k in('et','prf','mlp'):
            v=[o[f'{t}|{k}'] for o in Z.values()]
            if v: det[f'{d}|{t}|{k}']={'macro':ms([x['macro'] for x in v])}; 
            if v and t=='binary': det[f'{d}|{t}|{k}']['f1']=ms([x['f1'] for x in v])
        for c in ('rf','xgb'):
            for mt in(('macro','f1') if t=='binary' else('macro',)):
                x=[A[s][f'{t}|lgb'][mt]-A[s][f'{t}|{c}'][mt] for s in SEEDS]; a=nb(x); fam.append(dict(ds=d,t=t,mt=mt,vs=c,d=a[0],p=a[1],lo=a[2],hi=a[3],wins=int(sum(np.array(x)>0)),n=len(x)))
for c in('rf','xgb'):
    q=[f for f in fam if f['vs']==c]; 
    for f,h,b in zip(q,holm([f['p'] for f in q]),bh([f['p'] for f in q])): f['holm']=float(h); f['bh']=float(b)
M['det']=det; M['dettest']=fam
M['perclass']={d:{c:ms([o['multi|lgb']['pc'][c] for o in R['A',d].values()]) for c in R['A',d][42]['multi|lgb']['pc']} for d in DS}
M['perclass_rf']={d:{c:ms([o['multi|rf']['pc'][c] for o in R['A',d].values()]) for c in R['A',d][42]['multi|rf']['pc']} for d in DS}
M['frac']={d:{c:ms([o['frac'][c] for o in R['A',d].values()]) for c in R['A',d][42]['frac']} for d in DS}; M['tefrac']={d:ms([o['tefrac'] for o in R['A',d].values()]) for d in DS}
# faithfulness
fa={}; ff=[]
for d in DS:
    for t in T:
        f=[R['A',d][s][f'{t}|faith'] for s in SEEDS]; fa[f'{d}|{t}']={q:{m:ms([x[q][m] for x in f]) for m in('drop','logit','flip')} for q in('local','random5','gain','perm','globalshap')}
        dr=[o[f'{t}|datarand_rho'] for o in R['Z',d].values()]; fa[f'{d}|{t}']['datarand']=ms(dr) if dr else None
        for q in('random5','gain','perm','globalshap'):
            for m in('drop','logit'):
                x=[z['local'][m]-z[q][m] for z in f]; a=nb(x); ff.append(dict(ds=d,t=t,vs=q,m=m,d=a[0],p=a[1],lo=a[2],hi=a[3],wins=int(sum(np.array(x)>0))))
for m in('drop','logit'):
    q=[f for f in ff if f['m']==m]
    for f,h,b in zip(q,holm([f['p'] for f in q]),bh([f['p'] for f in q])): f['holm']=float(h); f['bh']=float(b)
M['faith']=fa; M['faithtest']=ff
# fill the runs added in batch 4
for (j,d),v in list(R.items()):
    if j=='N': [R['H',d][s].update(o) for s,o in v.items()]
    if j=='R0': [R['C',d][s].update({k:x for k,x in o.items() if not k.endswith('kept')}) for s,o in v.items()]
    if j in('R1','R2','R3','R4'): [R['W',d].setdefault(s,{}).update(o) for s,o in v.items()]
# 1
cm=lambda sd,x,d,z:float(np.mean([x[z]]+([v for v in(R['W',d].get(sd,{}).get(z+str(j)) for j in range(1,5)) if v is not None] if z.endswith('control') else [])))  # mean over the 1 to 5 control subsets of a seed
C={}
for d in DS:
    for q in('0.01','0.03','0.05','0.1','0.2'):
        o=list(R['C',d].values())
        if not o: continue
        C[f'{d}|{q}']=dict(kept=ms([x[q+'|kept'] for x in o]),lost=[len(x[q+'|classes_lost']) for x in o],**{f'{t}|{k}|{n}':ms([cm(sd,x,d,f'{q}|{t}|{k}|{n}') for sd,x in R['C',d].items() if f'{q}|{t}|{k}|{n}' in x]) for t in T for k in('lgb','rf','xgb') for n in('purged','control') if f'{q}|{t}|{k}|{n}' in o[0]})
M['purge']=C; M['nctl']={d:{q:sorted({1+sum(f'{q}|multi|lgb|control{j}' in R['W',d].get(sd,{}) for j in range(1,5)) for sd in R['C',d]}) for q in('0.01','0.03','0.05','0.1','0.2')} for d in DS}
# 2
M['splits']={f'{d}|{t}|{n}|{k}':ms([o[f'{n}|{t}|{k}']['macro'] for o in R['B',d].values()]) for d in DS for t in T for n in('random','exact') for k in('lgb','rf') if R['B',d]}
M['splitshare']={d:ms([o['random|shared_exact'] for o in R['B',d].values()]) for d in DS if R['B',d]}
M['splitdiff']={f'{d}|{t}|{n}':ms([o[f'{n}|{t}|lgb']['macro']-o[f'{n}|{t}|rf']['macro'] for o in R['B',d].values()]) for d in DS for t in T for n in('random','exact') if R['B',d]}
M['exact_pc']={k:{c:ms([o[f'exact|multi|{k}']['pc'][c] for o in R['B','ton_iot'].values()]) for c in R['B','ton_iot'][42]['exact|multi|lgb']['pc']} for k in('lgb','rf')}
# 3
D3={}
for d in DS:
    for t in T:
        o=[x for x in R['D',d].values() if f'{t}|lgb' in x]
        if o: D3[f'{d}|{t}']=dict(lgb=ms([x[f'{t}|lgb']['macro'] for x in o]),rf=ms([x[f'{t}|rf']['macro'] for x in o]),diffs=[x[f'{t}|lgb']['macro']-x[f'{t}|rf']['macro'] for x in o],nb=nb([x[f'{t}|lgb']['macro']-x[f'{t}|rf']['macro'] for x in o]))
    D3[f'{d}|frac']={c:ms([x['frac'][c] for x in R['D',d].values()]) for c in list(R['D',d].values())[0]['frac']}
rk=[f'{d}|{t}' for d in DS for t in T]
for k,h,b in zip(rk,holm([D3[k]['nb'][1] for k in rk]),bh([D3[k]['nb'][1] for k in rk])): D3[k]['holm']=float(h); D3[k]['bh']=float(b)
def jc(pat): S=[set(np.load(f).tolist()) for f in sorted(glob.glob(pat))]; v=[len(a&b)/len(a|b) for a,b in combinations(S,2)]; return ms(v)
M['rand']=D3; M['jacc']={d:dict(rep=jc(f'pred/idx_{d}_*.npy'),new=jc(f'pred/idxr_{d}_*.npy')) for d in DS}
M['boot']=json.load(open('boot.json')); L=json.load(open('res_light.json')); M['light']=L
# 5
o=list(R['E','unsw_nb15'].values()); M['official']={f'{t}|{k}':dict(macro=ms([x[f'{t}|{k}']['macro'] for x in o]),**({'f1':ms([x[f'{t}|{k}']['f1'] for x in o])} if t=='binary' else {})) for t in T for k in('lgb','xgb','rf','et','prf','mlp')}
# 6
M['art']={f'{t}|{n}|{k}':dict(score=ms([o[f'{t}|{n}|{k}']['macro'] for o in R['F','edge_iiot'].values() if f'{t}|{n}|{k}' in o]),delta=ms([o[f'{t}|{n}|{k}']['macro']-R['A','edge_iiot'][s][f'{t}|{k}']['macro'] for s,o in R['F','edge_iiot'].items() if f'{t}|{n}|{k}' in o])) for t in T for n in('drop11','drop8','top11other','random11') for k in('lgb','rf')}
af={}
for t in T:
    f=[o[f'{t}|faith'] for o in R['F','edge_iiot'].values()]; af[t]={q:ms([x[q]['drop'] for x in f]) for q in('local','random5','gain','perm','globalshap')}; af[t]['nb']={q:nb([x['local']['drop']-x[q]['drop'] for x in f]) for q in('random5','globalshap')}
M['artfaith']=af
M['drop']={f'{d}|{t}|{n}|{k}':ms([o[f'{t}|{n}|{k}']['macro']-R['A',d][s][f'{t}|{k}']['macro'] for s,o in R['G',d].items() if f'{t}|{n}|{k}' in o]) for d in('ton_iot','unsw_nb15') for t in T for n in('suspects','random_match','proto_service') for k in('lgb','rf') if any(f'{t}|{n}|{k}' in o for o in R['G',d].values())}
M['ps_gap']={f'{d}|{t}':dict(**ms([o[f'{t}|proto_service|lgb']['macro']-o[f'{t}|proto_service|rf']['macro'] for o in R['G',d].values()]),nb=nb([o[f'{t}|proto_service|lgb']['macro']-o[f'{t}|proto_service|rf']['macro'] for o in R['G',d].values()])) for d in('ton_iot','unsw_nb15') for t in T}
M['probe']={k:ms([o[k] for o in R['P','ton_iot'].values()]) for k in('acc','macro','maj_acc','maj_macro')}
o=list(R['O','ton_iot'].values()); M['portdrop']=dict(probe={n:{q:ms([x['probe'+n][q] for x in o]) for q in('acc','macro')} for n in('','_strong','_random')},often={c:sum(c in x['strong'] for x in o) for x in o for c in x['strong']},**{f'{t}|{n}|{k}':(lambda v:dict(**ms(v),nb=nb(v)))([x[f'{t}|{n}|{k}']['macro']-R['A','ton_iot'][s][f'{t}|{k}']['macro'] for s,x in R['O','ton_iot'].items()]) for t in T for n in('strong','random') for k in('lgb','rf','xgb')},vs={f'{t}|{k}':nb([x[f'{t}|strong|{k}']['macro']-x[f'{t}|random|{k}']['macro'] for x in o]) for t in T for k in('lgb','rf','xgb')})
# 10
E={}
for d in('ton_iot','unsw_nb15'):
    for t in T:
        sp,ov=[],[]
        for s,o in R['I',d].items():
            a=pd.Series(R['A',d][s][f'{t}|faith']['gshap']); b=pd.Series(o[f'{t}|lgb_native_gshap'])[a.index]; sp.append(stats.spearmanr(a,b)[0]); ov.append(len(set(a.nlargest(5).index)&set(b.nlargest(5).index)))
        g=lambda k,b:ms([o[f'{t}|{k}']-(R['A',d][s][f'{t}|{b}']['macro'] if b in('lgb','xgb','rf') else o[f'{t}|{b}']) for s,o in R['I',d].items()])
        E[f'{d}|{t}']=dict(lgb=g('lgb_native','lgb'),xgb=g('xgb_native','xgb'),rf=g('rf_onehot','rf'),mlp=g('mlp_onehot','mlp_ordinal'),rho=ms(sp),top5=ms(ov))
M['enc']=E; M['auc']={d:R['U',d][0] for d in DS}
# 12
Tn={}
for d in DS:
    for t in T:
        for k in('lgb','rf','xgb','mlp'):
            o={s:x for s,x in R['K',d].items()}
            fr=lambda s,x:x[f'{t}|mlp']['frozen_test'] if k=='mlp' else R['A',d][s][f'{t}|{k}']['macro']
            Tn[f'{d}|{t}|{k}']=dict(tuned=ms([x[f'{t}|{k}']['test'] for x in o.values()]),frozen=ms([fr(s,x) for s,x in o.items()]),best=[x[f'{t}|{k}']['best'] for x in o.values()],configs=o[42][f'{t}|{k}']['configs'],cv42=o[42][f'{t}|{k}']['cv'])
M['tune']=Tn; tk=[f'{d}|{t}' for d in DS for t in T]; TD={k:nb([R['K',k.split('|')[0]][s][k.split('|')[1]+'|lgb']['test']-R['K',k.split('|')[0]][s][k.split('|')[1]+'|rf']['test'] for s in R['K',k.split('|')[0]]]) for k in tk}
M['tunediff']={k:dict(d=TD[k][0],p=TD[k][1],lo=TD[k][2],hi=TD[k][3],holm=float(h),n=len(R['K',k.split('|')[0]]),wins=sum(o[k.split('|')[1]+'|lgb']['test']>o[k.split('|')[1]+'|rf']['test'] for o in R['K',k.split('|')[0]].values())) for k,h in zip(tk,holm([TD[k][1] for k in tk]))}
# 13
H={}
for d in DS:
    for t in T:
        for k in [q[len(t)+1:] for q in R["H",d][42] if q.startswith(t+"|")]:
            v=[x[f'{t}|{k}'] for x in R['H',d].values() if f'{t}|{k}' in x]; H[f'{d}|{t}|{k}']=dict(macro=ms([x['macro'] for x in v]),nodes=float(np.mean([x['nodes'] for x in v])) if 'nodes' in v[0] else None)
        for k,p in(('lgb','63'),('rf','None'),('xgb','6')):
            z=R['Z',d].get(42); H[f'{d}|{t}|{k}|{p}']['nodes']=z[f'{t}|size|{k}']['nodes'] if z else json.load(open(f'tim/prep_{d}_{t}.json'))['nodes'][k]
M['sweep']=H
M['size']={f'{d}|{t}|{k}':R['Z',d][42][f'{t}|size|{k}'] for d in DS for t in T for k in('lgb','xgb','rf','et','prf','mlp') if 42 in R['Z',d]}
# 14 group bootstrap for per-class F1, and with/without conflicting groups
if not os.path.exists('pc_boot.json'):
    out={}
    for d in DS:
        X,yb,ym,g,_=pickle.load(open(d+'.pkl','rb')); y,cl=pd.factorize(ym,sort=True); G=g.max()+1; nl=pd.DataFrame({'g':g,'y':y}).groupby('g').y.nunique().reindex(range(G)).to_numpy(); q=dict(groups=int(G),largest=int(np.bincount(g).max()),classes={})
        acc=[];wo=[];wi=[];tg=[]
        for s in SEEDS:
            te=np.load(f'pred/idx_{d}_{s}.npy'); p=np.load(f'pred/A_{d}_{s}_multi_lgb.npy'); yt=y[te]; u,gi=np.unique(g[te],return_inverse=True); n=len(u); r=np.random.default_rng(s); W=np.stack([np.bincount(r.integers(0,n,n),minlength=n) for _ in range(500)]).astype(float); F=[]
            for c in range(len(cl)):
                a=lambda m:W@np.bincount(gi,weights=m.astype(float),minlength=n); tp,pp,ap=a((p==c)&(yt==c)),a(p==c),a(yt==c); F.append(np.divide(2*tp,pp+ap,out=np.zeros(500),where=pp+ap>0))
            acc.append(F); tg.append([len(np.unique(g[te][yt==c])) for c in range(len(cl))]); cf=nl[g[te]]>1
            from sklearn.metrics import f1_score
            wi.append(f1_score(yt,p,average='macro')); wo.append(f1_score(yt[~cf],p[~cf],average='macro'))
        acc=np.array(acc); 
        for c,nm in enumerate(cl): q['classes'][nm]=dict(rows=int((y==c).sum()),groups=int(len(np.unique(g[y==c]))),largest=int(np.bincount(g[y==c]).max()),conflict=int((nl[np.unique(g[y==c])]>1).sum()),test_groups=float(np.mean([x[c] for x in tg])),lo=float(np.percentile(acc[:,c],2.5)),hi=float(np.percentile(acc[:,c],97.5)))
        mm=acc.mean(1); q['macro_ci']=[float(np.percentile(mm,2.5)),float(np.percentile(mm,97.5))]; q['with']=ms(wi); q['without']=ms(wo); out[d]=q
    json.dump(out,open('pc_boot.json','w'))
M['groups']=json.load(open('pc_boot.json'))
# 15
q=R['Q','unsw_nb15']; M['mix']={c:dict(diff=ms([o['mix'][c]['diff'] for o in q.values()]),pr=ms([o['pr'][c][0] for o in q.values()]),rc=ms([o['pr'][c][1] for o in q.values()]),top=q[42]['mix'][c]['top']) for c in q[42]['mix']}; M['merged']={k:ms([o['merged'][k] for o in q.values()]) for k in('macro','merged_f1','same_model_other7')}
# 25-29
Xx={}
for d in DS:
    for t in T:
        o=list(R['X',d].values()); f=lambda *k:ms([__import__('functools').reduce(lambda a,b:a[b],k,x) for x in o])
        Xx[f'{d}|{t}']=dict(null={k:f(f'{t}|null',k) for k in('obs','null_p5','null_p95','null_mean')},clus={th:{k:f(f'{t}|cluster{th}',k) for k in('size_mean','size_max','n_clusters','drop','random','logit','logit_random')} for th in('0.7','0.5')},noise={k:f(f'{t}|noise',k) for k in('jaccard','flip')},agree=f(f'{t}|agree_lgb_xgb'),xgb={k:f(f'{t}|xgbfaith|{k}','drop') for k in('local','random5','globalshap')},xgbnb={k:nb([x[f'{t}|xgbfaith|local']['drop']-x[f'{t}|xgbfaith|{k}']['drop'] for x in o]) for k in('random5','globalshap')},interv=R['X',d][42][f'{t}|interv'],seedstab=R['Y',d][42][t])
M['x']=Xx
# 37
VV={}
for d in DS:
    o=list(R['V',d].values())
    for k in('lgb','xgb'):
        VV[f'{d}|{k}']=dict(ece=[ms([x[f'{k}|ece'][i] for x in o]) for i in(0,1)],ap=ms([x[f'{k}|ap'] for x in o]),**{f:dict(tpr=ms([x[f'{k}|fpr{f}']['tpr'] for x in o]),fpr=ms([x[f'{k}|fpr{f}']['fpr'] for x in o]),prec={p:ms([x[f'{k}|fpr{f}']['precision'][p] for x in o]) for p in('0.01','0.05','0.5')}) for f in('0.001','0.01','0.05')},prc=(np.mean([x[f'{k}|pr'] for x in o if f'{k}|pr' in x],0).tolist() if any(f'{k}|pr' in x for x in o) else None),rel=[[np.sum([x[f'{k}|reliability'][b][0] for x in o]),np.nanmean([x[f'{k}|reliability'][b][1] if x[f'{k}|reliability'][b][1] is not None else np.nan for x in o]),np.nanmean([x[f'{k}|reliability'][b][2] if x[f'{k}|reliability'][b][2] is not None else np.nan for x in o])] for b in range(10)])
M['op']=VV
o=list(R['T','ton_iot'].values()); M['transfer']={k:[ms([x[k][i] for x in o]) for i in range(3)] for k in o[0]}
# confusion
M['conf']={}
for d in DS:
    ym=pickle.load(open(d+'.pkl','rb'))[2] if os.path.exists(d+'.pkl') else pd.read_csv(f'manifests/{d}_rows.csv.gz').label; y,cl=pd.factorize(ym,sort=True); Cc=np.zeros((len(cl),)*2)
    for s in SEEDS: te=np.load(f'pred/idx_{d}_{s}.npy'); p=np.load(f'pred/A_{d}_{s}_multi_lgb.npy'); c=np.zeros_like(Cc); np.add.at(c,(y[te],p),1); Cc+=c/c.sum(1,keepdims=True)/len(SEEDS)
    M['conf'][d]=dict(classes=list(cl),m=Cc.round(4).tolist())
M['rerun']={}
for d in DS:
    q=[(k,v) for j in('T8','T9') for o in R[j,d].values() for k,v in o.items() if '|' in k]
    if q: M['rerun'][d]=dict(runs=len(q)//6,fits=len(q),max_diff=max(abs(v['macro']-v['first']) for k,v in q),rows_differ=max(v['rows_differ'] for k,v in q),n=q[0][1]['n'])
if R['K9','ton_iot'] and R['K8','ton_iot']:   # the low tuning seed: exact repeat, and every candidate refitted on the full training fold
    a,b,z=R['K','ton_iot'][13],R['K9','ton_iot'][13],R['K8','ton_iot'][13]; M['low']=dict(first={k:a[f'multi|{k}'] for k in('lgb','rf')},again={k:b[f'multi|{k}'] for k in('lgb','rf')},same=all(a[k]==b[k] for k in a),diag=z)
    df=[R['K','ton_iot'][s]['multi|lgb']['test']-R['K','ton_iot'][s]['multi|rf']['test'] for s in SEEDS if s!=13]; M['low']['without']=list(map(float,nb(df))); M['low']['cv']=R['K','ton_iot'][13]['multi|lgb']['cv']
M_n={d:sum(v['rows'] for v in M['groups'][d]['classes'].values()) for d in DS}; assert list(M_n.values())==[190474,257673,156986]
for d in DS:
    n={s:M_n[d]-len(np.load(f'pred/idx_{d}_{s}.npy')) for s in SEEDS}
    for r in('0.01','0.03','0.05','0.1','0.2'): M['purge'][f'{d}|{r}']['rows']=ms([R['C',d][s][f'{r}|kept']*n[s] for s in SEEDS])
M['perturb']={f'{d}|{t}|{e}':dict(n=len(R['M',d]),**{k:ms([o[f'{t}|{e}'][k] for o in R['M',d].values()]) for k in('flip','jaccard','to_normal','changed')}) for d in DS for t in T for e in('0.005','0.01','0.05','sd1')}
json.dump(M,open('model_summary.json','w'),indent=1,default=lambda v:v.item() if hasattr(v,'item') else str(v)); print('ok',M['counts'])
