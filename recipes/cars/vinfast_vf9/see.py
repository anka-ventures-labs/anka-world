"""Quick look without Godot: meshes through a camera, painted, with a sky, a horizon and a bright strip so that dents show."""
import ctypes,sys,numpy as np
from tools_path import WORK
from tools.vehicles.photos import Camera
_r=ctypes.CDLL(str(WORK/'ras.so')).ras      # cc -O2 -shared -fPIC -o $WORK/ras.so ras.c -lm
D=np.ctypeslib.ndpointer(np.float64); I=np.ctypeslib.ndpointer(np.int32); _r.argtypes=[ctypes.c_int,D,ctypes.c_int,ctypes.c_int,D,I,D]
COL=dict(paint=(.10,.22,.42),black=(.012,.012,.014),glass=(.02,.025,.03),chrome=(.75,.76,.78),trim=(.05,.05,.055),rubber=(.03,.03,.03),rim=(.05,.05,.055),metal=(.6,.6,.62),tail=(.45,.02,.02),lens=(.35,.37,.4),lamp=(.9,.9,.92),turn=(.9,.35,.03),gap=(.0,.0,.0),floor=(.33,.33,.34))
def street(P,r):
    """What a ray sees in a street with houses 12 m to either side: rows of windows, a skyline, the road."""
    rx=np.where(np.abs(r[:,0])<1e-3,1e-3,r[:,0]); t=(np.sign(rx)*12-P[:,0])/rx; h=P[:,1]+r[:,1]*t; z=P[:,2]+r[:,2]*t
    k=np.floor(z/6.5); high=8+5*np.abs(np.sin(k*12.9898)); tone=.35+.35*np.abs(np.sin(k*78.233)); win=(np.mod(h,3.2)>1.0)&(np.mod(h,3.2)<2.6)&(np.mod(z,6.5)>1.3)&(np.mod(z,6.5)<5.2)
    c=np.where(win,.05,tone); c=np.where(np.abs(z)>60,.5,c); sky=.9+.4*np.clip(r[:,1],0,1); c=np.where(h>high,sky,c); return np.where(h<0,.22,c)
MIRROR=False
def draw(meshes,cam,size=None,floor=True,flat=False):
    """meshes: [(v,n,f,colour name)]"""
    w,h=size or cam.size; k=w/cam.size[0]; w,h=int(w),int(round(cam.size[1]*k))
    if floor:
        g=np.array([(x,0,z) for x in np.linspace(-9,9,19) for z in np.linspace(-9,9,19)],float); i=np.arange(361).reshape(19,19); a,b,c,d=i[:-1,:-1].ravel(),i[1:,:-1].ravel(),i[1:,1:].ravel(),i[:-1,1:].ravel()
        meshes=list(meshes)+[(g,np.tile([0,1.,0],(361,1)),np.r_[np.c_[a,b,c],np.c_[a,c,d]],'floor')]
    V=[];N=[];F=[];C=[];o=0; names=list(COL)
    for v,n,f,c in meshes: V.append(v);N.append(n);F.append(np.asarray(f)+o);C.append(np.full(len(f),names.index(c)));o+=len(v)
    V=np.vstack(V);N=np.vstack(N);F=np.vstack(F);C=np.concatenate(C)
    q,d=cam.project(V); d=np.where(np.hypot(q[:,0]-cam.size[0]/2,q[:,1]-cam.size[1]/2)>cam.size[0]*1.6,-1,d); d=np.where(np.abs((V-cam.place)@cam.sight([[cam.size[0]/2,cam.size[1]/2]])[0])<.35,-1,d); t=np.c_[q*k,1/np.where(d>.05,d,-1)][F].reshape(-1,9)
    z=np.zeros(w*h);ID=np.full(w*h,-1,np.int32);bc=np.zeros(3*w*h); t=np.ascontiguousarray(t,dtype=float); _r(len(F),t,w,h,z,ID,bc); bc=bc.reshape(-1,3)
    ok=ID>=0; T=F[ID[ok]]; iz=t.reshape(-1,3,3)[ID[ok]][:,:,2]; b=bc[ok]*iz; b/=b.sum(1,keepdims=True)
    P=(V[T]*b[...,None]).sum(1); n=(N[T]*b[...,None]).sum(1); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    e=P-cam.place; e/=np.linalg.norm(e,axis=1,keepdims=True); n*=np.where((n*e).sum(1)>0,-1,1)[:,None]
    r=e-2*(e*n).sum(1)[:,None]*n; y=r[:,1]; az=np.degrees(np.arctan2(r[:,0],r[:,2]))
    env=np.where(y>.02,.55+.5*np.clip(y,0,1),.22+.1*np.clip(-y,0,1)); env=np.where((y>0)&(y<.16),.16,env); env+=2.2*np.exp(-((y-.72)/.05)**2)
    if MIRROR: env=street(P,r)
    base=np.array([COL[m] for m in names])[C[ID[ok]]]; sun=np.array([.4,.8,-.45]); sun=sun/np.linalg.norm(sun); dif=.35+.35*np.clip(n[:,1],0,1)+.75*np.clip(n@sun,0,1)
    fr=(.05 if not MIRROR else .35)+(.95 if not MIRROR else .65)*(1-np.clip(-(e*n).sum(1),0,1))**5; refl=np.array([dict(floor=0,rubber=.1,trim=.25,gap=0).get(m,1.0) for m in names])[C[ID[ok]]]; met=np.array([dict(chrome=.75,metal=.6,lamp=.2).get(m,0) for m in names])[C[ID[ok]]]
    col=base*dif[:,None]*(1-met)[:,None]+(env*refl*(fr*(1-met)+met))[:,None]*np.where(met[:,None]>0,base,1)
    out=np.full((w*h,3),(.72,.78,.85)); out[ok]=col; out=np.clip(out,0,1)**(1/2.2)
    return (out.reshape(h,w,3)*255).astype(np.uint8),ID.reshape(h,w)
def grid(s,every=1):
    P=s.P.reshape(*s.shape,3); n,m=s.shape; i=np.arange(n*m).reshape(n,m); a,b,c,d=i[:-1,:-1].ravel(),i[1:,:-1].ravel(),i[1:,1:].ravel(),i[:-1,1:].ravel()
    return s.P,s.N,np.r_[np.c_[a,b,c],np.c_[a,c,d]]
def two(m): v,n,f,c=m; return [m,(v*[-1,1,1],n*[-1,1,1],f[:,::-1],c)]
VIEWS=dict(left=((-9,1.0,0),(0,.8,0)),fr=((4.2,1.5,-6.),(0,.7,-.3)),rr=((3.8,1.6,6.2),(0,.7,.3)),front=((0,1.2,-9),(0,.8,0)),rear=((0,1.2,9),(0,.8,0)),top=((-4,5.5,-5),(0,.6,0)),low=((-3,.6,-4.6),(0,.7,-1)))
def sheet(meshes,out,names=('left','fr','rr','front','rear','top'),size=900,cols=2):
    from PIL import Image
    ims=[draw(meshes,Camera.rough(*VIEWS[n],1500 if n in('left','front','rear') else 1250,(1280,720)),(size,0))[0] for n in names]
    h,w=ims[0].shape[:2]; s=Image.new('RGB',(w*cols,h*((len(ims)-1)//cols+1)))
    for i,m in enumerate(ims): s.paste(Image.fromarray(m),((i%cols)*w,i//cols*h))
    s.save(out,quality=88)
