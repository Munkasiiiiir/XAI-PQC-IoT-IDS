import json,re,sys,os,importlib.util,numpy as np,lightgbm as lgb,xgboost as xgb
_sp=importlib.util.spec_from_file_location('ec',os.environ.get('RXIDS_ROOT',os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/src/19_explanation_cost.py'); _ec=importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_ec)
def lslice(b,K,c): return b if K==1 else _ec.slice_booster(b,K,c)
def xslice(b,c,K):
    if K==1: return b
    j=json.loads(b.save_raw('json')); L=j['learner']; m=L['gradient_booster']['model']; tr=[m['trees'][i] for i,t in enumerate(m['tree_info']) if t==c]
    for n,t in enumerate(tr): t['id']=n
    m['trees']=tr; m['tree_info']=[0]*len(tr); m['iteration_indptr']=list(range(len(tr)+1)); m['gbtree_model_param']['num_trees']=str(len(tr)); L['learner_model_param'].update(num_class='0',num_target='1',base_score='[0E0]'); L['objective']={'name':'reg:squarederror','reg_loss_param':{'scale_pos_weight':'1'}}
    b2=xgb.Booster(); b2.load_model(bytearray(json.dumps(j).encode())); return b2
def rfslice(f,c):
    T=[]; n=len(f.estimators_)
    for e in f.estimators_:
        t=e.tree_; v=t.value[:,0,:]; v=v/v.sum(1,keepdims=True)
        T.append(dict(children_left=t.children_left.astype(np.int32),children_right=t.children_right.astype(np.int32),children_default=t.children_right.astype(np.int32).copy(),features=t.feature.astype(np.int32),thresholds=t.threshold.astype(np.float64),values=(v[:,c]/n).reshape(-1,1).astype(np.float64),node_sample_weight=t.weighted_n_node_samples.astype(np.float64)))
    return dict(trees=T,internal_dtype=np.float64,input_dtype=np.float32,objective='squared_error',tree_output='raw_value')
