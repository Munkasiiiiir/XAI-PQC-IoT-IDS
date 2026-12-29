"""Seed and session counts for every caption of the supplement, read from facts.json (facts.py) and mainnum/summary files. SEED[key] is added to the caption; UNDER lists the items whose results rest on fewer than eight training seeds."""
import json; from data import M,SI,DS
FA=json.load(open('facts.json')); _w=lambda n:{1:'One',3:'Three',4:'Four',8:'Eight',20:'Twenty'}.get(n,str(n)); _s=lambda n:f"{_w(n)} training seed{'s'*(n!=1)}"; ts=FA['timing_seed']; se=FA['sessions']
def ns(k,*jobs):
    v={n for j in jobs for n in FA['seeds'][k][j].values()}; assert len(v)==1,(k,v); return v.pop()
one=f'One training seed ({ts})'; no='No training seeds'
_art=sorted({v['score']['n'] for v in M['art'].values() if isinstance(v,dict) and 'score' in v}); assert _art==[4,8]
SEED=dict(hosts=f'{no}; the repeated fits use one seed ({ts})',devlog=f'{no}: record of changes',fields=f'{no}: file counts',stamps=f'{no}: file counts',learn=f"The same settings for all {_w(ns('tests','A')).lower()} training seeds",
 tests=_s(ns('tests','A')),splits=_s(ns('splits','A','B')),fracs=f"{_w(ns('fracs','A'))} reported and {_w(ns('fracs','D')).lower()} randomised splits",rand=f"{_w(ns('rand','D'))} training seeds; bootstrap over {_w(next(iter(M['boot'].values()))['n']).lower()}",purge=_s(ns('purge','C')),groups=_s(ns('groups','A')),official=_s(ns('official','E')),art=f"{_s(8)} for the 11 artefact fields, {_w(4).lower()} for the other three removals",fresh=f"{_s(ns('fresh','FS'))}; in the last column all give the same split",auc=f'{no}: computed on whole files',drop=_s(ns('drop','G','P','O')),enc=_s(ns('enc','I')),tune=_s(ns('tune','K')),sweep=_s(ns('sweep','H')),size=one,fixed=f"{_s(ns('fixed','A'))} for scores, one ({ts}) for times",pc=_s(ns('pc','A')),mix=_s(ns('mix','Q')),op=_s(ns('op','V')),
 cost=f"{one}, {se['ses']} timing sessions",batch=f"{one}, {se['ses']} timing sessions",threads=f"{one}, {se['thr']} timing sessions per thread count",queue=f"{one} for times, {_w(ns('op','V')).lower()} for alert rates",policy=f"{one} for times, {_w(ns('policy','V')).lower()} for alert rates",loop=f"{one}, {se['ses']} timing sessions",ops=f"{no}; {se['pqc']} timing sessions",variants=f"{no}; {se['pqc']} timing sessions",merkle=f"{no}; {se['pqc']} timing sessions",mem=f'{one}, one run',
 ftest=_s(ns('ftest','A')),fval=_s(ns('fval','A')),null=_s(ns('null','X')),clus=_s(ns('clus','X')),interv=one,stab=f"{_w(8)} model seeds on the split of seed {ts}; last column, {_w(ns('stab','X')).lower()} training seeds",perturb=_s(ns('perturb','X')),xfaith=_s(ns('xfaith','F','X')),transfer=_s(ns('transfer','T')),claims='Seeds as in the tables cited in each row',
 capcpu=f"{one}, {se['cap']} timing sessions",capmem=f'{one}, one run per limit',icount=f'{one}, one count per operation',ctree=f"{one}, {se['ct']} timing sessions",topk=f"{_s(ns('topk','L1'))} for explanation quality; one ({ts}) and {se['kenv']} timing sessions for bytes and times",frames=f'{no}: calculated from message sizes',capper=f"{one}, {se['capp']} timing sessions",sauth=f"{one}, {se['sauth']} timing sessions",blin=f"{one}, {se['blin']} timing sessions")
assert set(SEED)==set(SI)
UNDER=[k for k in SI if one.lower() in SEED[k].lower() and k!='hosts' or f'one ({ts})' in SEED[k] or k in('mix','art')]
NOSEED=[k for k in SI if SEED[k].startswith(no)]
def runs(ks):
    i=sorted(SI.index(k)+1 for k in ks); o=[]
    for x in i:
        if o and x==o[-1][1]+1: o[-1][1]=x
        else: o.append([x,x])
    return o
def cite(ks): return ', '.join(f'Supplementary Table S{a}' if a==b else f"Supplementary Tables S{a} {'and' if b==a+1 else 'to'} S{b}" for a,b in runs(ks))
FSEED=dict(forest=f"{_w(8)} reported and {_w(ns('rand','D')).lower()} randomised splits, one training seed each",rel=_s(ns('op','V')),conf=_s(ns('pc','A')),reg=None,hist=f'{no}; one timing session')
