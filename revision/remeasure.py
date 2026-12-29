"""Measure again and compare with the stored values. Needs RXIDS_PQ, prepare_data.py and tprep.py; run on an idle machine.
usage: remeasure.py time | mem   (time: one new session of the timed loop, Table 8. mem: the memory-limit runs, Table 10; needs root and cgroup v1). Stored files are not changed."""
import sys,os,json,subprocess,shutil,numpy as np
DS=('ton_iot','unsw_nb15','edge_iiot'); CK=[(d,t) for d in DS for t in('binary','multi')]
if sys.argv[1]=='time':
    os.makedirs('tim/m',exist_ok=True); subprocess.run([sys.executable,'tses.py','90'],check=True,env=dict(os.environ,RXO='again')); N=json.load(open('tim/again_90.json'))['s']; S=json.load(open('tim/summary.json'))['s']; R=[]
    for d,t in CK:
        for k in('lgb','xgb'):
            for b,m in(('classical','batched'),('scalar C','batched'),('OpenSSL','batched'),('pqcrypto','batched'),('OpenSSL','single')):
                n=float(np.median(np.array(N[f'{d}_{t}']['loop'][f'{k}|{b}|{m}']).sum(1))); s=S[f'{d}_{t}']['loop'][f'{k}|{b}|{m}']['total']['med']; R.append(n/s); print(f'{d} {t} {k} {b} {m}: {n:.2f} ms, stored {s:.2f}, ratio {n/s:.2f}')
    ex=lambda k:[(lambda a:(a[1],a[2:].sum()))(np.median(np.array(N[f'{d}_{t}']['loop'][f'{k}|OpenSSL|batched']),0)) for d,t in CK]
    print(f'{len(R)} cells: median ratio {np.median(R):.2f}, range {min(R):.2f} to {max(R):.2f}'); print('explanation larger than cryptography, of six settings: LightGBM',sum(a>b for a,b in ex('lgb')),'XGBoost',sum(a>b for a,b in ex('xgb'))); os.remove('tim/again_90.json')
else:
    shutil.copy('tim/capmem.json','tim/capmem_stored.json'); a=json.load(open('tim/capmem_stored.json')); subprocess.run([sys.executable,'cap.py','mem'],check=True); os.rename('tim/capmem.json','tim/capmem_again.json'); os.rename('tim/capmem_stored.json','tim/capmem.json'); b=json.load(open('tim/capmem_again.json')); bad=0
    for d,t in CK:
        for k in('lgb','xgb','prf','rf'):
            f=lambda o:next((c for c in(256,512,1024,2048) if o[f'{d}_{t}|{k}|{c}']['ok']),None); p=lambda o:o[f'{d}_{t}|{k}|None'].get('peak'); same=f(a)==f(b); bad+=not same; print(f"{d} {t} {k}: smallest limit {f(b)} MB, stored {f(a)}; peak {p(b) or 0:,.0f} MB, stored {p(a) or 0:,.0f}{'' if same else '  <- DIFFERENT'}")
    print(f'24 cells, {bad} differ')
