"""Compare the current splits with those made by the earlier code (commit a6f1a11c, co-author's fork, src/harness.py), and refit LightGBM and Random Forest with that code.
usage: split_lineage.py [splits|fits]     (writes split_lineage.json; fits resumes)
The earlier code and its stored scores are in earlier/ (see earlier/README.md)."""
import sys,os,json,importlib.util,numpy as np
import core
from core import *
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'earlier'); sp=importlib.util.spec_from_file_location('fork_harness',F+'/src/harness.py'); H=importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
O='split_lineage.json'; R=json.load(open(O)) if os.path.exists(O) else dict(code='a6f1a11c53257a98364718b3bc811dca904d7065',splits={},fits={})
if sys.argv[1]=='splits':
    for ds in('ton_iot','unsw_nb15','edge_iiot'):
        X,yb,ym=frame(ds); g=key(X); k=H.coarse_group_keys(X); kc=pd.factorize(k)[0]
        for s in SEEDS:
            tr,te,dist,fr=split(ym,g,s); a,b,f,frac,ng=H.grouped_folds(ym,k,s); A,B=set(te.tolist()),set(b.tolist())
            R['splits'][f'{ds}|{s}']=dict(groups_now=int(g.max()+1),groups_then=int(ng),same_partition=bool((g==kc).all()),test_now=len(A),test_then=len(B),shared=len(A&B),identical=A==B); print(ds,s,R['splits'][f'{ds}|{s}'],flush=True)
else:
    R['n_fits']=21
    from sklearn.metrics import f1_score
    J=json.load(open(F+'/results/findings_all.json')); nm=dict(lgb='LightGBM',rf='RandomForest'); H.THREADS=2; pd.set_option('future.infer_string',False)   # that code expects the object string type of pandas 2; with pandas 3 it would skip the text-to-number step
    for m,t,ss in(('lgb','multiclass',(42,123,7)),('lgb','binary',(42,123,7)),('rf','multiclass',(42,))):
        for ds in('ton_iot','unsw_nb15','edge_iiot'):
            for s in ss:
                q=f'{ds}|{t}|{m}|{s}'
                if q in R['fits']: continue
                d=H.prepare_split(get_adapter(ds),s); a='bin' if t=='binary' else 'multi'
                M=H.build_model(dict(lgb='lgbm',rf='rf')[m],t,s); M.fit(d['X_train'],d[f'y_{a}_train']); f=f1_score(d[f'y_{a}_test'],M.predict(d['X_test']),average='macro'); old=J[ds]['by_task_model'][f'{t}/{nm[m]}']['macro_f1']['by_seed'][str(s)]
                R['fits'][q]=dict(refit=round(float(f),4),stored=old); print(q,R['fits'][q],flush=True); json.dump(R,open(O,'w'),indent=1)
json.dump(R,open(O,'w'),indent=1)
