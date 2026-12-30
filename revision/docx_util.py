"""Small layer over python-docx: rich text ([@key] citations, *italic*, **bold**), figures, captions, tables."""
import re
from docx import Document
from docx.shared import Pt,Cm,RGBColor,Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement as OE
class Doc:
    def __init__(s,refs=None,linenum=False):
        s.d=Document(); s.refs=refs or {}; s.order=[]; e=s.d.sections[0]; e.page_width,e.page_height=Cm(21),Cm(29.7); e.left_margin=e.right_margin=Cm(2.2); e.top_margin=e.bottom_margin=Cm(2.2)
        n=s.d.styles['Normal']; n.font.name='Times New Roman'; n.element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman'); n.font.size=Pt(11); n.paragraph_format.space_after=Pt(6); n.paragraph_format.line_spacing=1.15
        for i,z in((1,14),(2,12),(3,11)): h=s.d.styles[f'Heading {i}']; h.font.name='Arial'; h.element.rPr.rFonts.set(qn('w:eastAsia'),'Arial'); h.element.rPr.rFonts.set(qn('w:ascii'),'Arial'); h.element.rPr.rFonts.set(qn('w:hAnsi'),'Arial'); h.font.size=Pt(z); h.font.bold=True; h.font.color.rgb=RGBColor(0,0,0); h.paragraph_format.space_before=Pt(12 if i<3 else 8); h.paragraph_format.space_after=Pt(4); h.paragraph_format.keep_with_next=True
        p=e.footer.paragraphs[0]; p.alignment=AL.CENTER; r=p.add_run()
        for t,x in(('begin',None),(None,'PAGE'),('end',None)):
            if t: q=OE('w:fldChar'); q.set(qn('w:fldCharType'),t)
            else: q=OE('w:instrText'); q.text=x
            r._r.append(q)
    def cite(s,ks):
        o=[]
        for k in ks.split(','):
            k=k.strip(); assert k in s.refs,k
            if k not in s.order: s.order.append(k)
            o.append(s.order.index(k)+1)
        o=sorted(o); out=[]; i=0
        while i<len(o):
            j=i
            while j+1<len(o) and o[j+1]==o[j]+1: j+=1
            out.append(str(o[i]) if i==j else (f'{o[i]},{o[j]}' if j==i+1 else f'{o[i]}–{o[j]}')); i=j+1
        return ','.join(out)
    def rich(s,p,t,size=None):
        t=re.sub(r"(?<=[\w)])'(?=\w|[\s,.;:)]|$)",'’',t)
        for a in re.split(r'(\[@[^\]]+\]|\*\*[^*]+\*\*|\*[^*]+\*)',t):
            if not a: continue
            if a.startswith('[@'): t0=p.text; r=p.add_run(('' if not t0 or t0[-1] in ' (' else ' ')+'['+s.cite(a[2:-1])+']')
            elif a.startswith('**'): r=p.add_run(a[2:-2]); r.bold=True
            elif a.startswith('*') and len(a)>2: r=p.add_run(a[1:-1]); r.italic=True
            else: r=p.add_run(a)
            if size: r.font.size=Pt(size)
        return p
    def h(s,t,l=1): return s.d.add_heading(t,l)
    def p(s,t,size=None,after=None,keep=False,align=None):
        p=s.d.add_paragraph(); s.rich(p,t,size); 
        if after is not None: p.paragraph_format.space_after=Pt(after)
        if keep: p.paragraph_format.keep_with_next=True
        if align: p.alignment=align
        return p
    def fig(s,f,cap,w=16.4): q=s.d.add_paragraph(); q.alignment=AL.CENTER; q.paragraph_format.keep_with_next=True; q.add_run().add_picture(f,width=Cm(w)); s.p(cap,9.5,10)
    def table(s,cap,head,rows,widths=None,size=8,note=None,indent=()):
        s.p(cap,9.5,3,keep=True); t=s.d.add_table(rows=1,cols=len(head)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=widths is None
        W=s.d.sections[-1]; tot=(W.page_width-W.left_margin-W.right_margin)/360000
        if not widths:
            cl=lambda x:re.sub(r'\*','',str(x)); u=.0175*size*1.12
            word=lambda x,b=False:max(len(q) for q in re.split(r'[\s]',cl(x)))*(1.12 if b else 1)
            mn=[max([word(head[i],True)]+[word(r[i]) for r in rows])*u*(1.05 if size>7 else 1.1)+.25 for i in range(len(head))]; mx=[max([len(cl(head[i]))*.6]+[min(len(cl(r[i])),70) for r in rows])*u*.95+.25 for i in range(len(head))]
            mx=[max(p,q) for p,q in zip(mn,mx)]; sm=sum(mn); ex=sum(mx)-sm
            widths=[m*tot/sm for m in mn] if sm>=tot else ([m+(x-m)*(tot-sm)/ex for m,x in zip(mn,mx)] if sum(mx)>tot else mx)
        t.autofit=False
        for i,w in enumerate(widths): t.columns[i].width=Cm(w)
        def cell(c,x,b=False,i=0):
            c.width=Cm(widths[i]); p=c.paragraphs[0]; p.paragraph_format.space_after=Pt(0); p.paragraph_format.line_spacing=1.0; s.rich(p,str(x),size)
            if i in indent: p.paragraph_format.left_indent=Cm(.35)
            if b: 
                for r in p.runs: r.bold=True
            v=str(x); 
            if i and re.match(r'^[<+\-−–\d.,±\[\]×% /()]+$',v) and len(v)<30: p.alignment=AL.RIGHT
            elif i and b and all(re.match(r'^[<+\-−–\d.,±\[\]×% /()]+$',str(q[i])) and len(str(q[i]))<30 for q in rows): p.alignment=AL.RIGHT
        for i,x in enumerate(head): cell(t.rows[0].cells[i],x,True,i)
        tr=t.rows[0]._tr.get_or_add_trPr(); q=OE('w:tblHeader'); q.set(qn('w:val'),'true'); tr.append(q)
        for r in rows:
            cs=t.add_row(); q=OE('w:cantSplit'); cs._tr.get_or_add_trPr().append(q)
            for i,x in enumerate(r): cell(cs.cells[i],x,False,i)
        if len(rows)<=13:
            for r in t.rows[:-1]:
                for c in r.cells: c.paragraphs[0].paragraph_format.keep_with_next=True
        b=OE('w:tblBorders')
        for k,z in(('top',8),('bottom',8),('insideH',2)): e=OE('w:'+k); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),str(z)); e.set(qn('w:color'),'000000' if z==8 else 'C8C8C8'); b.append(e)
        t._tbl.tblPr.append(b); m=OE('w:tblCellMar')
        for k in('left','right'): e=OE('w:'+k); e.set(qn('w:w'),'60'); e.set(qn('w:type'),'dxa'); m.append(e)
        t._tbl.tblPr.append(m); s.p(note or '',8.5,10)
    def save(s,f): s.d.save(f)

class Rec:
    """Records blocks into named buckets, then writes them in a given order. Headings are numbered (1, 1.1); @@F.key@@ and @@T.key@@ become the final figure and table numbers, @@S.key@@ a section number."""
    def __init__(s,doc): s.doc=doc; s.b={}; s.c=None
    def at(s,k): s.c=s.b.setdefault(k,[])
    def h(s,t,l=1,key=None,num=True): s.c.append(('h',(t,l),dict(key=key,num=num)))
    def p(s,*a,**k): s.c.append(('p',a,k))
    def fig(s,key,f,cap,w=15.6): s.c.append(('fig',(key,f,cap,w),{}))
    def table(s,key,cap,*a,**k): s.c.append(('table',(key,cap)+a,k))
    def flush(s,order):
        assert set(order)==set(s.b),set(order)^set(s.b); Q=[x for o in order for x in s.b[o]]; n={}; f=t=0; c=[0,0,0]; L=[]
        for k,a,kw in Q:
            if k=='fig': f+=1; n['F.'+a[0]]=f
            if k=='table': t+=1; n['T.'+a[0]]=t
            if k=='h':
                l=a[1]; lab=''
                if kw['num']: c[l-1]+=1; c[l:]=[0]*(3-l); lab='.'.join(map(str,c[:l]))
                L.append(lab); 
                if kw['key']: n['S.'+kw['key']]=lab
        used=set()
        def z(x):
            if isinstance(x,str):
                def g(m): used.add(m[1]); return str(n[m[1]])
                return re.sub(r'@@([FTS]\.\w+)@@',g,x)
            return [z(q) for q in x] if isinstance(x,list) else x
        L=iter(L)
        for k,a,kw in Q:
            a=[z(q) for q in a]; kk={u:z(v) for u,v in kw.items()}
            if k=='h': lab=next(L); s.doc.h((lab+('. ' if a[1]==1 else ' ') if lab else '')+a[0],a[1])
            elif k=='p': s.doc.p(*a,**kk)
            elif k=='fig': s.doc.fig(a[1],f"**Fig. {n['F.'+a[0]]}.** "+a[2],a[3])
            else: s.doc.table(f"**Table {n['T.'+a[0]]}.** "+a[1],*a[2:],**kk)
        miss=[k for k in n if k[0] in 'FT' and k not in used]; assert not miss,('not cited in the text',miss); s.num=n; return n
