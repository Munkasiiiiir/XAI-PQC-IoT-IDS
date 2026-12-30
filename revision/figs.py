"""Every figure in the paper and SI from model_summary.json and tim/summary.json. usage: figs.py OUTDIR"""
import json,sys,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
O=sys.argv[1]; M=json.load(open('model_summary.json')); S=json.load(open('tim/summary.json'))
B,R,A,G='#257de0','#f47230','#00b894','#8a8a8a'; INK='#191919'; SEC='#5c5c5c'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#bbbbbb','axes.labelcolor':INK,'xtick.color':SEC,'ytick.color':SEC,'axes.titlesize':9,'axes.titleweight':'bold','axes.titlelocation':'left','axes.grid':True,'grid.color':'#ececec','grid.linewidth':.6,'axes.axisbelow':True,'legend.frameon':False,'savefig.dpi':300})
DS=['ton_iot','unsw_nb15','edge_iiot']; N=dict(ton_iot='ToN-IoT',unsw_nb15='UNSW-NB15',edge_iiot='Edge-IIoTset'); LN=dict(lgb='LightGBM',rf='Random Forest',xgb='XGBoost')
def sv(f,n): f.savefig(f'{O}/{n}.png',bbox_inches='tight'); plt.close(f)
def fig1():
    o=S['s']['ton_iot_multi']['loop']['lgb|OpenSSL|batched']; x=S['s']['ton_iot_multi']['loop']['xgb|OpenSSL|batched']; t=lambda k:f"{o[k]['med']:.3f} / {x[k]['med']:.3f} ms"
    f,a=plt.subplots(figsize=(7.4,5.3)); a.axis('off'); a.set_xlim(0,120); a.set_ylim(0,100); a.grid(False); D,GX,C=12,53,103; WD,WG,WC=11,19,16.5
    for cx,w,ti,kk in((D,WD,'IoT devices','run nothing here;\nno keys'),(GX,WG,'Gateway-class detector node','ML-DSA-44 signing key; collector public key;\nclassifier and class slices'),(C,WC,'Collector (server)','ML-KEM-768 decapsulation key;\nnode verification key; model-hash list')):
        a.plot([cx,cx],[4,87],color='#cccccc',lw=1,ls=(0,(4,3)),zorder=0); a.add_patch(FancyBboxPatch((cx-w,87),2*w,12,boxstyle='round,pad=.3',fc='#eaf2fd',ec=B,lw=1)); a.text(cx,96,ti,ha='center',va='center',weight='bold',fontsize=7.8); a.text(cx,90.6,kk,ha='center',va='center',fontsize=5.9,color=SEC)
    def step(cx,w,y,tx,tm='',h=7.4): a.add_patch(FancyBboxPatch((cx-w,y-h/2),2*w,h,boxstyle='round,pad=.2',fc='white',ec='#bbbbbb',lw=.8)); a.text(cx-w+1,y+(1.6 if tm else 0),tx,ha='left',va='center',fontsize=6.6); tm and a.text(cx-w+3,y-1.9,tm,ha='left',va='center',fontsize=6.1,color=SEC)
    def arr(x0,x1,y,tx): a.annotate('',(x1,y),(x0,y),arrowprops=dict(arrowstyle='-|>',color=B,lw=1.2)); a.text((x0+x1)/2,y+1.2,tx,ha='center',va='bottom',fontsize=5.9,linespacing=1.3)
    v=S['variants']['d ML-DSA+ML-KEM']; m0,m1=GX+WG+.8,C-WC-.8
    a.text((m0+m1)/2,83.5,'Once per\nsession',ha='center',va='center',fontsize=6.6,weight='bold'); step(GX,WG,77,'Encapsulate, HKDF'); step(C,WC,77,'Decapsulate, HKDF'); arr(m0,m1,77,'1,088 B'); a.text((m0+m1)/2,74.6,f"{v['session']['med']:.3f} ms",ha='center',va='center',fontsize=5.9,color=SEC)
    a.plot([1,119],[70.5,70.5],color='#dddddd',lw=.8); a.text((m0+m1)/2,67.6,'Per alert',ha='center',fontsize=6.6,weight='bold'); arr(D+.5,GX-WG-.8,63,'traffic, as flow records')
    for y,tx,k in((63,'1  Score the flow','infer'),(53.5,'2  Explain the alerted class','shap'),(44,'3  Build the envelope','canon'),(34.5,'4  Sign, ML-DSA-44','sign'),(25,'5  Encrypt, AES-256-GCM','encrypt')): step(GX,WG,y,tx,t(k))
    w=S['s']['ton_iot_multi']['loop']['lgb|OpenSSL|wire']; arr(m0,m1,25,f'{w:,} B'); step(C,WC,25,'6  Decrypt',t('decrypt')); step(C,WC,15.5,'7  Verify, check schema, hash',t('verify')); step(C,WC,6,'Store; show to operator')
    sv(f,'fig1')
def fig2():
    f,ax=plt.subplots(1,3,figsize=(7.1,2.6))
    for a,d in zip(ax,DS):
        P=[]
        for k,vs,c,mk in(('lgb',['7','15','31','63','127','255'],B,'o'),('rf',['6','8','12','None'],R,'s'),('xgb',['3','6','9'],A,'^')):
            q=[M['sweep'][f'{d}|multi|{k}|{v}'] for v in vs]; x=[z['nodes'] for z in q]; y=[z['macro']['m'] for z in q]; a.plot(x,y,color=c,lw=1.6,marker=mk,ms=5,mec='white',mew=.8,label=LN[k]); P+=[(u,w) for u,w in zip(x,y)]
            i=vs.index({'lgb':'63','rf':'None','xgb':'6'}[k]); a.plot(x[i],y[i],mk,ms=9,mfc='none',mec=c,mew=1.1)
        P.sort(); best=-1; F=[]
        for u,w in P:
            if w>best: best=w; F.append((u,w))
        a.step([p[0] for p in F],[p[1] for p in F],where='post',color=G,lw=.9,ls=':',label='Pareto front' if d=='ton_iot' else None,zorder=0); a.set_xscale('log'); a.set_title(N[d]); a.set_xlabel('Tree nodes (log scale)')
    ax[0].set_ylabel('Multi-class macro-F1'); f.legend(*ax[0].get_legend_handles_labels(),loc='upper center',ncol=4,bbox_to_anchor=(.5,1.1)); f.tight_layout(); sv(f,'fig2')
def fig3():
    f,ax=plt.subplots(2,3,figsize=(7.1,4.2),sharey=True); RR=('0.01','0.03','0.05','0.1','0.2'); x=range(5)
    for j,d in enumerate(DS):
        for i,t in enumerate(('multi','binary')):
            a=ax[i,j]; q=[M['purge'][f'{d}|{r}'] for r in RR]
            for n,c,mk,lb in(('control',R,'s','Random subset, same size and class mix'),('purged',B,'o','Rows near a test row removed')):
                y=[z[f'{t}|lgb|{n}'] for z in q]; a.fill_between(x,[z['lo'] for z in y],[z['hi'] for z in y],color=c,alpha=.13,lw=0); a.plot(x,[z['m'] for z in y],color=c,marker=mk,ms=4.5,mec='white',mew=.7,lw=1.6,label=lb)
            a.set_ylim(0,1.03); a.set_xlim(-.3,4.3); a.set_xticks(list(x),[f"{r}\n{z['kept']['m']*100:.0f}%" for r,z in zip(RR,q)],fontsize=7)
            if i==0: a.set_title(N[d])
            else: a.set_xlabel('Removal distance r\n(training rows left, %)')
    ax[0,0].set_ylabel('Multi-class macro-F1'); ax[1,0].set_ylabel('Binary macro-F1'); f.legend(*ax[0,0].get_legend_handles_labels(),loc='upper center',ncol=2,bbox_to_anchor=(.5,1.05)); f.tight_layout(); sv(f,'fig3')
def fig4():
    f,ax=plt.subplots(1,3,figsize=(7.1,2.9),sharey=True); rows=[(m,b) for m in('lgb','xgb') for b in('classical','scalar C','OpenSSL','pqcrypto')]; nm={'classical':'ECDSA','scalar C':'ML-DSA-44, portable C','OpenSSL':'ML-DSA-44, OpenSSL','pqcrypto':'ML-DSA-44, pqcrypto'}
    yy=[0,1,2,3,4.7,5.7,6.7,7.7]
    for a,d in zip(ax,DS):
        for y,(m,b) in zip(yy,rows):
            o=S['s'][f'{d}_multi']['loop'][f'{m}|{b}|batched']; v=[o['infer']['med'],o['shap']['med'],o['crypto']['med']]; l=0
            for z,c,lb in zip(v,(A,B,R),('Scoring','Explanation (alerted class)','Envelope and cryptography')): a.barh(y,z,left=l,color=c,height=.72,edgecolor='white',lw=1,label=lb if y==0 and d=='ton_iot' else None); l+=z
            a.text(l+.15,y,f"{o['total']['med']:.1f}",va='center',fontsize=6.8,color=INK)
        a.set_title(N[d]); a.set_xlabel('ms per alert (median)'); a.set_xlim(0,13); a.grid(axis='y',visible=False)
    ax[0].set_yticks(yy,[('LightGBM  ' if m=='lgb' else 'XGBoost  ')+nm[b] for m,b in rows],fontsize=6.8); ax[0].invert_yaxis(); f.legend(*ax[0].get_legend_handles_labels(),loc='upper center',ncol=3,bbox_to_anchor=(.55,1.08)); f.tight_layout(); sv(f,'fig4')
def fig5():
    f,ax=plt.subplots(1,2,figsize=(7.1,2.9),sharey=True); K=[(d,t) for d in DS for t in('binary','multi')]; ST=[('random5','Random five features',A,'s'),('perm','Permutation top five',G,'v'),('gain','Gain top five',G,'D'),('globalshap','Global SHAP top five',R,'^'),('local',"Alert's own SHAP top five",B,'o')]
    for a,m,xl in zip(ax,('drop','logit'),('Fall in alerted-class probability','Fall in alerted-class raw score')):
        for i,(d,t) in enumerate(K):
            v=[M['faith'][f'{d}|{t}'][q][m]['m'] for q,*_ in ST]; a.plot([min(v),max(v)],[i,i],color='#dddddd',lw=1.2,zorder=1)
            for (q,lb,c,mk),z in zip(ST,v): a.plot(z,i,mk,color=c,ms=6.5 if q=='local' else 5,mec='white',mew=.7,label=lb if i==0 and m=='drop' else None,zorder=3 if q=='local' else 2)
        a.set_xlabel(xl); a.grid(axis='y',visible=False)
    ax[0].set_yticks(range(6),[f"{N[d]} {'binary' if t=='binary' else 'multi-class'}" for d,t in K]); ax[0].invert_yaxis(); f.legend(*ax[0].get_legend_handles_labels(),loc='upper center',ncol=3,bbox_to_anchor=(.5,1.15),fontsize=7.4); f.tight_layout(); sv(f,'fig5')
def s1():
    f,ax=plt.subplots(2,3,figsize=(6.6,5.6)); ax=ax.T.ravel(); A8=json.load(open('model_summary.json'))
    import glob
    for a,(d,t) in zip(ax,[(d,t) for d in DS for t in('binary','multi')]):
        r=sorted(M['rand'][f'{d}|{t}']['diffs']); m=sorted([json.load(open(g))['out'] for g in glob.glob(f'res/A_{d}_*.json')],key=lambda o:0); m=sorted(o[f'{t}|lgb']['macro']-o[f'{t}|rf']['macro'] for o in m)
        a.axvline(0,color='#999999',lw=.8); a.plot(m,range(len(m)),'o',color=B,ms=4,label='Eight reported splits' if a is ax[0] else None); a.plot(r,range(len(m)+1,len(m)+1+len(r)),'s',color=R,ms=3.6,label='Randomised-order splits' if a is ax[0] else None); a.set_yticks([]); a.set_title(f"{N[d]}, {'binary' if t=='binary' else 'multi-class'}",fontsize=8.5); a.locator_params(axis='x',nbins=4); a.tick_params(labelsize=7.5); a.spines['left'].set_visible(False); a.grid(axis='y',visible=False)
    f.supxlabel('LightGBM minus Random Forest, macro-F1',fontsize=8); f.legend(*ax[0].get_legend_handles_labels(),loc='upper center',ncol=2,bbox_to_anchor=(.5,1.03)); f.tight_layout(); sv(f,'figS1')
def s2():
    pr=M['op']['ton_iot|lgb'].get('prc'); f,ax=plt.subplots(2 if pr else 1,3,figsize=(6.6,6 if pr else 2.4),squeeze=False)
    for j,d in enumerate(DS):
        a=ax[0,j]; a.plot([0,1],[0,1],color='#bbbbbb',lw=.9,ls=':')
        for k,c,mk in(('lgb',B,'o'),('xgb',A,'^')):
            q=[r for r in M['op'][f'{d}|{k}']['rel'] if r[0]]; a.plot([r[1] for r in q],[r[2] for r in q],color=c,marker=mk,ms=4.5,mec='white',mew=.6,lw=1.5,label=LN[k])
            if pr: ax[1,j].plot(np.linspace(0,1,101),M['op'][f'{d}|{k}']['prc'],color=c,lw=1.6,ls='-' if k=='lgb' else '--'); ax[1,j].set_ylim(.8,1.005); ax[1,j].set_xlabel('Recall')
        a.set_title(N[d]); a.set_xlabel('Mean predicted probability')
    ax[0,0].set_ylabel('Observed attack share'); ax[0,0].legend(); 
    if pr: ax[1,0].set_ylabel('Precision (axis from 0.8)')
    f.tight_layout(); sv(f,'figS2')
def s3():
    from matplotlib.colors import LinearSegmentedColormap; cm=LinearSegmentedColormap.from_list('b',['#ffffff','#cce3fd','#84b9f3','#257de0','#0e3d7e'])
    f=plt.figure(figsize=(6.6,8.6),layout='constrained'); g=f.add_gridspec(2,2,height_ratios=[1,1.45]); ax=[f.add_subplot(g[0,0]),f.add_subplot(g[0,1]),f.add_subplot(g[1,:])]
    for a,d in zip(ax,DS):
        q=M['conf'][d]; m=np.array(q['m'])*100; n=len(m); im=a.imshow(m,cmap=cm,vmin=0,vmax=100); a.grid(False); c=[z.replace('_',' ') for z in q['classes']]; a.set_xticks(range(n),c,rotation=90,fontsize=7.5); a.set_yticks(range(n),c,fontsize=7.5); a.set_title(N[d]); a.set_xlabel('Predicted'); a.set_ylabel('True')
        for i in range(n):
            for j in range(n):
                if m[i,j]>=1: a.text(j,i,f'{m[i,j]:.0f}',ha='center',va='center',fontsize=7 if n<15 else 7.5,color='white' if m[i,j]>45 else INK)
    f.colorbar(im,ax=ax[2],shrink=.6,label='Share of the true class (%)'); sv(f,'figS3')
def s4():
    import os
    if not os.path.exists('cost23.json'): return
    q=json.load(open('cost23.json')); f,ax=plt.subplots(1,2,figsize=(6.6,3))
    for a,k,ti in zip(ax,('slice','all'),('Alerted class','All classes')):
        for d,c,mk in zip(DS,(B,R,A),('o','s','^')): p=[r for r in q['rows'] if r['ds']==d]; a.plot([r['x_'+k]/1e6 for r in p],[r['ms_'+k] for r in p],mk,color=c,ms=4.5,mec='white',mew=.5,label=N[d])
        a.set_title(f"{ti} (R² = {q['r2_'+k]:.2f})"); a.set_xlabel('Trees × leaves × depth² (millions)')
    ax[0].set_ylabel('TreeSHAP ms per alert'); ax[1].legend(loc='lower right'); ax[0].legend(loc='center right',bbox_to_anchor=(1,.69)); f.tight_layout(); sv(f,'figS4')
def s5():
    P=json.load(open('tim/pqc_00.json'))['diag']; f,ax=plt.subplots(1,2,figsize=(6.6,2.5)); ax[0].hist(P['wrapper'],bins=np.linspace(5.2,5.5,40),color=R); ax[0].set_title('pqcrypto 1.0.0'); ax[1].hist(P['scalar_c'],bins=40,color=B); ax[1].set_title('Portable C (PQClean)')
    for a in ax: a.set_xlabel('ML-DSA-44 signing time (ms)')
    ax[0].set_ylabel('Calls (of 1,000)'); f.tight_layout(); sv(f,'figS5')
def fig6():
    I=json.load(open('iot.json')); f,ax=plt.subplots(1,2,figsize=(7.1,3.1)); a=ax[0]; x=np.arange(3); q=(100,50,25)
    for i,(k,c,mk) in enumerate((('lgb',B,'o'),('xgb',A,'^'))):
        for d,ls in zip(DS,('-','--',':')): y=[I['cap'][f'{d}_multi|{k}|{z}']['rate']['med'] for z in q]; a.plot(x,y,color=c,ls=ls,marker=mk,ms=5,mec='white',mew=.7,lw=1.6,label=f'{LN[k]}, {N[d]}')
    a.set_xticks(x,['100%','50%','25%']); a.set_xlabel('Share of one core allowed'); a.set_ylabel('Alerts per second (sustained)'); a.set_ylim(0); a.legend(fontsize=6.4); a.set_title('CPU quota')
    a=ax[1]; y=0; ys=[]; lb=[]; g=lambda k:I['ic'][k]/1e6
    for d in DS:
        for k in('lgb','xgb'):
            for ar,nm in(('x86','x86-64'),('arm','aarch64')):
                v=[g(f'{d}_multi|{k}|infer|{ar}'),g(f'{d}_multi|{k}|explain|{ar}'),g(f'OpenSSL ML-DSA-44|sign|{ar}')+g(f'OpenSSL ML-DSA-44|verify|{ar}')]; l=0
                for z,c,la in zip(v,(A,B,R),('Scoring','Explanation (alerted class)','ML-DSA-44 sign and verify')): a.barh(y,z,left=l,color=c,height=.74,edgecolor='white',lw=.8,label=la if y==0 else None); l+=z
                a.text(l+.6,y,f'{l:.0f}',va='center',fontsize=6.3,color=INK); ys.append(y); lb.append(f'{N[d]}, {LN[k]}, {nm}'); y+=1
            y+=.25
        y+=.45
    a.set_yticks(ys,lb,fontsize=5.9); a.invert_yaxis(); a.grid(axis='y',visible=False); a.set_xlabel('Million instructions per alert'); a.set_xlim(0,55); a.set_title('Instruction counts',pad=16); a.legend(fontsize=6,loc='lower center',bbox_to_anchor=(.35,.985),ncol=3,columnspacing=.9,handlelength=1.1); f.tight_layout(); sv(f,'fig6')
for n in [fig1,fig2,fig3,fig4,fig5,fig6,s1,s2,s3,s4,s5]: n()
