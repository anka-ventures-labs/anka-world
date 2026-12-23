# The side sheet carried on below its lower edge, so that rockers, lips and valances can be traced and cut on the same flat pattern.
from sheets import *
class Long:
    def __init__(s,base,depth=.30,lean=lambda u:0.,step=.0,n=40):
        s.b=base; base.grid(); s.tu,s.gu,s.sign=base.tu,base.gu,1; s.k=depth
        s.gv=np.r_[np.linspace(-depth,0,n)[:-1],base.gv]; s.tv=np.array([-depth,base.tv[-1]]); s.shape=(len(s.gu),len(s.gv)); U,V=np.meshgrid(s.gu,s.gv,indexing='ij'); s.U,s.V=U.ravel(),V.ravel(); s.lean=lean
        # outward horizontal direction along the lower edge, smoothed
        u=s.gu; P=base.eval(u,u*0); t=np.gradient(P,u,axis=0); t[:,1]=0; o=np.stack([-t[:,2],0*u,t[:,0]],1); o/=np.linalg.norm(o,axis=1)[:,None]; o*=np.sign(-o[len(u)//2,0]); s.o=np.stack([np.interp(u,u,gaussian_filter1d(o[:,i],2)) for i in range(3)],1); s.grid()
    def _low(s,u,d):   # d metres down the skirt
        o=np.stack([np.interp(u,s.gu,s.o[:,i]) for i in range(3)],1); o/=np.linalg.norm(o,axis=1)[:,None]; a=s.lean(u); r=.10   # leans in by angle a, curling further under towards the bottom
        x=-(np.sin(a)*d+np.clip(d-.09,0,None)**2*1.4); y=-np.cos(a)*d; return s.b.eval(u,u*0)+o*x[:,None]+np.c_[0*u,y,0*u]
    def eval(s,u,v,C=None):
        u,v=np.asarray(u,float),np.asarray(v,float); r=s.b.eval(u,np.clip(v,0,None)); k=v<0
        if k.any(): r[k]=s._low(u[k],-v[k])
        return r
    def frame(s,u,v):
        u,v=np.asarray(u,float),np.asarray(v,float); a,b,n=s.b.frame(u,np.clip(v,0,None)); k=v<0
        if k.any():
            e=1e-3; uu=np.clip(u[k],s.tu[0]+e,s.tu[-1]-e); d=-v[k]; a1=(s._low(uu+e,d)-s._low(uu-e,d))/(2*e); b1=(s._low(uu,d-e)-s._low(uu,d+e))/(2*e); m=np.cross(a1,b1); m/=np.linalg.norm(m,axis=1)[:,None]; o=np.stack([np.interp(uu,s.gu,s.o[:,i]) for i in range(3)],1); m*=np.sign((m*o).sum(1))[:,None]; a[k],b[k],n[k]=a1,b1,m
        return a,b,n
    def grid(s): s.P=s.eval(s.U,s.V); s.N=s.frame(s.U,s.V)[2]; s.tree=cKDTree(s.P); return s.P,s.N
    foot=Sheet.foot
class Snap:
    """a sheet whose edges are pulled exactly onto measured lines. The misfit at the edge fades out over `reach` of the parameter, so neighbouring sheets meet along one line."""
    def __init__(s,base,edges,sign=None):   # edges: (axis held, value, direction inwards, reach, parameter samples, points)
        s.b=base; base.grid(); s.tu,s.tv,s.gu,s.gv,s.shape,s.U,s.V,s.sign=base.tu,base.tv,base.gu,base.gv,base.shape,base.U,base.V,base.sign; s.E=[]
        for ax,val,inw,reach,t,X in edges:
            t=np.asarray(t,float); q=(np.full(len(t),val),t) if ax==0 else (t,np.full(len(t),val)); s.E.append((ax,val,inw,reach,t,np.asarray(X)-base.eval(*q)))
        s.grid()
    def eval(s,u,v,C=None):
        u,v=np.asarray(u,float),np.asarray(v,float); r=s.b.eval(u,v)
        for ax,val,inw,reach,t,D in s.E:
            a,b=(u,v) if ax==0 else (v,u); w=np.clip(1-(a-val)*inw/(reach(b) if callable(reach) else reach),0,1); w=w*w*(3-2*w); r=r+np.stack([np.interp(b,t,D[:,i]) for i in range(3)],1)*w[:,None]
        return r
    def frame(s,u,v):
        u,v=np.asarray(u,float),np.asarray(v,float); e=2e-4; lo,hi=(lambda x,t:np.clip(x-e,t[0],t[-1])),(lambda x,t:np.clip(x+e,t[0],t[-1])); a0,a1,b0,b1=lo(u,s.tu),hi(u,s.tu),lo(v,s.tv),hi(v,s.tv)
        a=(s.eval(a1,v)-s.eval(a0,v))/(a1-a0)[:,None]; b=(s.eval(u,b1)-s.eval(u,b0))/(b1-b0)[:,None]; return a,b,s.b.frame(u,v)[2]   # the pull is millimetres: the fair sheet's own normals shade better than those of the pulled edge
    def grid(s): s.P=s.eval(s.U,s.V); s.N=s.frame(s.U,s.V)[2]; s.tree=cKDTree(s.P); return s.P,s.N
    foot=Sheet.foot
class Ruled:
    """a narrow strip between two measured lines that run the same way. For lamps, light bars and slivers where a large sheet would have to turn a sharp corner."""
    def __init__(s,low,high,out,nu=160,nv=14,bulge=0.,end=None):
        s.end=None if end is None else resample(end,100)   # the far end may follow a given curve instead of a straight line
        s.a,s.c=resample(low,400),resample(high,400); s.tu=np.array([0,1.]); s.tv=np.array([0,1.]); s.gu=np.linspace(0,1,nu); s.gv=np.linspace(0,1,nv); s.shape=(nu,nv); U,V=np.meshgrid(s.gu,s.gv,indexing='ij'); s.U,s.V=U.ravel(),V.ravel(); s.out=np.asarray(out,float); s.k=bulge; s.sign=1; s.grid()
    def _l(s,L,u): t=np.clip(u,0,1)*399; return np.stack([np.interp(t,np.arange(400),L[:,i]) for i in range(3)],1)
    def eval(s,u,v,C=None):
        u,v=np.asarray(u,float),np.asarray(v,float); a,c=s._l(s.a,u),s._l(s.c,u); r=a+(c-a)*v[:,None]
        if s.k: w=np.linalg.norm(c-a,axis=1); r=r+s.out(u)*(4*v*(1-v)*w*s.k)[:,None] if callable(s.out) else r+s.out*(4*v*(1-v)*w*s.k)[:,None]
        if s.end is not None: t=np.clip(v,0,1)*99; E=np.stack([np.interp(t,np.arange(100),s.end[:,i]) for i in range(3)],1); w=u*u*(3-2*u); r=r+(E-(s.a[-1]+(s.c[-1]-s.a[-1])*v[:,None]))*w[:,None]
        return r
    def frame(s,u,v):
        u,v=np.asarray(u,float),np.asarray(v,float); e=.01; f=lambda x:np.clip(x,0,1); u=np.clip(u,.0,.985); a=(s.eval(f(u+e),v)-s.eval(f(u-e),v))/(f(u+e)-f(u-e))[:,None]; b=(s.eval(u,f(v+e))-s.eval(u,f(v-e)))/(f(v+e)-f(v-e))[:,None]; n=np.cross(a,b); n/=np.linalg.norm(n,axis=1)[:,None]+1e-12; return a,b,n*np.sign((n@s.out).sum())
    def grid(s): s.P=s.eval(s.U,s.V); s.N=s.frame(s.U,s.V)[2]; s.tree=cKDTree(s.P); return s.P,s.N
    foot=Sheet.foot
