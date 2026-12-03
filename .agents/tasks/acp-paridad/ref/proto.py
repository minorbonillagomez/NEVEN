import numpy as np, csv
d=r"F:/ANTIGRAVITY/2026/NEVEN/.agents/tasks/acp-paridad/ref/"
def rd(n): return np.genfromtxt(d+n,delimiter=",",skip_header=1)
X=rd("iris4.csv"); n,p=X.shape
mu=X.mean(0); sd1=X.std(0,ddof=1); sdn=X.std(0,ddof=0)
R=np.corrcoef(X,rowvar=False)
w,V=np.linalg.eigh(R); o=np.argsort(w)[::-1]; w=w[o]; V=V[:,o]
w=np.clip(w,0,None)
# fix_sign: primer elemento de cada carga >= 0
s=np.where(V[0,:]<0,-1.0,1.0); V=V*s
Z=(X-mu)/sdn
S=Z@V
out={}
out["t1"]=R; out["t2"]=np.cov(X,rowvar=False)
out["t4"]=np.vstack([V,w]); out["t5"]=S
d2=(Z**2).sum(1); out["t6"]=S**2/d2[:,None]
out["t7"]=100*(1/n)*S**2/w[None,:]
out["t8"]=np.column_stack([w,w/w.sum(),np.cumsum(w/w.sum())])
vc=V*np.sqrt(w)[None,:]; cs=vc**2; out["t9"]=cs; out["t10"]=cs*100/cs.sum(0)
nuevo=X[[0,50,100],:]; out["t11"]=((nuevo-mu)/sdn)@V
for k,v in out.items():
    r=rd("R_"+k+".csv"); r=r.reshape(v.shape) if r.shape!=v.shape else r
    print(k, v.shape, "maxabs", float(np.abs(r-v).max()))
# variante n-1
S1=((X-mu)/sd1)@V
print("ratio score n-1 vs n", float(np.abs(S1/S).mean()), np.sqrt(n/(n-1)))