"""Load the three raw datasets with the repository adapters, build coarse and exact group IDs, and store one pickle per dataset."""
from core import *
import pickle
for ds in ['ton_iot','edge_iiot','unsw_nb15']:
    X,yb,ym=frame(ds); g=key(X); pickle.dump((X,yb,ym,g,key(X,False)),open(ds+'.pkl','wb')); print(ds,X.shape,'coarse groups',g.max()+1,flush=True)
