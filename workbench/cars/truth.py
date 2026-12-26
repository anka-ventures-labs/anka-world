"""How evenly a thinned panel mirrors, against the surface it was cut from. uneven(v, corner directions (faces, 3, 3), f, truth): degrees off, and the jump across edges drawn smooth."""
import numpy as np
from tools.vehicles.wrap import unit
def uneven(v,near,f,truth,many=8,where=None,seed=1,out=False):
    if where is not None: k=where(v[f].mean(1)); f=f[k]; near=near[k]; where=None
    t=v[f].astype(float); size=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1); w=np.random.default_rng(seed).dirichlet((1.5,1.5,1.5),many); p=np.einsum('ki,tij->tkj',w,t).reshape(-1,3); m=unit(np.einsum('ki,tij->tkj',w,near.astype(float)).reshape(-1,3)); R=[truth(p[i:i+60000],m[i:i+60000]) for i in range(0,len(p),60000)]; n,ok=np.concatenate([r[0] for r in R]),np.concatenate([r[1] for r in R]); e=np.degrees(m-n); e[~ok]=np.nan; E=e.reshape(-1,many,3); good=ok.reshape(-1,many).mean(1)>.7; mean=np.full((len(f),3),np.nan); mean[good]=np.nanmean(E[good],1)
    if where is not None: good&=where(t.mean(1)); 
    # every edge, by the places of its ends, whether it is drawn smooth or split: what is drawn on its two sides there, less what the surface itself turns
    key=np.unique(np.round(v[f].reshape(-1,3)*2e5).astype(np.int64),axis=0,return_inverse=True)[1].ravel().reshape(-1,3); ed=np.concatenate([key[:,[0,1]],key[:,[1,2]],key[:,[2,0]]]); ed.sort(1); of=np.tile(np.arange(len(f)),3); o=np.lexsort(ed.T); s=(ed[o][1:]==ed[o][:-1]).all(1); a,b=of[o][:-1][s],of[o][1:][s]; k=good[a]&good[b]; a,b=a[k],b[k]
    j=np.linalg.norm(mean[a]-mean[b],axis=1); wj=np.minimum(size[a],size[b])
    en=np.linalg.norm(e,axis=1).reshape(-1,many)[good]; we=np.repeat(size[good],many); q=lambda x,w,p:float(x[np.argsort(x)][min(np.searchsorted(np.cumsum(w[np.argsort(x)]),w.sum()*p),len(x)-1)]); x=np.where(np.isfinite(en),en,0).ravel()
    r=dict(triangles=int(good.sum()),err=[round(q(x,we,a_),2) for a_ in(.5,.9,.97)],jump=[round(q(j,wj,a_),2) for a_ in(.5,.9,.97)],area=round(size[good].sum()/2,2))
    return (r,E,good,a,b,j) if out else r
def sheet_truth(S,near=.0015,least=.95):
    def f(p,m):
        q=p*np.c_[np.where(p[:,0]<0,-1,1),np.ones((len(p),2))]; mm=m*np.c_[np.where(p[:,0]<0,-1,1),np.ones((len(p),2))]; u,v,d=S.foot(q); n=S.frame(u,v)[2]; ok=(d<near)&((n*mm).sum(1)>least); n=n*np.c_[np.where(p[:,0]<0,-1,1),np.ones((len(p),2))]; return n,ok
    return f
