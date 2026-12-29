"""Compare two built manuscripts, table by table, and their abstracts. usage: compare.py A.docx B.docx"""
import sys,re; from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
def load(f):
    d=Document(f); o={}; c=None
    for e in d.element.body:
        if e.tag.endswith('}p'):
            t=Paragraph(e,d).text
            if t.startswith('A gateway that raises'): o['Abstract']=t
            m=re.match(r'Table (\d+)\.',t); c=f'Table {m[1]}' if m else c
        elif e.tag.endswith('}tbl') and c and c not in o: o[c]=[[x.text for x in r.cells] for r in Table(e,d).rows]
    return o
a,b=load(sys.argv[1]),load(sys.argv[2]); assert set(a)==set(b),(set(a)^set(b)); bad=0
for k in sorted(a,key=lambda k:(k!='Abstract',int((re.findall(r'\d+',k) or [0])[0]))):
    same=a[k]==b[k]; bad+=not same; print(f"{k}: {'identical' if same else 'DIFFERENT'}"+('' if k=='Abstract' else f" ({sum(map(len,a[k]))} cells)"))
sys.exit(bad>0)
