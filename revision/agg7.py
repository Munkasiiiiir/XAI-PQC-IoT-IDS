"""Aggregates the short-period quota runs, session-only signing, the batch-size check and repeated feature vectors into iot2.json. Reads tim/summary.json (agg_t.py) and iot.json (agg6.py)."""
import json,glob,math,numpy as np,pandas as pd
from agg6f import toa,lora
DS=['ton_iot','unsw_nb15','edge_iiot']; T=['binary','multi']; O={}; R=np.random.default_rng(7); LD=lambda p:[json.load(open(f)) for f in sorted(glob.glob(f'tim/{p}_[0-9]*.json'))]
def boot(v,f=np.median): v=np.asarray(v,float); b=[f(v[R.integers(0,len(v),len(v))]) for _ in range(2000)]; return dict(med=float(f(v)),lo=float(np.percentile(b,2.5)),hi=float(np.percentile(b,97.5)),n=len(v))
S=json.load(open('tim/summary.json'))
# quota and slice periods
C=LD('capp'); O['capp_sessions']=[c['utc'] for c in C]; O['capp']={}
for k in C[0]['s']:
    t=[np.array(c['s'][k]).sum(1) for c in C]; O['capp'][k]=dict(median=boot([np.median(a) for a in t]),p95=boot([np.percentile(a,95) for a in t]),rate=boot([1000/a.mean() for a in t]))
# session-only signing
A=LD('sauth'); g=lambda k:[np.array(a['fixed'][k]) for a in A]; O['sauth']=dict(sessions=[a['utc'] for a in A],bytes={k:A[0][k+'_bytes'] for k in('signed','tagged','setup')},setup={n:boot([np.median(np.array(a['setup'])[:,i]) for a in A]) for i,n in enumerate(('node','collector'))},reject=[a['reject'] for a in A][0])
assert all(a['reject']['setup'][0]==a['reject']['setup'][1] and a['reject']['alert'][0]==a['reject']['alert'][1] and a['reject']['other_session'] and a['reject']['other_collector'] for a in A) and len({(a['signed_bytes'],a['tagged_bytes'],a['setup_bytes']) for a in A})==1
O['sauth']['setup']['both']=boot([np.median(np.array(a['setup']).sum(1)) for a in A])
for k in('signed','tagged'): O['sauth'][k]=dict(total=boot([np.median(x.sum(1)) for x in g(k)]),**{n:boot([np.median(x[:,i]) for x in g(k)]) for i,n in enumerate(('envelope','sign','encrypt','decrypt','verify'))})
O['sauth']['path']={k:dict(total=boot([np.median(np.array(a['s'][k]).sum(1)) for a in A]),crypto=boot([np.median(np.array(a['s'][k])[:,2:].sum(1)) for a in A])) for k in A[0]['s']}
O['frames7']={}
for n,b in(('tagged',O['sauth']['bytes']['tagged']),('setup',O['sauth']['bytes']['setup'])):
    z={}
    for sf,N in((7,242),(12,51)): f,t=lora(b,sf,N); z[f'sf{sf}']=dict(frames=f,air=t,wait=t*100)
    O['frames7'][n]=dict(bytes=b,zig=math.ceil(b/72),ip=math.ceil(b/1460),**z,mb_h={str(r):b*r*3600/1e6 for r in(1,10,100)})
# batch-size check of the linear model used by the queue simulation
B=LD('blin'); O['blin_sessions']=[b['utc'] for b in B]; SZ=(1,2,4,8,16,24,32,64,128,200); O['blin']={}
for d in DS:
    for t in T:
        for k in('lgb','xgb'):
            fit=S['s'][f'{d}_{t}'][f'{k}|fit']; a,b=max(fit['a'],0),fit['b']; o={'a':a,'b':b}
            for m in('same','mixed'):
                y=np.array([np.median([np.median(z['s'][f'{d}_{t}|{k}|{m}|{n}']) for z in B]) for n in SZ]); p=a+b*np.array(SZ); r2=lambda i:float(1-((y-p)[i]**2).sum()/((y-y[i].mean())[i]**2).sum()); i=np.array(SZ)<=32
                o[m]=dict(ms=y.tolist(),err=((p-y)/y).tolist(),r2=r2(np.ones(len(SZ),bool)),r2_32=r2(i),classes=[float(np.mean([np.mean(z['classes'][f'{d}_{t}|{k}|{m}|{n}']) for z in B])) for n in SZ])
            O['blin'][f'{d}_{t}|{k}']=o
O['sizes']=SZ
# the simulation again, with measured mixed-class batch times in place of the line. cost(k): time to explain k alerts
def sim(lam,pi,tpr,fpr,B,T,cost,inf,sig,seed,n=20000):
    r=np.random.default_rng(seed); q=pi*tpr+(1-pi)*fpr; la=lam*q/1000; sp=1/max(1e-9,1-lam*inf/1000); t=np.cumsum(r.exponential(1/la,n)); free=0.; L=np.empty(n); i=0
    while i<n:
        close=t[i]+T if B>1 else t[i]; j=i+1
        while j<n and j-i<B and t[j]<=close: j+=1
        st=max(t[j-1] if j-i==B or B==1 else close,free)
        while j<n and j-i<B and t[j]<=st: j+=1
        k=j-i; f=st+cost[k]*sp+np.arange(1,k+1)*sig*sp; L[i:j]=f-t[i:j]; free=f[-1]; i=j
    return [float(x) for x in np.percentile(L[n//10:],[50,95,99])]
OP={k:v for k,v in S['op'].items()}; Q=[]; worst=0
lin={(z['s'],z['m'],z['bk'],z['lam'],z['pi'],z['B'],z['T']):z for z in S['queue']}
for (s,m,bk,lam,pn,Bm,Tm),z in lin.items():
    ds=s[:-6]; o=S['s'][s]; f=O['blin'][f'{s}|{m}']; inf=o[f'{m}|infer_200']['med']; tp,fp=OP[f'{ds}|{m}']; pi={'1%':.01,'5%':.05,'dataset':{'ton_iot':.779,'unsw_nb15':.639,'edge_iiot':.845}[ds]}[pn]; sig=o['loop'][f'{m}|{bk}|batched']['crypto']['med']; q=pi*tp+(1-pi)*fp
    c={'line':[0]+[f['a']+f['b']*k for k in range(1,33)],'mixed':[0]+[float(np.interp(k,SZ,f['mixed']['ms'])) for k in range(1,33)]}; e=dict(s=s,m=m,bk=bk,lam=lam,pi=pn,B=Bm,T=Tm)
    for n_,v in c.items():
        load=lam*q/1000*(v[Bm]/Bm+sig)+lam*inf/1000; e[n_+'_load']=load; e[n_]=sim(lam,pi,tp,fp,Bm,Tm,v,inf,sig,1) if load<1 else None
    if e['line'] and z['p']: worst=max(worst,abs(e['line'][1]-z['p'][1])/z['p'][1])
    Q.append(e)
O['line_reproduces']=worst; O['queue7']=Q
def tally(n):
    G={}
    for z in Q: G.setdefault((z['s'],z['m'],z['bk'],z['lam'],z['pi']),{})[z['B'],z['T']]=z[n]
    G={k:v for k,v in G.items() if v[1,0]}; w=[k for k,v in G.items() if any(p and p[1]<v[1,0][1] for q,p in v.items() if q!=(1,0))]; return dict(cases=len(G),batch_wins=len(w),which=['|'.join(map(str,x)) for x in w])
O['tally']={n:tally(n) for n in('line','mixed')}
# repeated feature vectors
O['rep']={}
for d in DS: m=pd.read_csv(f'manifests/{d}_rows.csv.gz'); c=[x for x in m if 'exact' in x][0]; O['rep'][d]=dict(rows=len(m),repeat=int(len(m)-m[c].nunique()))
json.dump(O,open('iot2.json','w'),indent=1); print(O['rep'],O['line_reproduces'],{k:(v['cases'],v['batch_wins']) for k,v in O['tally'].items()})
