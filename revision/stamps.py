"""Issue 8: time information in the raw files (time-of-day range per Edge-IIoTset class; column headers of the raw files). Writes stamps.json."""
import os,json,glob,pandas as pd
R=os.environ.get('RXIDS_ROOT',os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); F=sorted(glob.glob(R+'/datasets/**/*.csv',recursive=True))
e=pd.read_csv(next(f for f in F if f.endswith('ML-EdgeIIoT-dataset.csv')),usecols=['frame.time','Attack_type'],low_memory=False)
t=e['frame.time'].astype(str).str.extract(r'(\d{1,2}):(\d{2}):(\d{2}(?:\.\d+)?)').astype(float); h=t[0]+t[1]/60+t[2]/3600; o={}
for c,g in h.groupby(e['Attack_type']): o[c]=dict(rows=len(g),lo=round(float(g.min()),2) if g.notna().any() else None,hi=round(float(g.max()),2) if g.notna().any() else None,parsed=round(float(g.notna().mean()),3))
W=['ML-EdgeIIoT-dataset.csv','UNSW_NB15_testing-set.csv','UNSW_NB15_training-set.csv','train_test_network.csv']
json.dump(dict(edge=o,headers={w:list(pd.read_csv(next(f for f in F if f.endswith(w)),nrows=1).columns) for w in W}),open(os.environ.get('OUT','stamps.json'),'w'))
