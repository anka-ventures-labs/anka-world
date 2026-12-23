# Smooth surfaces through measured lines, photo outlines and matched points. Each sheet is one bicubic B-spline over (u,v).
import numpy as np,json,sys,time
import scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.interpolate import BSpline
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
import track
from track import CAM,project,size_
T={k:np.array(v) for k,v in json.load(open('tracked.json')).items()}
# The side window's lower line ends on the hatch gap. Tracked apart they miss each other by 14 mm; photo 104 shows the gap is the one in place, so the window line is carried onto it over its last 12 cm.
def _meet(a,b,reach):
    k=int(np.argmin(np.linalg.norm(b-a[-1],axis=1))); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[::-1],axis=0),axis=1))][::-1]
    return a+(b[k]-a[-1])*(np.clip(1-s/reach,0,1)**2)[:,None],k
T['dlo_low'],_k=_meet(T['dlo_low'],T['hatch_gap'],.12); print('window line meets the gap at its point',_k)
import os
if _k: _g=T['hatch_gap'][_k:]; T['hatch_gap']=np.stack([np.interp(np.linspace(0,1,len(T['hatch_gap'])),np.linspace(0,1,len(_g)),_g[:,i]) for i in range(3)],1)
import os
def _even(c,n=120): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; return np.stack([np.interp(np.linspace(0,d[-1],n),d,c[:,i]) for i in range(3)],1)
PAIRS={}
if os.path.exists('pairs.json') and not sys.argv[0].endswith('trims.py'):   # lines measured in the two sharpest photos at once replace the ones tracked through all of them
    PAIRS={k:np.array(v) if k!='points' else v for k,v in json.load(open('pairs.json')).items()}
    _o=PAIRS['dlo_up']; _d=T['dlo_up']; _d=_d[_d[:,2]<_o[0,2]]; _d=_d+(_o[0]-_d[-1])*np.linspace(0,1,len(_d))[:,None]**2; _g=T['hatch_gap'][0]; T['dlo_up']=_even(np.vstack([_d[:-1],_o+(_g-_o[-1])*(np.linspace(0,1,len(_o))[:,None]**6)]))
    for _n in ('door_a','door_b','door_c'):   # each seam is seen from just below the window line to the sill or arch; keep the old line's ends beyond that, moved over to fit
        _o=PAIRS[_n]; _d=T[_n]; _d=_d[np.argsort(-_d[:,1])]; _u,_l=_d[_d[:,1]>_o[0,1]+.003],_d[_d[:,1]<_o[-1,1]-.003]; _q=[_o]
        if len(_u): _q.insert(0,_u+(_o[0]-_u[-1])*np.linspace(0,1,len(_u))[:,None])
        if len(_l): _q.append(_l+(_o[-1]-_l[0]))
        T[_n]=_even(np.vstack(_q),240)
    for _n,_c in (('archf_in',-1.445),('archr_in',1.445)):
        _o=PAIRS[_n]; _d=T[_n]; _a=lambda q:np.where((t:=np.arctan2(q[:,1]-.356,_c-q[:,2]))<-1.5,t+2*np.pi,t); _d=_d[np.argsort(_a(_d))]; _u,_l=_d[_a(_d)<_a(_o)[0]-.02],_d[_a(_d)>_a(_o)[-1]+.02]; T[_n]=_even(np.vstack(([_u+(_o[0]-_u[-1])*np.linspace(0,1,len(_u))[:,None]**2] if len(_u)>1 else [])+[_o]+([_l+(_o[-1]-_l[0])] if len(_l)>1 else [])),240)
    _o=PAIRS['rocker']; _d=T['rocker']; _d=_d[np.argsort(_d[:,2])]; T['rocker']=_even(np.vstack([_d[_d[:,2]<_o[0,2]-.004]+(_o[0]-_d[_d[:,2]<_o[0,2]-.004][-1])*[1,1,0],_o,_d[_d[:,2]>_o[-1,2]+.004]+(_o[-1]-_d[_d[:,2]>_o[-1,2]+.004][0])*[1,1,0]]) if (_d[:,2]<_o[0,2]-.004).any() and (_d[:,2]>_o[-1,2]+.004).any() else _o)
if os.path.exists('corner.json') and not os.environ.get('NOCORNER'): T.update({k:np.array(v) for k,v in json.load(open('corner.json')).items()})   # the pillar's foot, from nine photos
def knots(br): br=np.asarray(br,float); return np.r_[[br[0]]*3,br,[br[-1]]*3]
def rows(t,x,d=0):
    n=len(t)-4; x=np.clip(x,t[0],t[-1]-1e-9)
    if d==0: return BSpline.design_matrix(x,t,3).tocsr()
    c=np.eye(n); return sp.csr_matrix(BSpline(t,c,3).derivative(d)(x))
def kr(A,B):  # row-wise Kronecker of two sparse row matrices with 4 entries a row
    A=A.tocsr(); B=B.tocsr(); n=A.shape[0]; a=A.toarray(); b=B.toarray(); ia=np.argsort(-np.abs(a),1)[:,:4]; ib=np.argsort(-np.abs(b),1)[:,:4]; r=np.arange(n)[:,None]
    va=a[r,ia]; vb=b[r,ib]; col=(ia[:,:,None]*B.shape[1]+ib[:,None,:]).reshape(n,-1); val=(va[:,:,None]*vb[:,None,:]).reshape(n,-1)
    return sp.csr_matrix((val.ravel(),(np.repeat(np.arange(n),16),col.ravel())),shape=(n,A.shape[1]*B.shape[1]))
class Sheet:
    def __init__(s,bu,bv,init,nu=260,nv=90,soft=None):
        s.soft=soft
        s.tu,s.tv=knots(bu),knots(bv); s.nu,s.nv=len(s.tu)-4,len(s.tv)-4
        # sample parameters follow the knots so that fine regions get more samples
        s.gu=np.interp(np.linspace(0,1,nu),np.linspace(0,1,len(bu)),bu); s.gv=np.interp(np.linspace(0,1,nv),np.linspace(0,1,len(bv)),bv)
        U,V=np.meshgrid(s.gu,s.gv,indexing='ij'); s.U,s.V=U.ravel(),V.ravel(); s.G=kr(rows(s.tu,s.U),rows(s.tv,s.V)); s.Gu=kr(rows(s.tu,s.U,1),rows(s.tv,s.V)); s.Gv=kr(rows(s.tu,s.U),rows(s.tv,s.V,1)); s.shape=(nu,nv)
        P=init(s.U,s.V); s.fair=s._fair(); A=s.G.T@s.G+1e-3*s.fair; s.C=np.stack([sl.spsolve(A.tocsc(),s.G.T@P[:,i]) for i in range(3)],1); s.P0=s.G@s.C
    def _fair(s):  # third differences on the control net, scaled by local spacing so fine knots do not stiffen the sheet
        def D(t,n,k):
            g=np.array([t[i+1:i+4].mean() for i in range(n)]); M=sp.identity(n,format='csr')
            for _ in range(k): h=np.diff(g); M=sp.diags(1/h)@(M[1:]-M[:-1]); g=(g[1:]+g[:-1])/2
            return M
        s.g=lambda t,n:np.array([t[i+1:i+4].mean() for i in range(n)])
        Iu,Iv=sp.identity(s.nu),sp.identity(s.nv); hu=np.gradient(s.g(s.tu,s.nu)); hv=np.gradient(s.g(s.tv,s.nv))
        s.F=[]; gu,gv=s.g(s.tu,s.nu),s.g(s.tv,s.nv); GU,GV=np.meshgrid(gu,gv,indexing='ij'); q=np.ones(s.nu*s.nv) if s.soft is None else s.soft(GU.ravel(),GV.ravel()); Q=q.reshape(s.nu,s.nv); av=lambda k,ax:sp.diags(np.exp(np.apply_along_axis(lambda r:np.convolve(r,np.ones(k+1)/(k+1),'valid'),ax,np.log(Q))).ravel())
        for k,w in ((2,.15),(3,1.)):
            Du,Dv=D(s.tu,s.nu,k),D(s.tv,s.nv,k); mid=lambda h,k:np.convolve(h,np.ones(k+1)/(k+1),'valid')
            s.F.append(w*av(k,0)@sp.kron(sp.diags(mid(hu,k)**(k-.5+0))@Du,sp.diags(np.sqrt(hv/hv.mean())))); s.F.append(w*av(k,1)@sp.kron(sp.diags(np.sqrt(hu/hu.mean())),sp.diags(mid(hv,k)**(k-.5))@Dv))
        s.F.append(.5*sp.kron(sp.diags(mid(hu,1)**.5)@D(s.tu,s.nu,1)*1,sp.diags(mid(hv,1)**.5)@D(s.tv,s.nv,1)))
        return sum(f.T@f for f in s.F)
    def eval(s,u,v,C=None): C=s.C if C is None else C; return kr(rows(s.tu,u),rows(s.tv,v))@C
    def row(s,u,v): return kr(rows(s.tu,u),rows(s.tv,v))
    def frame(s,u,v):
        a=kr(rows(s.tu,u,1),rows(s.tv,v))@s.C; b=kr(rows(s.tu,u),rows(s.tv,v,1))@s.C; n=np.cross(a,b); return a,b,s.sign*n/(np.linalg.norm(n,axis=1)[:,None]+1e-12)
    def grid(s): s.P=s.G@s.C; a,b=s.Gu@s.C,s.Gv@s.C; n=np.cross(a,b); s.N=s.sign*n/(np.linalg.norm(n,axis=1)[:,None]+1e-12); s.tree=cKDTree(s.P); return s.P,s.N
    def foot(s,X,it=6):
        d,i=s.tree.query(X); u,v=s.U[i].copy(),s.V[i].copy()
        for _ in range(it):
            r=X-s.eval(u,v); a,b,_n=s.frame(u,v); E,F,G=(a*a).sum(1),(a*b).sum(1),(b*b).sum(1); p,q=(r*a).sum(1),(r*b).sum(1); D=E*G-F*F+1e-12
            u=np.clip(u+np.clip((G*p-F*q)/D,-.02,.02),s.tu[0],s.tu[-1]); v=np.clip(v+np.clip((E*q-F*p)/D,-.05,.05),s.tv[0],s.tv[-1])
        return u,v,np.linalg.norm(X-s.eval(u,v),axis=1)
def resample(P,n): P=np.asarray(P,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return np.stack([np.interp(np.linspace(0,s[-1],n),s,P[:,i]) for i in range(3)],1)
def chain(*c): return np.concatenate([np.asarray(p)[(0 if i==0 else 1):] for i,p in enumerate(c)])
