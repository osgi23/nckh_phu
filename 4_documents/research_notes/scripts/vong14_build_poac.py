"""Rebuild PoAC's surrogate meta-dataset with PoAC's own code, one slice of the default grid per process.
Usage: build.py ROOT part nparts [limit]"""
import contextlib,io,random,sys,time,types,itertools,os,warnings; warnings.filterwarnings('ignore')
root,part,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); lim=int(sys.argv[4]) if len(sys.argv)>4 else None
sys.modules['tpot']=types.SimpleNamespace(TPOTClustering=None); sys.path.insert(0,root)
import numpy as np, pandas as pd
import poac.problem_space as ps, poac.clustering_simulation as cs, poac.meta_features as mf
from poac.config.meta_features import features
from pymfe.mfe import MFE
from sklearn.preprocessing import MinMaxScaler
P=f'{root}/data{part}'; 
for m,k,v in ((cs,'path_clustering_problems',P+'/cp'),(mf,'path_clustering_problems',P+'/cp'),(cs,'path_simulations',P+'/sim'),(mf,'path_simulations',P+'/sim'),(mf,'path_meta_features',P+'/mf'),(mf,'path_meta_dataset',P+'/md')): setattr(m,k,v); os.makedirs(v,exist_ok=True)
random.seed(1000+part); np.random.seed(1000+part)
G=ps.combinations_default_config; combos=[dict(zip(G,c)) for c in itertools.product(*G.values())]; print(len(combos)); combos=combos[part::n]
if lim: combos=random.Random(0).sample(combos,lim)
class Q(ps.ProblemSpace): pass
q=Q(data_path=P+'/cp'); q._ProblemSpace__generate_combinations=lambda s=None: combos
t=time.time(); err=0
with contextlib.redirect_stdout(io.StringIO()):
    q.synthesize_clustering_problems(keep=True); t1=time.time(); cs.ClusteringSimulation().algorithm_space(); t2=time.time(); F=mf.FeatureSpace(); F.mf_clustering_algos(); t3=time.time(); F.generate_meta_dataset()
    # same meta-features without the label column, which PoAC's extraction leaves in the table
    R=[]
    for f in sorted(os.listdir(P+'/cp')):
        X=MinMaxScaler().fit_transform(pd.read_csv(f'{P}/cp/{f}').drop(columns='y')); e=MFE(groups='all',features=features); e.fit(X); a=e.extract(); R.append(dict(zip(a[0],a[1]),file_name=f))
    pd.DataFrame(R).to_csv(P+'/md/noy.csv',index=False)
print(part,len(combos),'sinh',round(t1-t),'mô phỏng',round(t2-t1),'siêu đặc trưng',round(t3-t2),'s; bộ',len(os.listdir(P+'/cp')),pd.read_csv(P+'/md/Surrogate_MetaDataset_sv6.csv').shape)
