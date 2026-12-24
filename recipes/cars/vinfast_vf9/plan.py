"""The outline of the car from above, and any point as (way round it, height, how far outside it)."""
import json,numpy as np
from tools_path import MEASURED
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
PL=np.array([(-.30,-2.412),(0,-2.42),(.30,-2.412),(.5,-2.388),(.68,-2.32),(.80,-2.235),(.89,-2.13),(.945,-1.98),(.975,-1.7),(.985,-1.2),(.982,-.4),(.982,.4),(.985,1.2),(.985,1.6),(.965,1.95),(.93,2.13),(.86,2.32),(.74,2.45),(.5,2.55),(.25,2.60),(0,2.615),(-.25,2.60)])
s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(PL,axis=0),axis=1))]; s-=s[1]
C=CubicSpline(s,PL); T=np.linspace(s[0],s[-1],4000); X=C(T)
# gentler than the few points: smooth its direction
from scipy.ndimage import gaussian_filter1d
X=gaussian_filter1d(X,40,axis=0,mode='nearest'); 
i0=np.argmin(np.abs(X[:2000,0])); 
seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; seg-=seg[i0]
U=np.linspace(seg[0],seg[-1],4000); X=np.stack([np.interp(U,seg,X[:,k]) for k in (0,1)],1); X[:,0]-=0
d=np.gradient(X,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; N=np.c_[d[:,1],-d[:,0]]
END=U[2000+np.argmin(np.abs(X[2000:,0]))]
tree=cKDTree(X)
def at(u,off=0):
    p=np.stack([np.interp(u,U,X[:,k]) for k in (0,1)],-1); n=np.stack([np.interp(u,U,N[:,k]) for k in (0,1)],-1)
    return p+n*np.asarray(off)[...,None],n
def of(P):
    P=np.atleast_2d(P); q=P[:,[0,2]]; i=tree.query(q)[1]; w=q-X[i]
    return np.c_[U[i],P[:,1],(w*N[i]).sum(1)]
if __name__=='__main__':
    print('END',END, at(np.array([0,1.,2,3]))[1])
    L={k:np.array(v) for k,v in json.load(open(MEASURED/'lines.json')).items()}; M=json.load(open(MEASURED/'pts.json'))
    for k in ['fk','ph','hf','ll','hs','fd','sp','rd','dl','ra','fa','bt','qb','tu','tl','tg','tb','rb','ch','rk']:
        q=L[k].copy(); 
        if k in('fk','ph','hf'): q=q[q[:,0]>-.02]
        q[:,0]=abs(q[:,0]); t=of(q)[::max(1,len(q)//9)]; print(k,' '.join('%.2f:%.3f:%+.3f'%tuple(r) for r in t))
    for n in M: 
        t=of([np.abs(M[n][0]),*M[n][1:]] if False else [[abs(M[n][0]),M[n][1],M[n][2]]])[0]; print(n,'%.2f:%.3f:%+.3f'%tuple(t),end=' | ')
