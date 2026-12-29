"""Issue 23: alerted-class and all-class TreeSHAP cost against T*L*D^2, LightGBM models of every seed and setting (run on a quiet machine)."""
import gzip,json,glob,os,time,numpy as np,lightgbm as lgb
from treeslice import lslice
os.sched_setaffinity(0,{max(os.sched_getaffinity(0))}); K=dict(ton_iot=10,unsw_nb15=10,edge_iiot=15); J=[]
R=np.random.default_rng(0); fs=sorted(glob.glob('tim/s/*.txt.gz')); med=lambda f:(f(),np.median([(lambda t:(f(),time.perf_counter()-t)[1])(time.perf_counter()) for _ in range(3)]))[1]*1e3
for fi in R.permutation(fs):
    n=os.path.basename(fi)[:-7]; ds,t,sd=n.rsplit('_',2); sh=json.load(open(f'res/Z_{ds}_{sd}.json'))['out'][f'{t}|shape|lgb']; k=1 if t=='binary' else K[ds]; b=lgb.Booster(model_str=gzip.open(fi,'rt').read()); Z=np.load(f'tim/s/{n}.npy'); ph=b.predict(Z,num_threads=1); c=np.zeros(len(Z),int) if k==1 else ph.argmax(1); sl={q:lslice(b,k,q) for q in set(c)}
    ms_s=sum(med(lambda:s.predict(Z[c==q],pred_contrib=True,num_threads=1)) for q,s in sl.items())/len(Z); ms_a=med(lambda:b.predict(Z[:50],pred_contrib=True,num_threads=1))/50; x=sh['L']*sh['D']**2
    J.append(dict(ds=ds,t=t,seed=int(sd),T=sh['T'],L=sh['L'],D=sh['D'],x_slice=sh['T']/k*x,x_all=sh['T']*x,ms_slice=ms_s,ms_all=ms_a)); print(J[-1],flush=True)
r2=lambda a,b:float(np.corrcoef([r[a] for r in J],[r[b] for r in J])[0,1]**2)
json.dump(dict(rows=J,r2_slice=r2('x_slice','ms_slice'),r2_all=r2('x_all','ms_all')),open('cost23.json','w'))
