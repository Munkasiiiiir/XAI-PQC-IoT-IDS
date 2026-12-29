"""Instructions per alert and stage, x86-64 (Callgrind) and aarch64 (QEMU cortex-a72, OpenSSL limited to NEON). Per-alert cost = (count with N alerts - count with none)/N. Resumable: icount.json"""
import subprocess,re,json,os,itertools
from concurrent.futures import ThreadPoolExecutor
A=os.environ.get('RXIDS_ARM',os.path.expanduser('~/arm')); OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'icount.json'); os.chdir(A); R=json.load(open(OUT)) if os.path.exists(OUT) else {}
def cnt(arch,cmd,lib=None):
    e=dict(os.environ,OPENSSL_armcap='1',QEMU_LD_PREFIX='/usr/aarch64-linux-gnu')
    if arch=='x86': c=['valgrind','--tool=callgrind','--callgrind-out-file=/dev/null']+cmd; e['LD_LIBRARY_PATH']=A+'/l86'; p=r'Collected : (\d+)'
    else: c=['q/build/qemu-aarch64','-cpu','cortex-a72']+(['-E','LD_LIBRARY_PATH='+A+'/larm'] if lib else [])+['-plugin','./libinsn.so,inline=on','-d','plugin']+cmd; p=r'insns: (\d+)'
    r=subprocess.run(c,env=e,capture_output=True,text=True); q=re.findall(p,r.stderr+r.stdout); assert r.returncode==0 and q,(cmd,r.stderr[-400:]); s=re.search(r'sum (\S+)',r.stdout); return int(q[-1]),s and s[1]
J=[]
for d in sorted(os.listdir('d')):
    for k in('lgb','xgb'):
        for m in('infer','explain'):
            for a in('x86','arm'): J.append((f'{d}|{k}|{m}|{a}',a,lambda n,d=d,k=k,m=m,a=a:[f'./h_{k}.{a}',k,'d/'+d,m,str(n)],200,True))
L='600'
for o in('sign','verify'):
    for a in('x86','arm'):
        J.append((f'OpenSSL ML-DSA-44|{o}|{a}',a,lambda n,o=o,a=a:[f'./crypt.{a}','mldsa_'+o,str(n),L],1000,False)); J.append((f'ECDSA-P256|{o}|{a}',a,lambda n,o=o,a=a:[f'./crypt.{a}','ecdsa_'+o,str(n),L],1000,False)); J.append((f'Portable C ML-DSA-44|{o}|{a}',a,lambda n,o=o,a=a:[f'./pqc_c.{a}',o,str(n),L],1000,False))
    J.append((f'PQClean NEON ML-DSA-44|{o}|arm','arm',lambda n,o=o:['./pqc_neon.arm',o,str(n),L],1000,False))
for a in('x86','arm'):
    for o in('gcm_enc','gcm_dec'): J.append((f'AES-256-GCM 3 kB|{o}|{a}',a,lambda n,o=o,a=a:[f'./crypt.{a}',o,str(n),'3018'],1000,False))
def go(j):
    k,a,f,n,l=j
    if k in R: return
    z,_=cnt(a,f(0),l); t,s=cnt(a,f(n),l); R[k]=dict(per=(t-z)/n,n=n,sum=s); json.dump(R,open(OUT+'.tmp','w'),indent=1); os.replace(OUT+'.tmp',OUT); print(k,round(R[k]['per']/1e6,3),s,flush=True)
with ThreadPoolExecutor(2) as p: list(p.map(go,J[::-1]))
print('DONE')
