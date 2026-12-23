import numpy as np,json,sys,time,cv2,os
import scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.interpolate import PchipInterpolator
from sheets import *
from cams import proj
from scipy.spatial.transform import Rotation as R
VIEWS=['044','045','055','056','057','058','059','060','061','062','046','047','048','049','050','051','103','104','042','101','102']
def at(name,axis,val): P=T[name]; o=np.argsort(P[:,axis]); return np.array([np.interp(val,P[o,axis],P[o,i]) for i in range(3)])
# ---- first shape: lines that run the length of the car, joined at matching stations
HI=dict(np.load('info.npz')); HI.setdefault('clad_b',np.tile(np.eye(3)*4e4,(120,1,1))); [HI.__setitem__(n,np.tile(np.eye(3)*w,(len(T[n]),1,1))) for n,w in (('dlo_up',1e5),('door_a',2e5),('door_b',2e5),('door_c',2e5),('rocker',1e5),('archf_in',1e5),('archr_in',1e5))]; SEE={}
US=np.array([0,.55,.98,1.3,2.2,4.15,4.95,5.4,5.7,6.25]); VS=np.array([0,.25,.65,.9])
U3=US.copy(); U3[6:9]=4.82,5.2,5.63   # the top edge has its own stations, so that the sheet does not lean over itself behind the hatch gap
NP=60
def between(name,a,b,n=60,rev=False):  # part of a measured line between two of its own fractions
    P=resample(T[name],400); q=P[int(a*399):int(b*399)+1]; return resample(q[::-1] if rev else q,n)
def seg(*p): return resample(np.array(p,float),NP)
hs=T['hood_seam']; f=lambda z:np.interp(z,hs[:,2],np.linspace(0,1,len(hs)))
cow=T['hood_seam'][-1]; df=T['dlo_low'][0]; ll=T['dlo_low']; rb=T['door_c'][0]; fr=float(np.argmin(np.linalg.norm(resample(ll,400)-rb,axis=1)))/399
tt=resample(T['tl_top'],400); ih=np.argmin(np.linalg.norm(tt-T['hatch_gap'][-1],axis=1))/399; ii=np.argmin(abs(tt[:,0]+.5))/399
arch=lambda n,a,b:seg(T[n][a],T[n][b])
L3=[between('bar_top',0,1,rev=True),between('hood_seam',0,f(-1.98)),between('hood_seam',f(-1.98),f(-1.6)),resample(chain(between('hood_seam',f(-1.6),1),between('foot',0,1) if 'foot' in T else seg(cow,df)),NP),between('dlo_low',0,fr),between('dlo_low',fr,1),between('hatch_gap',0,1),between('tl_top',ih,ii),between('tl_top',ii,1)]
sh,si,ro,st=T['shoulder'],T['sill'],T['rocker'],T['step']
L2=[seg((0,.62,-2.345),(-.3,.62,-2.33),(-.58,.62,-2.26)),seg((-.58,.62,-2.26),(-.75,.63,-2.16),(-.85,.66,-2.03)),seg((-.85,.66,-2.03),(-.915,.70,-1.88),(-.95,.76,-1.72)),seg((-.95,.76,-1.72),(-.965,.8,-1.4),sh[0]),between('shoulder',0,1),seg(sh[-1],(-.885,.98,1.4),(-.86,1.0,1.75)),seg((-.86,1.0,1.75),(-.83,.96,2.0),(-.78,.945,2.12)),seg((-.78,.945,2.12),(-.65,.96,2.21),T['panel_low'][0]),between('panel_low',0,1)]
L1=[seg((0,.42,-2.335),(-.3,.42,-2.32),(-.6,.42,-2.25)),seg((-.6,.42,-2.25),(-.77,.42,-2.15),(-.87,.42,-2.03)),seg((-.87,.42,-2.03),(-.93,.42,-1.93),(-.955,.42,-1.86)),seg((-.955,.42,-1.86),(-.965,.42,-1.4),si[0]),between('sill',0,1),seg(si[-1],(-.94,.63,1.4),T['seam_q'][-1]),seg(T['seam_q'][-1],T['seam_q'][-34],(-.83,.69,2.13)),seg((-.83,.69,2.13),(-.72,.69,2.22),st[0]),between('step',0,1)]
L0=[seg((0,.25,-2.355),(-.3,.25,-2.345),(-.58,.25,-2.31)),seg((-.58,.25,-2.31),(-.75,.25,-2.24),(-.88,.25,-2.09)),seg((-.88,.25,-2.09),(-.94,.25,-2.0),(-.97,.25,-1.90)),seg((-.97,.25,-1.90),(-.94,.22,-1.4),ro[0]),between('rocker',0,1),seg(ro[-1],(-.94,.28,1.45),(-.91,.28,2.0)),seg((-.91,.28,2.0),(-.86,.31,2.11),(-.78,.33,2.22)),seg((-.78,.33,2.22),(-.68,.35,2.29),(-.55,.38,2.34)),seg((-.55,.38,2.34),(-.3,.4,2.38),(0,.4,2.4))]
def band0(u,v):
    out=np.zeros((4,len(u),3))
    for j,L in enumerate((L0,L1,L2,L3)):
        Q=U3 if j==3 else US; k=np.clip(np.searchsorted(Q,u,side='right')-1,0,len(Q)-2); t=(u-Q[k])/(Q[k+1]-Q[k])*(NP-1)
        A=np.stack(L); i=np.clip(t.astype(int),0,NP-2); w=(t-i)[:,None]; out[j]=A[k,i]*(1-w)+A[k,i+1]*w
    m=np.clip(np.searchsorted(VS,v,side='right')-1,0,2); w=((v-VS[m])/(VS[m+1]-VS[m]))[:,None]; r=np.arange(len(u)); return out[m,r]*(1-w)+out[m+1,r]*w
def dens(lo,hi,h,*extra):  # breakpoints with spacing h, finer near the extras (pos, h, halfwidth)
    x=[lo]
    while x[-1]<hi:
        g=h
        for p,q,w in extra: g=min(g,q+max(0,abs(x[-1]-p)-w)*.45)
        x.append(x[-1]+g)
    x=np.array(x); return lo+(x-lo)*(hi-lo)/(x[-1]-lo)
def band_soft(u,v):
    P=band0(np.clip(u,0,6.249),np.clip(v,0,.899)); r=np.minimum(np.hypot(P[:,2]+1.445,P[:,1]-.35),np.hypot(P[:,2]-1.445,P[:,1]-.35)); side=np.clip((-P[:,0]-.8)/.1,0,1); q=np.full(len(u),16.)
    q=np.minimum(q,16*(1-side)+side*(.6+7.4*np.clip((np.abs(r-.46)-.10)/.18,0,1)))       # wheel-arch flares
    for lv,a,b,h,k in ((.615,2.0,4.6,.035,.97),(.255,2.1,4.3,.03,.97),(.25,5.0,6.3,.02,.95)): q=q*np.where((u>a)&(u<b),1-k*np.exp(-((v-lv)/h)**2),1)   # creases may bend sharply across v
    q=q*(1-.6*np.exp(-((u-5.2)/.14)**2)); return q
band=Sheet(dens(0,6.25,.12,(.98,.07,.2),(1.6,.075,.45),(4.6,.075,.45),(5.3,.055,.3)),dens(0,.9,.07,(.25,.014,.025),(.62,.016,.035)),band0,300,110,band_soft); band.sign=1
# ---- outlines cut out of the photographs
def outlines():
    f='outl.npz'
    if os.path.exists(f): z=np.load(f); return {k:z[k] for k in z}
    out={}
    for v in VIEWS:
        m=cv2.imread(f'mask/{v}.png',0); W,H=size_(v); k=m.shape[1]/W; c=max(cv2.findContours((m>127).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(float)
        c=np.stack([gaussian_filter1d(c[:,i],3,mode='wrap') for i in (0,1)],1)/k+.5/k; t=np.roll(c,-3,0)-np.roll(c,3,0); L=np.linalg.norm(t,axis=1); ok=L>.1; c=c[ok]; t=t[ok]/L[ok][:,None]; n=np.stack([t[:,1],-t[:,0]],1)
        # settle on the strongest edge near the mask's border
        o=np.arange(-14,14.01,1.)*W/4000; p,_=track.sample(v,c[:,None]+n[:,None]*o[None,:,None]); from scipy.ndimage import gaussian_filter
        g=np.abs(np.gradient(gaussian_filter(p,(3,1.2)),axis=1))*np.exp(-(o/(9*W/4000))**2); s=o[g.argmax(1)]; s=np.array([np.median(s[max(0,i-6):i+7]) for i in range(len(s))])
        q=c+n*s[:,None]; b=(q[:,0]>12)&(q[:,1]>12)&(q[:,0]<W-12)&(q[:,1]<H-12); out[v]=np.concatenate([q,n],1)[b][::3]
    np.savez(f,**out); return out
def sil(s,O,v,sg,reach):   # surface points on the outline of the sheet as this photo sees it, with the pixel they should meet
    P=s.P*[sg,1,1]; N=s.N*[sg,1,1]; nu,nv=s.shape; d=((CAM[v][3:6]-P)*N).sum(1).reshape(nu,nv); hits=[]
    for ax in (0,1):
        a=d[:-1] if ax==0 else d[:,:-1]; b=d[1:] if ax==0 else d[:,1:]; i,j=np.nonzero((a>0)!=(b>0)); w=a[i,j]/(a[i,j]-b[i,j]); i2,j2=(i+1,j) if ax==0 else (i,j+1); hits.append((s.gu[i]*(1-w)+s.gu[i2]*w,s.gv[j]*(1-w)+s.gv[j2]*w))
    u=np.concatenate([h[0] for h in hits]); w=np.concatenate([h[1] for h in hits])
    if len(u)<5: return None
    X=s.eval(u,w)*[sg,1,1]; n=s.frame(u,w)[2]*[sg,1,1]; p=project(v,X); e=project(v,X+n*.01)-p; e/=np.linalg.norm(e,axis=1)[:,None]+1e-9
    C=O[v]; k=size_(v)[0]/4000
    from scipy.spatial import cKDTree
    dist,i=cKDTree(C[:,:2]).query(p); a=(C[i,2:]*e).sum(1); r=((C[i,:2]-p)*C[i,2:]).sum(1); good=(dist<reach*k)&(np.abs(a)>.93)
    dep=np.linalg.norm(CAM[v][3:6]-X,axis=1)/np.exp(CAM[v][6])   # metres a pixel covers
    return u[good],w[good],sg,n[good],(r*np.sign(a)*dep)[good]
def sfm():
    Q=np.concatenate([np.load('pts_front.npy'),np.load('pts_rear.npy')]); return Q[(abs(Q[:,0])<1.1)&(abs(Q[:,2])<2.6)&(Q[:,1]>.15)&(Q[:,1]<1.7)]
def solve(s,curves,border,sym_u0=(),fix=None,rounds=8,O=None,pts=None,smooth=1.,sils=VIEWS,extra=None,verbose=True,reach0=60,box=None):
    n=s.nu*s.nv
    for it in range(rounds):
        s.grid(); A=[];b=[]; rep=[]
        def add(M,rhs,w): W=sp.diags(np.broadcast_to(w,(M.shape[0],)).astype(float)); A.append(W@M); b.append(np.broadcast_to(w,(M.shape[0],))*rhs)
        def plane(u,v,X,N,w):   # surface point must lie on the plane through X with normal N
            M=s.row(u,v); add(sp.hstack([sp.diags(N[:,i])@M for i in range(3)]),(X*N).sum(1),w)
        def point(u,v,X,w):
            M=s.row(u,v); 
            for i in range(3): Z=[sp.csr_matrix(M.shape)]*3; Z=list(Z); Z[i]=M; add(sp.hstack(Z),X[:,i],w)
        for name,wt in curves.items():
            X=T[name]; u,v,d=s.foot(X); N=s.frame(u,v)[2]; ok=d<.12; e=np.abs(((X-s.eval(u,v))*N).sum(1)); std=np.sqrt(np.einsum('ni,nij,nj->n',N,np.linalg.inv(HI[name]+np.eye(3)*400),N)+.0012**2); rob=1/(1+(e/(3*std+.002))**2)**.5; plane(u[ok],v[ok],X[ok],N[ok],(wt*rob*.045/std)[ok]); SEE[name]=(std,e); rep.append((name,round(float(np.median(e[ok]))*1000,1),'%.1fs'%np.median((e/std)[ok])))
        for (u,v,X,wt) in border: point(u,v,X,np.broadcast_to(wt,(len(u),))*30)
        if O is not None:
            reach=np.interp(it,[0,rounds-1],[reach0,12]); es=[]
            for v in sils:
                for sg in (1,-1):
                    r=sil(s,O,v,sg,reach)
                    if r is None or len(r[0])<4: continue
                    u,w,sg,nn,e=r; 
                    if box is not None: k=box(s.eval(u,w)); u,w,nn,e=u[k],w[k],nn[k],e[k]
                    if len(u)<4: continue
                    X=s.eval(u,w); N=nn*[sg,1,1]; plane(u,w,X+N*e[:,None],N,8/(1+(e/.006)**2)**.5); es.append(np.abs(e))
            if es: rep.append(('outline',round(float(np.median(np.concatenate(es)))*1000,1),sum(map(len,es))))
        if pts is not None and it>1:
            for sg in (1,-1):
                X=pts*[sg,1,1]; k=X[:,0]<.02; X=X[k]; u,v,d=s.foot(X,3); N=s.frame(u,v)[2]; e=((X-s.eval(u,v))*N).sum(1); lim=np.interp(it,[0,rounds-1],[.04,.012]); ok=(d<lim)&(np.abs(e)>d*.9)
                if ok.sum()>3: plane(u[ok],v[ok],X[ok],N[ok],2/(1+(e[ok]/.004)**2)); rep.append(('points',round(float(np.median(np.abs(e[ok])))*1000,1),int(ok.sum())))
        if extra: extra(s,add,plane,point,it)
        # centre-line symmetry at the ends of u or v
        for idx0,idx1 in sym_u0:
            I=sp.identity(n,format='csr'); Z=sp.csr_matrix((len(idx0),n)); add(sp.hstack([I[idx0],Z,Z]),0,400)
            for i in (1,2): q=[Z,Z,Z]; q[i]=I[idx1]-I[idx0]; add(sp.hstack(q),0,120)
        lam=smooth*np.interp(it,[0,rounds*.6,rounds-1],[6,2,1]); Fz=[lam*f for f in s.F]
        F=sp.vstack(Fz); add(sp.block_diag([F]*3,format='csr'),0,1.); 
        I=sp.identity(3*n,format='csr'); add(I,s.C.T.ravel(),.25)
        M=sp.vstack(A).tocsc(); y=np.concatenate([np.asarray(q,float)*np.ones(m.shape[0]) for q,m in zip(b,A)]); s.C=sl.spsolve((M.T@M).tocsc(),M.T@y).reshape(3,n).T
    s.grid(); 
    if verbose: print(' '.join(f'{a}:{b}mm/{c}' for a,b,c in rep),flush=True)
    return rep
def idx(s,side):   # control rows at an end: (first, second)
    g=np.arange(s.nu*s.nv).reshape(s.nu,s.nv); return {'u0':(g[0],g[1]),'u1':(g[-1],g[-2]),'v0':(g[:,0],g[:,1]),'v1':(g[:,-1],g[:,-2])}[side]
BC=dict(lamp_top=1,lamp_bot=1,seam_f=1,archf_in=1.5,archr_in=1.5,arch_r=.7,door_a=2,door_b=2,door_c=2,sill=1,shoulder=1,seam_q=1,tl_bot=.8,panel_low=1,step=1,gate_side=1,lamp_split=.8,rocker=1,fas=1,drl_top=.4,drl_bot=.4,strip_out=.15,vent_low=.15,vent_top=.05,clad_d=1,flick=1,fl_front=1,clad_b=1)
ACC={}
def tops():
    out=[]
    for k,s in enumerate(L3): u=np.linspace(U3[k],U3[k+1],NP); out.append((u,np.full(NP,.9),s,.7))
    k=4; out.append((np.linspace(US[4],US[5],NP),np.zeros(NP),L0[4],.29))
    for k in (6,7,8): out.append((np.linspace(US[k],US[k+1],NP),np.full(NP,.65),L2[k],.07))
    for k in (0,1,2,6,7,8): out.append((np.linspace(US[k],US[k+1],NP),np.zeros(NP),L0[k],.046))
    return out
def flare():   # the front flare's crest is a soft edge no two photos agree on: take the rear one's section, turned about the front wheel
    a,b=T['arch_r'],T['archr_in']; q=[]; ang=lambda P,z:np.arctan2(P[:,1]-.35,(z-P[:,2])); rad=lambda P,z:np.hypot(P[:,1]-.35,P[:,2]-z)
    ta,tb=ang(a,1.445),ang(b,1.445); f=T['archf_in']; tf=np.arctan2(f[:,1]-.35,f[:,2]+1.445); o=np.argsort(tb); oa=np.argsort(ta); of=np.argsort(tf)
    for t in np.linspace(max(ta.min(),tf.min())+.05,min(ta.max(),tf.max())-.05,120):
        dr=np.interp(t,ta[oa],rad(a,1.445)[oa])-np.interp(t,tb[o],rad(b,1.445)[o]); dx=np.interp(t,ta[oa],a[oa,0])-np.interp(t,tb[o],b[o,0]); r=np.interp(t,tf[of],rad(f,-1.445)[of])+dr; q.append((np.interp(t,tf[of],f[of,0])+dx,.35+r*np.sin(t),-1.445+r*np.cos(t)))
    return np.array(q)
T['arch_f']=flare(); HI['arch_f']=np.tile(np.eye(3)*4e4,(120,1,1)); BC['arch_f']=.7
def outlines_ok(v): return True
CHECK=None
if __name__=='__main__':
    t=time.time(); O=outlines(); print('outlines',{v:len(o) for v,o in O.items()},round(time.time()-t,1)); P=sfm(); print('points',len(P),'net',band.nu,band.nv)
    solve(band,BC,tops(),sym_u0=[idx(band,'u0'),idx(band,'u1')],O=O,pts=P,smooth=float(os.environ.get('SM','.6')))
    print(round(time.time()-t,1),'s'); np.savez('band.npz',C=band.C)
    ex=band.P; print('extent',ex.min(0).round(3),ex.max(0).round(3))
