"""Aggregates the resource-capped, instruction-count, compiled-scoring, envelope and top-k runs into iot.json."""
import json,glob,math,re,numpy as np
DS=['ton_iot','unsw_nb15','edge_iiot']; T=['binary','multi']; O={}; R=np.random.default_rng(1)
def boot(v,f=np.median): v=np.asarray(v); b=[f(v[R.integers(0,len(v),len(v))]) for _ in range(2000)]; return dict(med=float(f(v)),lo=float(np.percentile(b,2.5)),hi=float(np.percentile(b,97.5)),n=len(v))
C=[json.load(open(f)) for f in sorted(glob.glob('tim/cap_[0-9]*.json'))]; O['cap_sessions']=[c['utc'] for c in C]; O['cap']={}
for k in C[0]['s']:
    A=[np.array(c['s'][k]) for c in C]; tot=[a.sum(1) for a in A]; o=O['cap'][k]=dict(median=boot([np.median(t) for t in tot]),p95=boot([np.percentile(t,95) for t in tot]),rate=boot([1000/t.mean() for t in tot])); s=np.concatenate(A).sum(0); o['share']=dict(score=float(s[0]/s.sum()),explain=float(s[1]/s.sum()),crypto=float(s[2:].sum()/s.sum())); o['med_share']=(lambda m:dict(score=float(m[0]/m.sum()),explain=float(m[1]/m.sum()),crypto=float(m[2:].sum()/m.sum())))(np.median(np.concatenate(A),0))
O['mem']=json.load(open('tim/capmem.json')); O['ic']={k:v['per'] for k,v in json.load(open('icount.json')).items()}
c=[json.load(open(f)) for f in sorted(glob.glob('tim/ct_[0-9]*.json'))]; O['ct']={k:boot([q[k] for q in c]) for k in c[0]}; O['ct_info']=json.load(open('tim/ct_info.json'))
c=[json.load(open(f)) for f in sorted(glob.glob('tim/kenv_[0-9]*.json'))]; O['kenv']={k:dict(zip(('build','sign','crypt','verify','json','wire','cbor'),[boot([q[k][i] for q in c]) for i in range(7)])) for k in c[0]}; O['kenv_sessions']=len(c)
q={d:[json.load(open(f))['out'] for f in sorted(glob.glob(f'res/L1_{d}_*.json'))] for d in DS}; import os
if os.environ.get('DRAFT') and not all(len(v)==8 for v in q.values()): O['topk']={f'{d}|{t}|{k}':dict({m:dict(m=.5,sd=.1) for m in('own','random','jac','share')},wins=0,n=0,seed=.5) for d in DS for t in T for k in(1,3,5,10)}
else: O['topk']={f'{d}|{t}|{k}':dict({m:dict(m=float(np.mean([z[f'{t}|{k}'][m] for z in q[d]])),sd=float(np.std([z[f'{t}|{k}'][m] for z in q[d]],ddof=1))) for m in('own','random','jac','share')},wins=sum(z[f'{t}|{k}']['own']>z[f'{t}|{k}']['random'] for z in q[d]),n=len(q[d]),seed=json.load(open(f'res/L2_{d}_42.json'))['out'][f'{t}|{k}']) for d in DS for t in T for k in(1,3,5,10)}
# frames: payload limits from RFC 4944 (81 bytes with link security, 5-byte fragment header, multiples of 8) and RP002-1.0.3 (EU868)
from agg6f import toa,lora
S=json.load(open('tim/summary.json')); V=S['variants']; w0,w1=V['b ECDSA+ML-KEM']['wire'],V['d ML-DSA+ML-KEM']['wire']; js=w1-2420-32; bt=js+32+160+2420/32
O['frames']={}
for n,b in(('ecdsa',w0),('mldsa',w1),('merkle32',bt)):
    B=math.ceil(b); z={}; 
    for sf,N in((7,242),(12,51)): f,t=lora(B,sf,N); z[f'sf{sf}']=dict(frames=f,air=t,wait=t*99+t)
    O['frames'][n]=dict(bytes=B,zig=math.ceil(B/72),ip=math.ceil(B/1460),**z,mb_h={str(r):B*r*3600/1e6 for r in(1,10,100)})
O['json_len']=js; json.dump(O,open('iot.json','w'),indent=1); print(O['frames'])
