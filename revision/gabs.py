"""Draft graphical abstract, 2656 px wide and readable at 13 cm; every number is read from the result files. usage: gabs.py OUT.png"""
import sys; from data import *; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':6.5,'svg.fonttype':'none'})
I=json.load(open('iot.json')); F=I['frames']; INK='#1f1f1e'; MUT='#5f5e5a'; B,O,G='#257de0','#f47230','#00b894'
W,H=2656/519,1062/519; f=plt.figure(figsize=(W,H),dpi=519,facecolor='white')
f.text(.5,.945,'The price of one signed, explained intrusion alert',ha='center',va='center',fontsize=8.6,weight='bold',color=INK)
def ttl(x,a,b): f.text(x,.845,a,fontsize=7,weight='bold',color=INK,va='center'); f.text(x,.775,b,fontsize=6,color=MUT,va='center')
ttl(.03,'Time on one host core','ms per alert, ToN-IoT multi-class')
a=f.add_axes([.115,.25,.23,.44]); mx=0
for y,k in((1,'lgb'),(0,'xgb')):
    q=lp('ton_iot','multi',k,'OpenSSL'); v=[q['infer']['med'],q['shap']['med'],sum(q[z]['med'] for z in('canon','sign','encrypt','decrypt','verify'))]; x=0
    for w,c in zip(v,(G,B,O)): a.barh(y,w,left=x,color=c,height=.5,edgecolor='white',linewidth=1); x+=w
    a.text(x+.1,y,f"{q['total']['med']:.1f} ms",va='center',color=INK); mx=max(mx,x)
a.set_yticks([1,0],['LightGBM','XGBoost']); a.set_xlim(0,mx*1.3); a.set_ylim(-.5,1.5); a.set_xticks([]); a.tick_params(length=0,colors=INK); [s.set_visible(False) for s in a.spines.values()]
for x,c,t in((.03,G,'detect'),(.125,B,'explain'),(.23,O,'sign, verify')): f.patches.append(plt.Rectangle((x,.125),.014,.034,transform=f.transFigure,color=c)); f.text(x+.02,.142,t,va='center',fontsize=6,color=INK)
ttl(.39,'Size on a radio link','IEEE 802.15.4 frames')
a=f.add_axes([.505,.25,.125,.44]); n=[F['ecdsa']['zig'],F['mldsa']['zig']]; a.barh([1,0],n,color=[MUT,O],height=.5)
for y,v in zip((1,0),n): a.text(v+1,y,str(v),va='center',color=INK,weight='bold')
a.set_yticks([1,0],['ECDSA','ML-DSA-44\n(post-quantum)']); a.set_xlim(0,max(n)*1.25); a.set_ylim(-.5,1.5); a.set_xticks([]); a.tick_params(length=0,colors=INK); [s.set_visible(False) for s in a.spines.values()]
f.text(.39,.142,f"{F['ecdsa']['bytes']:,} against {F['mldsa']['bytes']:,} bytes",fontsize=6,va='center',color=INK)
ttl(.68,'Trust in the score','LightGBM multi-class macro-F1')
a=f.add_axes([.68,.25,.30,.44]); det=lambda d:M['det'][f'{d}|multi|lgb']['macro']['m']; Z=[('ToN-IoT, near-copies removed',det('ton_iot'),M['purge']['ton_iot|0.1']['multi|lgb|purged']['m']),('Edge-IIoTset, artefacts removed',det('edge_iiot'),M['art']['multi|drop11|lgb']['score']['m'])]
for y,(t,p,q) in zip((1,0),Z):
    a.annotate('',(q+.02,y-.08),(p-.02,y-.08),arrowprops=dict(arrowstyle='-|>',color=MUT,lw=1)); a.plot([p],[y-.08],'o',ms=5,color=MUT); a.plot([q],[y-.08],'o',ms=5,color=B); a.text(-.05,y+.27,t,fontsize=6,color=INK,va='center'); a.text(p,y-.36,f'{p:.2f}',ha='center',va='center',color=INK); a.text(q,y-.36,f'{q:.2f}',ha='center',va='center',color=INK,weight='bold')
a.set_xlim(-.05,1.05); a.set_ylim(-.6,1.5); a.axis('off')
f.text(.68,.142,'before and after stricter checks',fontsize=6,va='center',color=INK)
f.text(.5,.045,'Measured on a host computer; frames calculated from standard limits; no IoT device was used.',ha='center',va='center',fontsize=6,color=MUT)
f.savefig(sys.argv[1],dpi=519); import matplotlib.image as mi; z=mi.imread(sys.argv[1]).shape; assert z[1]>=1328 and z[0]>=531,z; print('graphical abstract',z[1],'x',z[0],'px')
