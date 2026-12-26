"""The light that each spot of tests/yard.json gets, traced: python3 yard_traced.py YARD.json [OUT.json]. Boxes only, CIE overcast, 40,000 rays and six bounces. Change the boxes, trace, and put the numbers in as `light`."""
import json
import sys

import numpy as np
Y=json.load(open(sys.argv[1]))
lo=np.array([np.array(b['at'])-np.array(b['size'])/2 for b in Y['boxes']],float); hi=np.array([np.array(b['at'])+np.array(b['size'])/2 for b in Y['boxes']],float); wh=np.array([b['white'] for b in Y['boxes']])
R=np.random.default_rng(1)
def hit(o,d):
    inv=1/np.where(abs(d)<1e-9,1e-9,d); t0=(lo[None]-o[:,None])*inv[:,None]; t1=(hi[None]-o[:,None])*inv[:,None]
    a=np.minimum(t0,t1); near=a.max(2); far=np.maximum(t0,t1).min(2); ok=(near<far)&(near>1e-4); t=np.where(ok,near,np.inf); k=t.argmin(1); T=t[np.arange(len(o)),k]
    ax=a[np.arange(len(o)),k].argmax(1); n=np.zeros_like(o); n[np.arange(len(o)),ax]=-np.sign(d[np.arange(len(o)),ax]); return T,k,n
def cosine(n):
    u=R.random((len(n),2)); r=np.sqrt(u[:,0]); f=2*np.pi*u[:,1]; h=np.where(abs(n[:,:1])>.9,[[0,1.,0]],[[1.,0,0]]); t=np.cross(n,h); t/=np.linalg.norm(t,axis=1)[:,None]; b=np.cross(n,t)
    return t*(r*np.cos(f))[:,None]+b*(r*np.sin(f))[:,None]+n*np.sqrt(1-u[:,:1])
def sky(d): return np.where(d[:,1]>0,(1+2*d[:,1])/3*9/7,0)   # CIE overcast, level E/pi = 1
def light(p,n,N=40000,bounces=6):
    o=np.repeat(np.array([p],float),N,0); m=np.repeat(np.array([n],float),N,0); o+=m*1e-3; w=np.ones(N); E=0; direct=None
    for b in range(bounces):
        d=cosine(m); T,k,nn=hit(o,d); miss=np.isinf(T); E+=(w*np.where(miss,sky(d),0)).sum()/N
        if b==0: direct=E
        keep=~miss; o=(o+d*np.where(miss,0,T)[:,None])[keep]; m=nn[keep]; w=w[keep]*wh[k[keep]]; o=o+m*1e-3
        if not len(o): break
    return E,direct
if __name__=='__main__':
    out={k:light(v['at'],v['faces']) for k,v in Y['spots'].items()}
    for k,(e,d) in out.items(): print('%-32s %.3f  sky alone %.3f'%(k,e,d))
    if len(sys.argv)>2: json.dump({k:v[0] for k,v in out.items()},open(sys.argv[2],'w'))
