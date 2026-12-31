"""PoAC's build_model recipe (RandomForest, 100 trees, seed 30) on the rebuilt table."""
import sys,glob,pickle,os,numpy as np,pandas as pd
from sklearn.ensemble import RandomForestRegressor
S=sys.argv[1]; ns={}; exec(open(S+'/poacw/poac/config/meta_features.py').read(),ns); C=ns['meta_features']
A=pd.concat([pd.read_csv(f).assign(part=f) for f in glob.glob(S+'/poacw/data*/md/Surrogate*.csv')]); W=sys.argv[2]; N=pd.concat([pd.read_csv(f).assign(part=f.split('/noy/')[0]+'/md/Surrogate_MetaDataset_sv6.csv') for f in glob.glob(S+'/poacw/data*/noy/*.csv')])
B=A if W!='noy' else A[['file_name','part','sil','dbs','ari']].merge(N,on=['file_name','part'])
os.makedirs(S+'/pm',exist_ok=True); L=['attr_ent.sd','sparsity.sd','cov.mean','var.mean','eigenvalues.mean','sparsity.mean','wg_dist.sd','iq_range.mean']
for n,D in ((W,B),):
    D=D.replace([np.inf,-np.inf],np.nan); bad=D[C].isna().any(axis=1).sum(); D=D.dropna(subset=C); g=pd.factorize(D.file_name+D.part)[0]
    X,y=D[C].values[:,:-1],D[C].values[:,-1]; te=g%5==0; m=RandomForestRegressor(random_state=30,n_estimators=100,n_jobs=4).fit(X[~te],y[~te])
    print(n,D.shape,'bộ',g.max()+1,'thiếu',bad,'R2 trên bộ giữ lại',round(m.score(X[te],y[te]),3),'ari',y.mean().round(3),y.min(),y.max())
    m=RandomForestRegressor(random_state=30,n_estimators=100,n_jobs=4).fit(X,y); pickle.dump(m,open(f'{S}/pm/{n}.pkl','wb'))
