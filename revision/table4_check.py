"""Recompute every cell of Table 4, and the statements that rest on it, from the stored predictions, split files and row labels, and compare them with a built manuscript.
The scores, the corrected resampled t test (Nadeau and Bengio 2003) and the Holm step-down are written out here and do not use agg_m.py or an.py. usage: table4_check.py MAIN.docx [OUT.csv]
Reported rows: pred/idx_*.npy (split) and pred/A_*.npy (predictions), written by A_ in jobs.py. Random rows: pred/idxr_*.npy and pred/D_*.npy, written by D_ in jobs.py. Labels: manifests/*_rows.csv.gz."""
import sys,csv,json,math,re,glob,numpy as np,pandas as pd
from scipy.stats import t as Tdist
from docx import Document
DS={'ton_iot':'ToN-IoT','unsw_nb15':'UNSW-NB15','edge_iiot':'Edge-IIoTset'}; TK={'binary':'binary','multi':'multi-class'}; REP=[42,123,2024,7,13,19,2025,2026]; RND=list(range(100,120))
def f1s(y,p,n):
    c=np.bincount(y*n+p,minlength=n*n).reshape(n,n); tp=np.diag(c); d=c.sum(0)+c.sum(1); return np.where(d>0,2*tp/np.maximum(d,1),0.)
def test(d,ratio=.25):   # test rows / training rows = 0.2 / 0.8
    n=len(d); m=sum(d)/n; v=sum((x-m)**2 for x in d)/(n-1); se=math.sqrt((1/n+ratio)*v); q=Tdist.ppf(.975,n-1)*se; return m,m-q,m+q,2*Tdist.sf(abs(m)/se,n-1)
def holm(P):
    o=sorted(P,key=P.get); r={}; hi=0
    for i,k in enumerate(o): hi=max(hi,min(1,(len(o)-i)*P[k])); r[k]=hi
    return r
def bh(P):
    o=sorted(P,key=P.get,reverse=True); r={}; lo=1
    for i,k in enumerate(o): lo=min(lo,P[k]*len(o)/(len(o)-i)); r[k]=lo
    return r
V={}; F={}
for d in DS:
    lab=pd.read_csv(f'manifests/{d}_rows.csv.gz').label.astype(str); Y={'binary':(lab.str.lower()!='normal').to_numpy(int),'multi':pd.factorize(lab,sort=True)[0]}
    for w,K,I,S in(('Reported','A','idx',REP),('Random','D','idxr',RND)):
        for s in S:
            i=np.load(f'pred/{I}_{d}_{s}.npy')
            for t in TK:
                for k in('lgb','rf','xgb')[:3 if K=='A' else 2]: z=f1s(Y[t][i],np.load(f'pred/{K}_{d}_{s}_{t}_{k}.npy').astype(int),Y[t].max()+1); V.setdefault((d,t,w,k),[]).append(z.mean()); t=='binary' and F.setdefault((d,w,k),[]).append(z[1])
diff=lambda a,b:[x-y for x,y in zip(a,b)]; D={(d,t,w):diff(V[d,t,w,'lgb'],V[d,t,w,'rf']) for d in DS for t in TK for w in('Reported','Random')}; R={k:test(v) for k,v in D.items()}; FT={d:test(diff(F[d,'Reported','lgb'],F[d,'Reported','rf'])) for d in DS}
fam={k:v[3] for k,v in R.items() if k[2]=='Reported'}; fam.update({(d,'f1','Reported'):FT[d][3] for d in DS}); assert len(fam)==9; H=holm(fam); Q=bh(fam); H.update(holm({k:v[3] for k,v in R.items() if k[2]=='Random'}))
sg=lambda v,k=3:(f'{0:.{k}f}' if abs(v)<.5*10**-k else f'{v:+.{k}f}').replace('-','−'); pf=lambda p:'<0.0001' if p<1e-4 else '<0.001' if p<1e-3 else f'{p:.3f}' if p<.995 else '1.00'; ms=lambda v:f'{np.mean(v):.3f} ± {np.std(v,ddof=1):.3f}'
want={}; src={}
for d in DS:
    for t in TK:
        for w in('Reported','Random'): r=R[d,t,w]; want[d,t,w]=[ms(V[d,t,w,'lgb']),ms(V[d,t,w,'rf']),ms(V[d,t,w,'xgb']) if w=='Reported' else '–',f'{sg(r[0])} [{sg(r[1])}, {sg(r[2])}]',pf(H[d,t,w])]; K,I=('A','idx') if w=='Reported' else ('D','idxr'); src[d,t,w]=(f'pred/{I}_{d}_*.npy',f'pred/{K}_{d}_*_{t}_*.npy',f'res/{K}_{d}_*.json',f'jobs.py, {K}_')
doc=Document(sys.argv[1]); tab=[r for q in doc.tables if len(q.columns)==8 and q.rows[0].cells[2].text=='Splits' for r in q.rows[1:]]; assert len(tab)==12; keys=[(d,t,w) for d in DS for t in TK for w in('Reported','Random')]; bad=0
for k,r in zip(keys,tab):
    c=[x.text for x in r.cells]; assert c[2]==k[2]; ok=c[3:]==want[k]; bad+=not ok; print(('ok  ' if ok else 'BAD ')+f'{DS[k[0]]}, {TK[k[1]]}, {k[2]}',c[3:] if ok else (c[3:],want[k]),'|',src[k][1],'|',src[k][3])
if len(sys.argv)>2:
    o=csv.writer(open(sys.argv[2],'w',newline='')); o.writerow('dataset task splits n lightgbm random_forest xgboost difference ci_low ci_high p p_holm split_files prediction_files result_files script'.split())
    for k in keys: r=R[k]; o.writerow([DS[k[0]],TK[k[1]],k[2],len(D[k]),*want[k][:3],*[f'{x:.6f}' for x in r],f'{H[k]:.6f}',*src[k]])
# statements that rest on Table 4
tx='\n'.join([p.text for p in doc.paragraphs]+[c.text for q in doc.tables for r in q.rows for c in r.cells]); M='multi'; A=lambda d,w='Reported':R[d,M,w]; h=lambda d,w='Reported':H[d,M,w]
def say(s):
    global bad; ok=s in tx; bad+=not ok; print('ok  ' if ok else 'BAD ','text:',s)
f2=lambda d:f"{np.mean(V[d,M,'Reported','lgb']):.2f}"; say(f"macro-F1 was {f2('ton_iot')}, {f2('unsw_nb15')} and {f2('edge_iiot')} on eight")
say(f"The gap was {sg(A('ton_iot')[0])} on ToN-IoT and {sg(A('edge_iiot')[0])} on Edge-IIoTset"); say(f"(adjusted p = {pf(h('ton_iot'))} and {pf(h('edge_iiot'))})"); say(f"the gap was {sg(A('unsw_nb15')[0])}, which did not reach significance after correction (adjusted p = {pf(h('unsw_nb15'))}; {pf(Q['unsw_nb15',M,'Reported'])} with")
say(f"Random Forest scored {-R['edge_iiot','binary','Reported'][0]:.3f} higher on Edge-IIoTset"); say(f"binary F1 on UNSW-NB15 ({sg(-FT['unsw_nb15'][0],4)}, adjusted p = {pf(H['unsw_nb15','f1','Reported'])})")
say(f"{sg(A('ton_iot')[0])}, {sg(A('edge_iiot')[0])}; adjusted p = {pf(h('ton_iot'))}, {pf(h('edge_iiot'))}. Random: {sg(A('ton_iot','Random')[0])}, {sg(A('edge_iiot','Random')[0])}; {pf(h('ton_iot','Random'))}, {pf(h('edge_iiot','Random'))}"); say(f"{sg(A('unsw_nb15')[0])}; adjusted p = {pf(h('unsw_nb15'))}. Random: {sg(A('unsw_nb15','Random')[0])}; {pf(h('unsw_nb15','Random'))}")
wn={d:sum(x>0 for x in D[d,M,'Random']) for d in DS}; say(f"scored higher on {wn['ton_iot']}, {wn['edge_iiot']} and {wn['unsw_nb15']} of the 20 new splits"); say(f"(unadjusted p = {pf(R['edge_iiot','binary','Random'][3])};")
def is_(s,c):
    global bad; bad+=not c; print('ok  ' if c else 'BAD ','fact:',s)
is_('LightGBM ahead on every reported seed, multi-class, all datasets',all(min(D[d,M,'Reported'])>0 for d in DS)); is_('no binary macro-F1 difference significant',all(H[d,'binary',w]>.05 for d in DS for w in('Reported','Random')))
is_('reported: significant on ToN-IoT and Edge-IIoTset only',[h(d)<.05 for d in DS]==[True,False,True]); is_('random: significant on UNSW-NB15 only',[h(d,'Random')<.05 for d in DS]==[False,True,False])
K={(d,t):[json.load(open(f))['out'] for f in sorted(glob.glob(f'res/K_{d}_*.json'))] for d in DS for t in TK}; kt=holm({k:test([o[f'{k[1]}|lgb']['test']-o[f'{k[1]}|rf']['test'] for o in v])[3] for k,v in K.items()}); is_('tuned: significant on Edge-IIoTset multi-class only',[kt[d,M]<.05 for d in DS]==[False,False,True]); is_('no dataset significant under all three conditions',not any(h(d)<.05 and h(d,'Random')<.05 and kt[d,M]<.05 for d in DS))
# Conclusion, 'two of the three datasets': res/C_*.json (near-duplicates) and res/F_*.json (artefact fields)
ma=json.load(open('model_summary.json')); pu=lambda d,q:ma['purge'][f'{d}|0.1'][f'multi|lgb|{q}']['m']; is_(f"near-duplicate removal against control: ToN-IoT {pu('ton_iot','purged'):.2f} / {pu('ton_iot','control'):.2f}, UNSW-NB15 {pu('unsw_nb15','purged'):.2f} / {pu('unsw_nb15','control'):.2f}; Edge-IIoTset without artefact fields {ma['art']['multi|drop11|lgb']['score']['m']:.2f}",pu('ton_iot','control')-pu('ton_iot','purged')>.3 and abs(pu('unsw_nb15','control')-pu('unsw_nb15','purged'))<.05 and ma['art']['multi|drop11|lgb']['delta']['m']<-.3)
# Table 12, explanation rows: res/A_*.json (A_ and faith in jobs.py) and tim/ses_*.json (tses.py)
P={}; m0={}
for d in DS:
    J=[json.load(open(f'res/A_{d}_{s}.json'))['out'] for s in REP]
    for t in TK:
        for q in('random5','gain','perm','globalshap'): r=test([o[f'{t}|faith']['local']['drop']-o[f'{t}|faith'][q]['drop'] for o in J]); P[d,t,q]=r[3]; m0[d,t,q]=r[0]
Z=holm(P); w5=[(d,t) for d in DS for t in TK if m0[d,t,'random5']>0 and Z[d,t,'random5']<.05]; is_(f'own top five beats random five in {len(w5)} of 6 settings (exception: {[k for k in m0 if k[2]=="random5" and k[:2] not in w5]})',len(w5)==5 and 'five of six settings' in tx)
ses=[json.load(open(f))['s'] for f in sorted(glob.glob('tim/ses_*.json'))]
for k,nm in(('lgb','LightGBM'),('xgb','XGBoost')):
    x=[]
    for d in DS:
        for t in TK: a=np.concatenate([np.array(s[f'{d}_{t}']['loop'][f'{k}|OpenSSL|batched']) for s in ses]); x.append(np.median(a[:,1])/np.median(a.sum(1))*100)   # medians over all alerts, as in Table 8
    is_(f'{nm}: explanation {min(x):.0f} to {max(x):.0f}% of the path',f'{min(x):.0f} to {max(x):.0f}% ({nm})' in tx)
print('all agree' if not bad else f'{bad} DISAGREE'); sys.exit(bad>0)
