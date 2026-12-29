"""Write each stored seed-42 model, its class slices and 200 alerts as plain files for the C harness."""
import pickle,os,numpy as np,sys
M=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tim/m/'); A=os.environ.get('RXIDS_ARM',os.path.expanduser('~/arm'))
for f in sorted(os.listdir(M)):
    d=pickle.load(open(M+f,'rb')); o=A+'/d/'+f[:-4]; os.makedirs(o,exist_ok=True); Z=d['B'][d['al']]; c=np.zeros(len(Z),int) if d['K']==1 else np.asarray(d['cls'])
    open(o+'/full.lgb','w').write(d['lgb']); open(o+'/full.ubj','wb').write(d['xgb']); Z.astype(np.float64).tofile(o+'/rows.bin'); open(o+'/meta.txt','w').write(f'{len(Z)} {Z.shape[1]}\n'+'\n'.join(map(str,c)))
    for i,(a,b) in enumerate(zip(d['lgb_sl'],d['xgb_sl'])): open(f'{o}/slice_{i}.lgb','w').write(a); open(f'{o}/slice_{i}.ubj','wb').write(b)
    print(f,Z.shape,d['K'])
