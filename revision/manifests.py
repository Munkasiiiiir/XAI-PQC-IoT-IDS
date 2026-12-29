"""Issue 42: split manifests. One gzip CSV per dataset with, for every retained row, the coarse and exact group IDs, and one with group -> fold for every seed; test folds and SHA-256 values in manifests/index.json."""
import gzip,hashlib,json,os,pickle
from core import *
os.makedirs('manifests',exist_ok=True); I={}
def put(name,df):
    b=df.to_csv(index=False).encode(); open('manifests/'+name,'wb').write(gzip.compress(b,9,mtime=0)); return dict(rows=len(df),sha256_csv=hashlib.sha256(b).hexdigest())
for ds in ['ton_iot','unsw_nb15','edge_iiot']:
    X,yb,ym,g,ge=pickle.load(open(ds+'.pkl','rb')); e=dict(rows=put(f'{ds}_rows.csv.gz',pd.DataFrame(dict(row=np.arange(len(g)),label=ym,coarse_group=g,exact_group=ge))))
    F={}; t={}; h={}
    for sd in SEEDS:
        a,T=split(ym,g,sd,folds=True); te=np.where(a[g]==T)[0]; F[f'seed_{sd}']=a; t[sd]=int(T); h[sd]=hashlib.sha256(te.astype('<i4').tobytes()).hexdigest()
        p=f'pred/idx_{ds}_{sd}.npy'
        if os.path.exists(p): assert np.array_equal(np.load(p),te),(ds,sd)
    e.update(folds=put(f'{ds}_group_folds.csv.gz',pd.DataFrame({'coarse_group':np.arange(g.max()+1),**F})),test_fold=t,test_rows_sha256=h); I[ds]=e; print(ds,e['rows'],t,flush=True)
json.dump(I,open('manifests/index.json','w'),indent=1)
