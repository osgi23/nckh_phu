"""Round 14, post hoc: does the pipeline each opponent chose really beat plain k-means/Ward under the opponent's OWN
score? If plain k-means scored higher, our harness or their search would be broken. Checks every fourth data set.
Usage: CLONES MODELS NPZ_DIR THEIRS.jsonl (their environment)"""
import sys, json, numpy as np
import vong14_poac as V
from sklearn.model_selection import KFold
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import adjusted_rand_score as ari
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from pathlib import Path
from multiprocessing import Pool
P={r["dataset"]:r for r in map(json.loads,open(sys.argv[4]))}
def one(p):
    z=np.load(p); X,y,k=z["X"],z["y"],int(z["k"]); m=y>0; d=p.stem.replace("_","/",1); r=P[d]; o={"d":d,"rng":[float(X.min()),float(X.max())]}
    for v,cv in (("light-K-cv5",5),("sil-K-all",0)):
        f=v.split("-")[0]; sc=V.scorer(f,X)
        if f=="sil":
            from sklearn.metrics import silhouette_score
            sc=lambda e,Z: silhouette_score(Z,e.fit_predict(Z))
        c=[]
        for e in (KMeans(k,random_state=42),AgglomerativeClustering(k),make_pipeline(StandardScaler(),KMeans(k,random_state=42))):
            s=np.mean([sc(e,X[t]) for _,t in KFold(5).split(X)]) if cv else sc(e,X)
            c.append((round(float(s),3),round(float(ari(y[m],e.fit_predict(X)[m])),3)))
        o[v]={"chọn":(round(r["score"][v],3),round(r["ari"][v],3)),"km/ward/z-km":c}
    return o
if __name__=="__main__":
    F=[p for p in sorted(Path(sys.argv[3]).glob("*.npz")) if int(p.stem[-3:])%4==0]
    n={"light-K-cv5":[0,0,0],"sil-K-all":[0,0,0]}; lo,hi=9,-9
    with Pool(2) as Q:
        for o in Q.imap(one,F):
            lo,hi=min(lo,o["rng"][0]),max(hi,o["rng"][1])
            for v in n:
                b=max(o[v]["km/ward/z-km"]); a=o[v]["chọn"]; n[v][0]+=1; n[v][1]+=b[0]>a[0]+1e-3; n[v][2]+=b[0]<=a[0]+1e-3 and b[1]>a[1]+.01
            if o["d"].startswith("repl"): print(o,flush=True)
    print("range",lo,hi); print("tổng / k-means hoặc Ward có ĐIỂM cao hơn nghiệm họ chọn / điểm thấp hơn nhưng ARI cao hơn:",n)
