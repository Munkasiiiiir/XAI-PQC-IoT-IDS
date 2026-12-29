"""The alert loop on a limited core with short periods. usage: cap2.py SESSION (root, cgroup v1, idle machine).
quota|P|q : Linux CFS quota of q% with period P microseconds. The kernel refuses a quota below 1 ms, so 25% needs P >= 4 ms and 50% needs P >= 2 ms.
slice|P|q : a real-time task (hog.c) takes the core for (100-q)% of every period P, which also allows P = 1 ms.
full : no limit."""
import sys,os,json,pickle,time,subprocess
import cap; from cap import w,CG,pin,loop,pc
import numpy as np,pqc
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
CO=['full']+[f'quota|{P}|{q}' for q in(25,50) for P in(100000,10000,4000 if q==25 else 2000)]+[f'slice|{P}|{q}' for q in(25,50) for P in(100000,10000,1000)]
def main(sid,n=100):
    subprocess.run(['gcc','-O2','-o','tim/hog','hog.c'],check=True); pin(); core=str(max(os.sched_getaffinity(0))); r=np.random.default_rng(sid+7000); x=pqc.Pre(); aes=AESGCM(os.urandom(32)); out=dict(session=sid,utc=time.strftime('%FT%TZ',time.gmtime()),n=n,s={},stat={}); g=CG+'/cpu/rxcap2'; os.makedirs(g,exist_ok=True); w(g+'/cpu.cfs_quota_us',-1); w(g+'/cgroup.procs',os.getpid())
    st=lambda:{a:int(b) for a,b in(l.split() for l in open(g+'/cpu.stat'))}
    try:
        for f in r.permutation(sorted(os.listdir('tim/m'))):
            d=pickle.load(open('tim/m/'+f,'rb')); d.pop('prf',None); S5=r.choice(len(d['al']),n,replace=False)
            for k in r.permutation(['lgb','xgb']):
                for c in r.permutation(CO):
                    m,*z=c.split('|'); h=None; s0=st()
                    if m=='quota': P,q=map(int,z); w(g+'/cpu.cfs_period_us',P); w(g+'/cpu.cfs_quota_us',P*q//100)
                    if m=='slice': h=subprocess.Popen(['tim/hog',core]+z,stdout=subprocess.PIPE,preexec_fn=lambda:w(CG+'/cpu/cgroup.procs',os.getpid()))  # real-time tasks are not allowed inside the new group
                    if h: assert h.stdout.readline()==b'ready\n'
                    try: R=loop(d,k,S5,x,aes)
                    finally:
                        if h: h.kill(); h.wait()
                        w(g+'/cpu.cfs_quota_us',-1)
                    s1=st(); out['s'][f'{f[:-4]}|{k}|{c}']=np.round(R,5).tolist(); out['stat'][f'{f[:-4]}|{k}|{c}']={a:s1[a]-s0[a] for a in('nr_periods','nr_throttled','throttled_time')}
    finally: w(CG+'/cpu/cgroup.procs',os.getpid()); os.rmdir(g)
    json.dump(out,open(f'tim/capp_{sid:02d}.json','w')); print('session',sid,flush=True)
if __name__=='__main__': main(int(sys.argv[1]))
