"""How far the body stands outside its plan, as a smooth function of the way round it and the height: d(u, y)."""
import json,numpy as np,plan
import scipy.sparse as sp,scipy.sparse.linalg as sl
from tools_path import MEASURED
from tools.vehicles.sheet import Sheet,rows,kr,knots
from scipy.interpolate import PchipInterpolator as PI
L={k:np.array(v) for k,v in json.load(open(MEASURED/'lines.json')).items()}; M=json.load(open(MEASURED/'pts.json')); END=plan.END
def pts(k):
    q=L[k].copy(); q[:,0]=np.abs(q[:,0]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; t=np.linspace(0,s[-1],max(4,int(s[-1]/.025)))
    return plan.of(np.stack([np.interp(t,s,q[:,i]) for i in range(3)],1))
WT=dict(fd=2,sp=2,rd=1.5,dl=1,ra=1,fa=1,tu=1,tl=.7,tb=.7,rb=1,ch=.8,rk=.3,ll=.8,ph=.8,hf=.6,hs=.5,fk=.5,bt=.02,qb=.5,tg=1.5)
MW="hl_o hl_i ss bl_t bl_b in_o cl_o mk_b mk_t rs1 rs2 rss rf_o rf_i ch_o rl hr_f hr_r hf_f hf_r fb st_f st_r st_sp fd_t tl_tip tg_k rv_b".split()
DOOR=14
# The bumper stands out below the tailgate like a shelf, six to eight centimetres deep over three of height. No sheet with knots 6 cm apart holds that: drawn soft, it rippled the
# whole tail. The field leaves it out, and how deep it is comes from the lines above and below it. leans.py puts it back as a fold.
SHELF=dict(u=[5.42,5.6,5.78,5.96,6.14,6.30,END],outer=[.655,.660,.672,.682,.690,.697,.700],inner=[.672,.684,.700,.710,.716,.728,.732])
def shelf(u,y):
    a,b=np.interp(u,SHELF['u'],SHELF['outer']),np.interp(u,SHELF['u'],SHELF['inner']); return np.clip((b-y)/(b-a),0,1)
def hats(u): return np.stack([np.interp(u,SHELF['u'],np.eye(len(SHELF['u']))[i]) for i in range(1,len(SHELF['u']))],1)
class Field:
    def __init__(s,lu=.0012,ly=.00002,hu=.11,hy=.05,extra=(),skip=(),lxy=.0001,tail=1.):
        s.ub=np.linspace(0,END,int(END/hu)); s.yb=np.linspace(.18,1.45,int(1.27/hy)); s.tu,s.ty=knots(s.ub),knots(s.yb); nu,ny=len(s.tu)-4,len(s.ty)-4
        Q=[];W=[];s.lab=[]
        for k,w in WT.items():
            if k in skip: continue
            q=pts(k)
            if k=='tg': q=q[q[:,1]<1.24]
            if k=='bt': q=q[q[:,0]>2.7]
            if k in('tb','rb','ch','rk','tl','tu'): q=q[q[:,0]<END-.22]      # near the middle these traces fold into their mirror image and bend
            Q.append(q);W+= [w]*len(q); s.lab+=[k]*len(q)
        for n in MW:
            Q.append(plan.of([[abs(M[n][0]),*M[n][1:]]])); W.append(2.5); s.lab.append(n)
        for u,y,d,w in extra: Q.append(np.array([[u,y,d]])); W.append(w); s.lab.append('x')
        Q=np.vstack(Q); W=np.array(W); s.Q,s.W=Q,W
        B=lambda u,y:kr(rows(s.tu,u),rows(s.ty,y))
        s.B=B; R=B(np.clip(Q[:,0],0,END),Q[:,1])
        def D(t,n,k):
            g=np.array([t[i+1:i+4].mean() for i in range(n)]); m=sp.identity(n,format='csr')
            for _ in range(k): h=np.diff(g); m=sp.diags(1/h)@(m[1:]-m[:-1]); g=(g[1:]+g[:-1])/2
            return m
        Iu,Iy=sp.identity(nu),sp.identity(ny)
        # calm along the doors, freer round the nose and the tail, where the car is folded more tightly
        at=np.array([s.tu[i+1:i+4].mean() for i in range(nu)]); free=.35+.65*np.clip((at-.95)/.5,0,1)*np.clip((5.55-at)/.5,0,1)
        back=1+(tail-1)*np.clip((at-4.9)/.4,0,1)
        door=1+DOOR*np.clip((at-2.0)/.35,0,1)*np.clip((4.35-at)/.35,0,1)       # a door is one long calm press: traces that differ by 2 mm must not dent it
        def term(A,B,l,g=None): r=sp.kron(A,B); k=A.shape[0]; w=np.interp(np.linspace(0,1,k),np.linspace(0,1,nu),free*(1 if g is None else g)); return l*(r.T@sp.kron(sp.diags(w),sp.identity(B.shape[0]))@r)
        F=term(D(s.tu,nu,2),Iy,lu,door**1.5*back)+term(Iu.tocsr(),D(s.ty,ny,2),ly,door**.7*back)+term(D(s.tu,nu,1),D(s.ty,ny,1),lxy,door*back)
        n=np.arange(nu*ny).reshape(nu,ny); e=sp.identity(nu*ny,format='csr'); m=e[n[0]]-e[n[1]]; m2=e[n[-1]]-e[n[-2]]
        w=W.copy(); G=sp.csr_matrix(hats(Q[:,0])*shelf(Q[:,0],Q[:,1])[:,None]); k=G.shape[1]; R=sp.hstack([R,G]).tocsr(); d2=np.diff(np.eye(k),2,axis=0); e_=np.eye(k)[-1]-np.eye(k)[-2]      # level at the car's middle
        F=sp.block_diag([F+1e3*(m.T@m+m2.T@m2),30.*d2.T@d2+1e3*np.outer(e_,e_)])
        for it in range(6):            # what does not agree with its neighbours counts less
            c=sl.spsolve((R.T@sp.diags(w)@R+F).tocsc(),R.T@(w*Q[:,2])); r=R@c-Q[:,2]; w=W/(1+(r/.012)**2)
        s.r=r; s.c=c[:nu*ny]; s.deep=lambda u,a=np.r_[0,c[nu*ny:]]:PI(SHELF['u'],a)(np.clip(u,SHELF['u'][0],END))      # metres that the shelf is deep
    def __call__(s,u,y): return s.B(np.clip(u,0,END),np.clip(y,s.yb[0],s.yb[-1]))@s.c
    def report(s):
        l=np.array(s.lab); return ' '.join('%s %.1f'%(k,1e3*np.sqrt((s.r[l==k]**2).mean())) for k in dict.fromkeys(s.lab))
def curve(p): p=np.array(p,float); return PI(p[:,0],p[:,1])
BOT=curve([(0,.30),(.6,.275),(1.05,.245),(1.12,.24),(1.3,.27),(1.6,.30),(2.1,.31),(3.2,.31),(4.2,.31),(4.9,.30),(5.2,.31),(5.5,.335),(5.8,.38),(6.1,.42),(END,.44)])
def top():
    a=pts('hf'); a=a[(a[:,0]<1.12)]; b=pts('hs')[::-1]; c=pts('bt'); c=c[(c[:,0]>2.6)]; d=pts('qb'); q=np.vstack([a,b,[[2.17,1.17,0]],c,d,[[5.63,1.245,0],[6.0,1.255,0],[END,1.258,0]]])
    o=np.argsort(q[:,0]); q=q[o]; k=np.r_[True,np.diff(q[:,0])>.01]; return PI(q[k,0],q[k,1])
def sheet(F,T,bu=None,nu=420,nv=80,nk=14):
    def init(u,v):
        y=BOT(np.clip(u,0,END))+(T(np.clip(u,0,END))-BOT(np.clip(u,0,END)))*v; p,n=plan.at(u,F(u,y)); return np.c_[p[:,0],y,p[:,1]]
    s=Sheet(np.linspace(0,END,62),np.linspace(0,1,nk),init,nu=nu,nv=nv); 
    s.sign=-1; s.grid(); return s
