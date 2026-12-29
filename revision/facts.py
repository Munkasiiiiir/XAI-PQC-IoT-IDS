"""Collects the counts, versions, settings and sizes that the supplement states, from stored files and from the code that used them -> facts.json. usage: facts.py"""
import os,json,re,glob,importlib,collections,pandas as pd
from sources import SRC
J=lambda f:json.load(open(f)); O={}; REG=J(os.environ.get('RXIDS_ROOT',os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/datasets/registry.json'); DS=['ton_iot','unsw_nb15','edge_iiot']
def code(f,rx): return re.search(rx,open(f).read())[1]
O['host']=J('host.json'); env=open('environment.txt').read(); v=lambda p:re.search(rf'(?mi)^{re.escape(p)}==(.+)$',env)[1]
O['versions']={p:v(p) for p in('lightgbm','xgboost','scikit-learn','shap','numpy','pandas','scipy','pqcrypto','cryptography','treelite')}; O['versions'].update(python=re.search(r'Python (\S+)',env)[1],os=re.search(r'OS: (.+)',env)[1],kernel='.'.join(re.search(r'Kernel: (\S+)',env)[1].split('.')[:2]),openssl=J('tim/pqc_00.json')['openssl'].split()[1],pqclean=re.search(r'PQClean: (\w{8})',env)[1],tl2cgen=re.search(r'tl2cgen-([\d.]+)-py',env)[1] if 'tl2cgen-' in env else v('tl2cgen'),valgrind=re.search(r'valgrind-(\d+\.\d+)',env)[1],qemu=re.search(r'version (\S+)',env[env.index('QEMU'):])[1])
O['rows']={d:dict(raw=REG[d]['rows_raw'],kept=REG[d]['rows_after_dedup'],features=REG[d]['n_features'],dropped=REG[d]['dropped_columns']) for d in DS}
O['attack_share']={d:float((pd.read_csv(f'manifests/{d}_rows.csv.gz').label.astype(str).str.lower()!='normal').mean()) for d in DS}
# seeds behind each supplementary table, from the result files that sources.py names
O['seeds']={}
for k,s in SRC.items():
    c=collections.defaultdict(lambda:collections.defaultdict(set))
    for g in s.split('|')[0].split():
        for f in glob.glob(g) if g.startswith('res/') else []:
            m=re.match(r'res/([A-Z]+\d?)_(ton_iot|unsw_nb15|edge_iiot)_(\d+)\.json',f)
            if m: c[m[1]][m[2]].add(int(m[3]))
    O['seeds'][k]={j:{d:len(z) for d,z in q.items()} for j,q in c.items()}
O['timing_seed']=int(code('tprep.py',r'def prep\(ds,t,sd=(\d+)\)')); n=lambda p:len(glob.glob(f'tim/{p}_[0-9]*.json')); O['sessions']={p:n(p) for p in('pqc','ses','base','af','cap','ct','kenv','capp','sauth','blin')}; O['sessions']['thr']=n('thr')//2
p=[J(f) for f in sorted(glob.glob('tim/pqc_*.json'))]; O['ops_calls']=sum(len(q['ops']['ML-DSA-44|openssl prebuilt|sign']) for q in p); O['variant_alerts']=sum(len(q['variants']['d ML-DSA+ML-KEM']['stages']) for q in p); O['diag_calls']=len(p[0]['diag']['wrapper'])
s=[J(f) for f in sorted(glob.glob('tim/ses_*.json'))]; O['loop_alerts']=sum(len(q['s']['ton_iot_multi']['loop']['lgb|OpenSSL|batched']) for q in s)
c=[J(f) for f in sorted(glob.glob('tim/cap_[0-9]*.json'))]; O['cap_alerts']=len(next(iter(c[0]['s'].values()))); O['cap_dates']=sorted({q['utc'][:10] for q in c}); O['capp_alerts']=len(next(iter(J('tim/capp_00.json')['s'].values()))); O['sauth_alerts']=len(J('tim/sauth_00.json')['fixed']['signed']); O['blin_draws']=len(next(iter(J('tim/blin_00.json')['s'].values())))
O['dates']={k:sorted({q['utc'][:10] for q in z}) for k,z in(('pqc',p),('ses',s),('base',[J(f) for f in glob.glob('tim/base_*.json')]))}
O['faith_alerts']=J('res/A_ton_iot_42.json')['out']['multi|faith']['n']; b=J('tim/base_00.json')['s']; O['base_alerts']={k:q['n_alerts'] for k,q in b.items()}
O['slice_maxdiff']=max(J(f)['check']['rf_slice_maxdiff'] for f in glob.glob('tim/prep_*.json')); O['native_vs_shap']=max(J(f)['check'][k] for f in glob.glob('tim/prep_*.json') for k in('lgb_native_vs_shap','xgb_native_vs_shap'))
O['queue_alerts']=int(code('agg7.py',r'sig,seed,n=(\d+)\)')); O['fit_sizes']=[int(x) for x in code('agg_t.py',r'B=np\.array\(\[([\d,]+)\]\)').split(',')]; O['mem_alerts']=int(code('cap.py',r'loop\(d,k,list\(range\((\d+)\)\)')); O['jacc_independent']=.2/(2-.2)
# learner settings, read from the estimators themselves
from models import make; from jobs import other
P={}
for k in('lgb','rf','xgb','et','prf','mlp'):
    z={}
    for t in('binary','multi'): m=make(k,t,0) if k in('lgb','rf','xgb') else other(k,t,0); m=m[-1] if k=='mlp' else m; q=m.get_params(); z[t]={a:q[a] for a in('n_estimators','num_leaves','learning_rate','subsample','colsample_bytree','class_weight','deterministic','force_row_wise','max_depth','max_features','min_samples_leaf','tree_method','hidden_layer_sizes','batch_size','max_iter','early_stopping') if a in q}
    P[k]=z
O['learners']=P; q=J('res/K_ton_iot_42.json')['out']; O['tuning']={k:q[f'binary|{k}']['configs'] for k in('lgb','rf','xgb','mlp')}; O['tuning_rows']=[J(f)['out']['n_cv_rows'] for f in sorted(glob.glob('res/K_*.json'))]
O['sizes']={}
for a in('512','768','1024'): m=importlib.import_module('pqcrypto.kem.ml_kem_'+a); O['sizes']['ML-KEM-'+a]=[m.PUBLIC_KEY_SIZE,m.CIPHERTEXT_SIZE]
for a in('44','65','87'): m=importlib.import_module('pqcrypto.sign.ml_dsa_'+a); O['sizes']['ML-DSA-'+a]=[m.PUBLIC_KEY_SIZE,m.SIGNATURE_SIZE]
# the separate implementation of the Edge-IIoTset split (earlier/)
a=J('earlier/results/artefact_features.json'); b=J('earlier/results/artefact_split_control.json')['summary']; W={}
for t,tt in(('binary','binary'),('multi','multiclass')):
    for k,kk in(('lgb','LightGBM'),('rf','RandomForest')):
        z=a['summary'][f'{tt}_{kk}']; W[f'{t}|{k}']=dict(full=z['with_artefacts']['macro_f1_mean'],same=b[f'{tt}_{kk}']['macro_f1_mean'],same_n=b[f'{tt}_{kk}']['n'],fresh=z['artefact_free']['macro_f1_mean'],fresh_n=sum(r['task'].startswith(tt[:5]) and r['model']==kk for r in a['runs']))
O['edge_other_code']=W
if __name__=='__main__': json.dump(O,open('facts.json','w'),indent=1,default=str)
