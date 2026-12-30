"""Check the built files against each other and against the stored raw results. usage: verify.py MAIN.docx SI.docx"""
import sys,re,json,numpy as np,pandas as pd
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from data import N,DS
main,si=Document(sys.argv[1]),Document(sys.argv[2])
def blocks(d): return [Table(e,d) if e.tag.endswith('}tbl') else Paragraph(e,d) for e in d.element.body if e.tag.endswith(('}tbl','}p'))]
B=blocks(si); has=lambda p:bool(p._p.xpath('.//pic:pic')); tab={}; fig={}; note={}
for i,b in enumerate(B):
    if isinstance(b,Table): continue
    m=re.match(r'Supplementary Table S(\d+)\. (.+)',b.text)
    if m:
        t=next((x for x in B[i+1:i+4] if isinstance(x,Table)),None); assert t is not None and len(t.rows)>1,('no table under',m[0]); c=[c.text.strip() for r in t.rows[1:] for c in r.cells]; assert sum(map(bool,c))>.5*len(c) and '[pending]' not in c,('empty cells',m[0]); tab[int(m[1])]=len(t.rows)-1
    m=re.match(r'Supplementary Fig\. S(\d+)\. (.+)',b.text)
    if m: assert any(has(x) for x in B[max(0,i-2):i+2] if not isinstance(x,Table)),('no image',m[0]); fig[int(m[1])]=1
    m=re.match(r'Supplementary Note (\d+)\.? ?(.*)',b.text)
    if m and b.style.name.startswith('Heading'):
        w=0
        for x in B[i+1:]:
            if not isinstance(x,Table) and x.style.name.startswith('Heading'): break
            w+=0 if isinstance(x,Table) else len(x.text.split())
        assert w>30,('empty note',m[0]); note[int(m[1])]=w
assert sorted(tab)==list(range(1,54)) and sorted(fig)==list(range(1,6)) and sorted(note)==[1,2,3,4],(len(tab),sorted(fig),sorted(note))
def text(d): return '\n'.join([p.text for p in d.paragraphs]+[c.text for t in d.tables for r in t.rows for c in r.cells])
def refs(x):
    o=set()
    for w,l in re.findall(r'(?:Supplementary|Suppl\.) (Table|Fig\.|Note)s? ((?:S?\d+(?:, | and | to |–)?)+)',x):
        v=[int(n) for n in re.findall(r'\d+',l)]; o|={(w,n) for n in (range(v[0],v[1]+1) if (' to ' in l or '–' in l) and len(v)==2 else v)}
    return o
all_={('Table',i) for i in tab}|{('Fig.',i) for i in fig}|{('Note',i) for i in note}; rm=refs(text(main)); assert rm<=all_ and refs(text(si))<=all_,(rm-all_); miss=all_-rm; assert not miss,('never cited in the main text',miss)
for d in(main,si): assert '@@' not in text(d) and '[pending]' not in text(d)
mt=text(main); T={int(a) for a in re.findall(r'^Table (\d+)\.',mt,re.M)}; F={int(a) for a in re.findall(r'^Fig\. (\d+)\.',mt,re.M)}; t2=re.sub(r'(Supplementary|Suppl\.) (Table|Fig\.)s? S\d+','',mt); assert {int(a) for a in re.findall(r'\bTables? (\d+)',t2)}<=T and {int(a) for a in re.findall(r'\bFig\. (\d+)',t2)}<=F
bib={int(a) for a in re.findall(r'^\[(\d+)\] ',mt,re.M)}; assert bib==set(range(1,len(bib)+1))
sc=[b.text for b in B if not isinstance(b,Table) and re.match(r'Supplementary (Table|Fig\.) S\d+\. ',b.text)]; _n=r'(?i)\b(no|one|three|four|eight|twenty|\d+) (training|model) seeds?\b'; from seedcap import SI as _SI; ev=[r[1] for r in json.load(open('claims_extra.json'))]; assert len(ev)==3 and '@@T.det@@' in ev[0] and '@@F.faith@@' in ev[1] and ev[2]==f"Suppl. Table S{_SI.index('ops')+1}",ev   # the evidence that the seed count in the claims caption describes
cj=json.load(open('si_caps.json')); assert len(cj)==53 and all(re.search(_n,v) for v in cj.values()),[k for k,v in cj.items() if not re.search(_n,v)]; bad=[t[:40] for t in sc if not re.search(_n,t)]; assert len(sc)==58 and not bad,bad; _a=r'In \d+ of the \d+ random Edge-IIoTset splits.*?hardly changes their difference\.'; _x,_y=[[z[0] for b in q if not isinstance(b,Table) for z in[re.search(_a,b.text)] if z] for q in(blocks(Document(sys.argv[1])),B)]; assert len(_x)==len(_y)==1 and re.sub(r' \(seeds [^)]*\)','',_y[0])==_x[0],(_x,_y); print('left-out-class statement: Table 4 and Supplementary Table S9 agree')
print('seed count stated in all 58 captions of tables and figures')
print(f'supplement: {len(tab)} tables, {len(fig)} figures, {len(note)} notes; all {len(all_)} are cited in the main text and every reference resolves')
print(f'main text: {len(T)} tables, {len(F)} figures, {len(bib)} references')
# Table 4 recomputed from the stored predictions and row labels
def mf(y,p,n):   # an absent class counts as zero, as in the paper
    k=range(n); f=[]
    for c in k: tp=((y==c)&(p==c)).sum(); f.append(2*tp/max(1,(y==c).sum()+(p==c).sum()))
    return np.mean(f)
t4=[r for t in main.tables if len(t.columns)>7 and t.rows[0].cells[2].text=='Splits' for r in t.rows[1:]]; assert len(t4)==12,len(t4)
rows=[[c.text for c in r.cells] for r in t4]; n=0
for a,b in zip(rows[::2],rows[1::2]):
    ds={v:k for k,v in N.items()}[a[0]]; lab=pd.read_csv(f'manifests/{ds}_rows.csv.gz').label.astype(str); tk='binary' if a[1]=='binary' else 'multi'
    y=(lab.str.lower()!='normal').astype(int).to_numpy() if tk=='binary' else pd.factorize(lab,sort=True)[0]
    for r,K,I,ss in((a,'A','idx',[42,123,2024,7,13,19,2025,2026]),(b,'D','idxr',range(100,120))):
        for j,k in((3,'lgb'),(4,'rf'),(5,'xgb')):
            if r[j].strip() in('','–','-'): continue
            v=[mf(y[np.load(f'pred/{I}_{ds}_{s}.npy')],np.load(f'pred/{K}_{ds}_{s}_{tk}_{k}.npy'),y.max()+1) for s in ss]; w=f'{np.mean(v):.3f} ± {np.std(v,ddof=1):.3f}'; assert w==r[j],(ds,tk,k,K,w,r[j]); n+=1
print(f'Table 4: all {n} scores recomputed from pred/ and manifests/ match the manuscript')
ab=mt[mt.index('A gateway that raises'):].split('\n')[0]; assert len(ab.split())<=245; g={(r[0],r[1]):float(r[7]) for r in rows[::2]}
print(f'abstract: {len(ab.split())} words; reported-split adjusted p, multi-class:',{d:p for (d,t),p in g.items() if t!='binary'})
