"""Loads every result once; formatters and SI numbering shared by the manuscript and SI builders."""
import json,re,os
M=json.load(open('model_summary.json')); S=json.load(open('tim/summary.json')); L=M['light']; C23=json.load(open('cost23.json')) if os.path.exists('cost23.json') else None
DS=['ton_iot','unsw_nb15','edge_iiot']; N=dict(ton_iot='ToN-IoT',unsw_nb15='UNSW-NB15',edge_iiot='Edge-IIoTset'); T=['binary','multi']; TN=dict(binary='binary',multi='multi-class'); LN=dict(lgb='LightGBM',rf='Random Forest',xgb='XGBoost',et='ExtraTrees',prf='pruned Random Forest',mlp='MLP')
f1=lambda v:f'{v:.1f}'; f2=lambda v:f'{v:.2f}'; f3=lambda v:f'{v:.3f}'; f4=lambda v:f'{v:.4f}'
sg=lambda v,k=3:(f'{0:.{k}f}' if abs(v)<.5*10**-k else f'{v:+.{k}f}').replace('-','−'); ms=lambda d,k=3:f"{d['m']:.{k}f} ± {d['sd']:.{k}f}" if d['sd'] is not None else f"{d['m']:.{k}f}"
pf=lambda p:'<0.0001' if p<.0001 else ('<0.001' if p<.001 else f'{p:.3f}' if p<.995 else '1.00'); ci=lambda d,k=2:f"{d['med']:.{k}f} [{d['lo']:.{k}f}, {d['hi']:.{k}f}]"
rg=lambda a,k=2:f'{min(a):.{k}f} to {max(a):.{k}f}'
def ref(): 
    s=open('refs.txt').read(); r=re.split(r'\n?\[(\d+)\] ',s)[1:]; return {int(a):re.sub(r'\s+',' ',b).strip() for a,b in zip(r[::2],r[1::2])}
KEY=dict(ton=1,unsw=2,edge=3,lgbm=4,shap=5,kem=6,dsa=7,sharma=8,li=9,randika=11,rf=12,treeshap=13,ebrahimi=14,houda=15,rawajbeh=16,adebayo=17,kumar=18,saeed=19,arp=20,engelen=21,grin=22,booij=23,moustafa=24,unsweval=25,et=26,nb=27,gcm=28,hkdf=29,xgb=30,said=31,rodriguez=32,garcia=33,lara=34,tekin=35,mard=36,hanna=37,holgado=38,sakk=39,poudel=40,sakr=41,rassam=42,alduwayl=43,kostas=44,flood=45,warnecke=46,sommer=47,kapoor=48,dhooge=49,liu=50,taso=51,tasoe=52,m4=53,pqm4=54,yavuz=55,merkle=56,alkamali=57,chung=58,rfc4944=59,rp002=60,semtech=61,idmef=62,cbor=63,fast=64,treelite=65,krishna=66,alahmadi=67,holm=68,chaab=69)
SI=['hosts','devlog','fields','stamps','learn','tests','splits','fracs','rand','purge','groups','official','art','fresh','auc','drop','enc','tune','sweep','size','fixed','pc','mix','op','cost','batch','threads','queue','policy','loop','ops','variants','merkle','mem','ftest','fval','null','clus','interv','stab','perturb','xfaith','transfer','claims','capcpu','capmem','icount','ctree','topk','frames','capper','sauth','blin']
SF=['forest','rel','conf','reg','hist']
def st(k): assert k in SI,k; return f'Supplementary Table S{SI.index(k)+1}'
def sf(k): assert k in SF,k; return f'Supplementary Fig. S{SF.index(k)+1}'
det=lambda d,t,k,m='macro':M['det'][f'{d}|{t}|{k}'][m]
tst=lambda d,t,m='macro',vs='rf':next(x for x in M['dettest'] if (x['ds'],x['t'],x['mt'],x['vs'])==(d,t,m,vs))
ft=lambda d,t,vs,m='drop':next(x for x in M['faithtest'] if (x['ds'],x['t'],x['vs'],x['m'])==(d,t,vs,m))
lp=lambda d,t,m,b,mode='batched':S['s'][f'{d}_{t}']['loop'][f'{m}|{b}|{mode}']; tm=lambda d,t,k:S['s'][f'{d}_{t}'][k]
nodes=lambda d,t,k:{'lgb':M['sweep'][f'{d}|{t}|lgb|63'],'rf':M['sweep'][f'{d}|{t}|rf|None'],'xgb':M['sweep'][f'{d}|{t}|xgb|6']}[k]['nodes']
qs=lambda s,m,b,l,p,B,T_:next(x for x in S['queue'] if (x['s'],x['m'],x['bk'],x['lam'],x['pi'],x['B'],x['T'])==(s,m,b,l,p,B,T_))
op=lambda k:S['ops'][k]

# queue results: simulated with measured mixed-class batch times (agg7.py), in place of the straight line in agg_t.py
if os.path.exists('iot2.json'):
    for _z,_w in zip(S['queue'],json.load(open('iot2.json'))['queue7']):
        assert all(_z[q]==_w[q] for q in('s','m','bk','lam','pi','B','T')); _z['p'],_z['load']=_w['mixed'],_w['mixed_load']
