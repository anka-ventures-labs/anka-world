"""Light on a round shrub and a round crown under a closed sky, upper and lower half, as shares of open level ground: python3 ball_traced.py. A solid ball: light through leaves is not in it."""
import numpy as np
R=np.random.default_rng(3)
def trace(p,n,r,h,N=1500,g=.2,a=.1,bounce=5):
    """light on spot p facing n of a ball of radius r whose middle is h high over ground of albedo g"""
    o=np.repeat(p[None],N,0)+n*1e-3; m=np.repeat(n[None],N,0); w=np.ones(N); E=0
    for b in range(bounce):
        u=R.random((len(m),2)); q=np.sqrt(u[:,0]); f=2*np.pi*u[:,1]; k=np.where(abs(m[:,:1])>.9,[[0,1.,0]],[[1.,0,0]]); t=np.cross(m,k); t/=np.linalg.norm(t,axis=1)[:,None]; s=np.cross(m,t)
        d=t*(q*np.cos(f))[:,None]+s*(q*np.sin(f))[:,None]+m*np.sqrt(1-u[:,:1])
        tg=np.where(d[:,1]<-1e-6,-o[:,1]/np.where(d[:,1]<-1e-6,d[:,1],-1),np.inf)
        c=o-np.array([0,h,0]); B=(c*d).sum(1); C=(c*c).sum(1)-r*r; D=B*B-C; tb=np.where(D>0,-B-np.sqrt(np.maximum(D,0)),np.inf); tb=np.where(tb>1e-4,tb,np.inf)
        T=np.minimum(tg,tb); sky=np.isinf(T); E+=(w*np.where(sky,(1+2*np.maximum(d[:,1],0))/3*9/7,0)).sum()/N
        keep=~sky; ball=(tb<tg)[keep]; o=(o+d*np.where(sky,0,T)[:,None])[keep]; m=np.where(ball[:,None],(o-np.array([0,h,0]))/r,[[0,1.,0]]); w=w[keep]*np.where(ball,a,g); o=o+m*1e-3
        if not len(o): break
    return E
for name,r,h,eye in(('shrub on the ground',.55,.5,(0,1.6,5)),('crown, middle 5 m up',2.2,5.,(0,1.6,12))):
    eye=np.array(eye,float); c=np.array([0,h,0]); z=c-eye; L=np.linalg.norm(z); z/=L; x=np.cross(z,[0,1,0]); x/=np.linalg.norm(x); y=np.cross(x,z); up=[];lo=[]
    for i in range(260):
        a,b=R.uniform(-1,1,2)
        if a*a+b*b>1: continue
        n=x*a+y*b-z*np.sqrt(1-a*a-b*b); p=c+n*r
        if p[1]<=0.02: continue
        (up if b>0 else lo).append(trace(p,n,r,h))
    print(name,'upper half %.2f lower half %.2f all %.2f'%(np.mean(up),np.mean(lo),np.mean(up+lo)))
