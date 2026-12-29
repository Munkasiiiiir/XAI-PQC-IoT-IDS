"""Timing summaries: median over sessions/alerts with session-block bootstrap 95% CI -> tim/summary.json; queue simulation (21), policy table (22)."""
import json,glob,numpy as np
from collections import defaultdict
P=[json.load(open(f)) for f in sorted(glob.glob('tim/pqc_*.json'))]; Ses=[json.load(open(f)) for f in sorted(glob.glob('tim/ses_*.json'))]
rng=np.random.default_rng(0); IX=rng.integers(0,len(P),(2000,len(P)))
def ci(bl):
    """bl: one array per session; pooled median and block bootstrap over sessions"""
    bl=[np.atleast_1d(np.asarray(b,float)) for b in bl]; v=np.concatenate(bl); n=len(bl[0])
    if all(len(b)==n for b in bl): M=np.stack(bl); bs=[np.median(M[i]) for i in IX]
    else: bs=[np.median(np.concatenate([bl[j] for j in i])) for i in IX]
    return dict(med=float(np.median(v)),lo=float(np.percentile(bs,2.5)),hi=float(np.percentile(bs,97.5)),mean=float(v.mean()),sd=float(v.std(ddof=1)) if len(v)>1 else 0,p95=float(np.percentile(v,95)),min=float(v.min()),max=float(v.max()),n=len(v),outliers=int((v>np.percentile(v,75)+3*(np.percentile(v,75)-np.percentile(v,25))).sum()))
O={'sessions':[(p['session'],p['utc']) for p in P],'sessions_ses':[(p['session'],p['utc']) for p in Ses],'host':P[0]['host']}
O['ops']={k:ci([p['ops'][k] for p in P]) for k in P[0]['ops']}
V={}
for k in P[0]['variants']:
    st=[np.array(p['variants'][k]['stages']) for p in P]; se=[np.array(p['variants'][k]['session']) for p in P]
    V[k]=dict(stages={n:ci([s[:,i] for s in st]) for i,n in enumerate(['canon','sign','encrypt','decrypt','verify'])},total=ci([s.sum(1) for s in st]),session=ci(se),wire=P[0]['variants'][k]['wire'],setup_wire=P[0]['variants'][k]['setup_wire'])
    V[k]['amort']={n:V[k]['total']['med']+V[k]['session']['med']/n for n in(1,100,10000)}
O['variants']=V
O['merkle']={B:dict(sign=ci([p['merkle'][B]['sign_per_alert'] for p in P]),verify=ci([p['merkle'][B]['verify'] for p in P]),proof=P[0]['merkle'][B]['proof_bytes']) for B in P[0]['merkle']}
O['envelope']=dict(json=ci([p['binary_envelope']['json_ms'] for p in P]),struct=ci([p['binary_envelope']['struct_ms'] for p in P]),json_bytes=P[0]['binary_envelope']['json_bytes'],struct_bytes=P[0]['binary_envelope']['struct_bytes'])
d=P[0]['diag']; w=np.array(d['wrapper']); c=np.array(d['scalar_c']); O['diag']={**{k:v for k,v in d.items() if not isinstance(v,list)},'w':[float(np.median(w)),float(w.std()),float(np.percentile(w,5)),float(np.percentile(w,95))],'c':[float(np.median(c)),float(c.std()),float(np.percentile(c,5)),float(np.percentile(c,95))]}
def paths(Ses):
    S={}
    for s in Ses[0]['s']:
        o={k:ci([x['s'][s][k] for x in Ses]) for k in Ses[0]['s'][s] if k!='loop'}; L={}
        for k in Ses[0]['s'][s]['loop']:
            q=[x['s'][s]['loop'][k] for x in Ses]
            if k.endswith('wire'): L[k]=int(np.median(q)); continue
            A=[np.array(z) for z in q]; L[k]={n:ci([a[:,i] for a in A]) for i,n in enumerate(['infer','shap','canon','sign','encrypt','decrypt','verify'])}; L[k]['total']=ci([a.sum(1) for a in A]); L[k]['crypto']=ci([a[:,2:].sum(1) for a in A])
        o['loop']=L; S[s]=o
    return S
S=paths(Ses)
_af=sorted(glob.glob('tim/af_[0-9]*.json'))
if _af: # item 11: Edge-IIoTset models without the artefact fields, timed in the same sessions as the originals
    _q=[json.load(open(f)) for f in _af]; O['af']=paths(_q); O['afinfo']=json.load(open('tim/af_info.json')); O['sessions_af']=[(p['session'],p['utc']) for p in _q]
_th=[json.load(open(f)) for f in sorted(glob.glob('tim/thr_*.json'))]
if _th: # item 7: batched against single with one and two threads
    O['thr']={f"{s}|{n}|{r}":dict(batch=ci([q['s'][s][r+'|batch'] for q in _th if q['threads']==n]),single=ci([q['s'][s][r+'|single'] for q in _th if q['threads']==n]),ratio=ci([q['s'][s][r+'|single']/q['s'][s][r+'|batch'] for q in _th if q['threads']==n])) for s in _th[0]['s'] for n in(1,2) for r in('slice|built-in','slice|shap','all|built-in','all|shap')}; O['sessions_thr']=len({q['session'] for q in _th})
O['s']=S; O['mem']=json.load(open('tim/mem.json')); O['prep']={f.split('prep_')[1][:-5]:json.load(open(f)) for f in glob.glob('tim/prep_*.json')}
BS=[json.load(open(f)) for f in sorted(glob.glob('tim/base_*.json'))]; O['base']={s:{q:ci([b['s'][s][q] for b in BS]) for q in BS[0]['s'][s] if '|' in q} for s in BS[0]['s']}; O['base_sessions']=[(b['session'],b['utc']) for b in BS]
# service model a+bB
for s in S:
    for m in('lgb','xgb'):
        B=np.array([1,8,32,128,200]); y=np.array([S[s][f'{m}|service_{b}']['med'] for b in B]); b,a=np.linalg.lstsq(np.c_[B,np.ones(5)]/y[:,None],np.ones(5),rcond=None)[0]; S[s][f'{m}|fit']=dict(a=float(a),b=float(b),r2=float(1-((y-a-b*B)**2).sum()/((y-y.mean())**2).sum()))
# queue simulation: single server, arrivals of alerts are Poisson thinned flows; every flow is also scored
V37=defaultdict(list)
for f in glob.glob('res/V_*.json'):
    j=json.load(open(f)); 
    for m in('lgb','xgb'): V37[j['dataset'],m].append(j['out'][f'{m}|fpr0.01'])
OP={k:(float(np.mean([v['tpr'] for v in q])),float(np.mean([v['fpr'] for v in q]))) for k,q in V37.items()}; O['op']={f'{k[0]}|{k[1]}':v for k,v in OP.items()}
def sim(lam,pi,tpr,fpr,B,T,a,b,inf,sig,seed,n=40000):
    """times in ms. One core does flow scoring (as background load), batched explanation, then per-alert crypto."""
    r=np.random.default_rng(seed); q=pi*tpr+(1-pi)*fpr; la=lam*q/1000; rho_bg=lam*inf/1000; sp=1/max(1e-9,1-rho_bg)   # slowdown by scoring load
    t=np.cumsum(r.exponential(1/la,n)); free=0.; L=np.empty(n); i=0
    while i<n:
        close=t[i]+T if B>1 else t[i]; j=i+1
        while j<n and j-i<B and t[j]<=close: j+=1
        ready=t[j-1] if j-i==B or B==1 else close
        st=max(ready,free); 
        # everything that arrived while waiting joins, up to B
        while j<n and j-i<B and t[j]<=st: j+=1
        k=j-i; e=st+(a+b*k)*sp; f=e+np.arange(1,k+1)*sig*sp; L[i:j]=f-t[i:j]; free=f[-1]; i=j
    L=L[n//10:]; return [float(x) for x in np.percentile(L,[50,95,99])],float(la*((a+b*B)/B+sig)*sp)
Q=[]
for s in ('ton_iot_multi','unsw_nb15_multi','edge_iiot_multi'):
    ds=s[:-6]
    for m in('lgb','xgb'):
        o=S[s]; a,b=max(o[f'{m}|fit']['a'],0),o[f'{m}|fit']['b']; inf=o[f'{m}|infer_200']['med']; tp,fp=OP[ds,m]
        for bk in('OpenSSL','pqcrypto','classical'):
            sig=o['loop'][f'{m}|{bk}|batched']['crypto']['med']
            for lam in(10,50,100,500):
                for pn,pi in(('1%',.01),('5%',.05),('dataset',{'ton_iot':.779,'unsw_nb15':.639,'edge_iiot':.845}[ds])):
                    for B,T in((1,0),(8,10),(8,50),(32,10),(32,50)):
                        q=pi*tp+(1-pi)*fp; load=lam*q/1000*((a+b*B)/B+sig)+lam*inf/1000
                        if lam*q/1000*(b+sig)+lam*inf/1000>=1: Q.append(dict(s=s,m=m,bk=bk,lam=lam,pi=pn,B=B,T=T,p=None,load=load)); continue
                        p,rho=sim(lam,pi,tp,fp,B,T,a,b,inf,sig,1,20000); Q.append(dict(s=s,m=m,bk=bk,lam=lam,pi=pn,B=B,T=T,p=p if load<1 or B>1 else None,load=load))
O['queue']=Q
# policy (22): ms per 1000 flows
Po=[]
for s in ('ton_iot_multi','unsw_nb15_multi','edge_iiot_multi'):
    ds=s[:-6]
    for m in('lgb','xgb'):
        o=S[s]; sl,al=o[f'{m}|slice_native']['med'],o[f'{m}|all_native']['med']; tp,fp=OP[ds,m]
        for pi in(.005,.01,.02,.05,.1,.5): n=1000*(pi*tp+(1-pi)*fp); Po.append(dict(s=s,m=m,pi=pi,alerts=n,precision=1000*pi*tp/n,flows_slice=1000*sl,alerts_slice=n*sl,alerts_all=n*al,flows_all=1000*al))
O['policy']=Po
json.dump(O,open('tim/summary.json','w'),indent=1)
if __name__=='__main__':
    f=lambda d:f"{d['med']:.3f}[{d['lo']:.3f},{d['hi']:.3f}]"
    for k,v in O['ops'].items():
        if '|sign' in k or 'caps' in k or 'verify' in k or 'exch' in k: print(k,f(v),'mean %.3f sd %.3f p95 %.3f'%(v['mean'],v['sd'],v['p95']))
    for k,v in V.items(): print(k,'total',f(v['total']),{a:round(b['med'],3) for a,b in v['stages'].items()},'session',f(v['session']),v['wire'],v['setup_wire'],{a:round(b,3) for a,b in v['amort'].items()})
    print({B:(f(v['sign']),f(v['verify']),v['proof']) for B,v in O['merkle'].items()}); print(f(O['envelope']['json']),f(O['envelope']['struct']),O['envelope']['json_bytes'],O['envelope']['struct_bytes'],O['diag'])
    for s,o in S.items():
        print('\n##',s); print({k:round(v['med'],4) for k,v in sorted(o.items()) if k!='loop' and 'med' in v}); print({m:o[m+'|fit'] for m in('lgb','xgb')})
        for k,v in sorted(o['loop'].items()): 
            if isinstance(v,dict): print('  ',k,f(v['total']),{a:round(b['med'],3) for a,b in v.items() if a!='total'})
    print(O['op']); print([q for q in Q if q['m']=='lgb' and q['bk']=='OpenSSL' and q['pi']!='dataset' and q['s']=='ton_iot_multi'][:20])
    print(O['prep'])
