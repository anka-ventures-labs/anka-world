"""How a light copy mirrors, beside its body. Numbers on the surface, and pictures whose direction is reckoned at each pixel as a graphics card does."""
import sys,ctypes,pickle,numpy as np,cv2
from pathlib import Path
from scipy.spatial import cKDTree
from tools.vehicles import far,glance
from tools.vehicles.wrap import spread,unit
from tools.vehicles.photos import Camera
def heap(rows):
    out={}
    for part,finish,v,n,f,*_ in rows: out.setdefault((part,finish),[]).append((np.asarray(v,float),unit(np.asarray(n,float)),np.asarray(f,int)))
    return out
def buffers(h,cam,size,skip=()):
    W,H=size; z=np.zeros((H,W),np.float32); N=np.zeros((H,W,3),np.float32); z2=z.copy(); P=N.copy(); who=np.zeros((H,W),int); kinds=['']; r=glance._raster(); c=lambda a:a.ctypes.data_as(ctypes.c_void_p)
    for (part,fin),ms in h.items():
        if fin in skip: continue
        if fin not in kinds: kinds.append(fin)
        for v,n,f in ms:
            q,d=cam.project(v); f=f[(d[f]>.05).all(1)]; t=v[f]; f=f[((cam.place-t.mean(1))*np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).sum(1)>0]
            if not len(f): continue
            b=z.copy(); p=np.ascontiguousarray(np.dstack([q[f],1/d[f][...,None]]).astype(np.float32))
            for a,Z,O in((n,z,N),(v,z2,P)): r.draw(len(f),c(p),c(np.ascontiguousarray(a[f].astype(np.float32))),W,H,c(Z),c(O))
            who[z>b]=kinds.index(fin)
    return P.astype(float),unit(N.astype(float)),who,kinds
def street(R,seed=3):
    "houses with windows on both sides, trees, a bright cloudy sky, road"
    e=np.degrees(np.arcsin(np.clip(R[...,1],-1,1))); a=np.degrees(np.arctan2(R[...,0],-R[...,2]))%360; r=np.random.default_rng(seed); k=(a/18).astype(int)%20; top=r.uniform(16,42,20)[k]; tone=r.uniform(.25,.7,20)[k]
    fl=(e/6)%1; wi=(a/4)%1; win=(fl>.3)&(fl<.75)&(wi>.25)&(wi<.75); L=np.where(e>top,.85+.35*np.sin(np.radians(e)),np.where(win,.06,tone)); L=np.where(e<0,.18+.1*np.clip(-e/60,0,1),L); return np.where((e<0)&(e>-3),.05,L)
def shine(b,cam,mode):
    P,N,who,kinds=b; w=unit(cam.place-P); c=(N*w).sum(2,keepdims=True); N=np.where(c<0,-N,N); c=np.abs(c); R=2*c*N-w; e=np.degrees(np.arcsin(np.clip(R[...,1],-1,1)))
    g=.5+.5*np.tanh(4*np.sin(np.radians(e*18))) if mode=='stripes' else np.clip(street(R),0,1)**.6
    return np.where(who>0,g*235+10,70).astype(np.uint8)
def cloud(rows,fins,gap=.003,seed=0):
    P,N,K=[],[],[]
    for _,fin,v,n,f,*_ in rows:
        if fin not in fins: continue
        t=np.asarray(v,float)[f]; area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()/2; of,w=spread(t,int(area/gap**2),seed); P.append((t[of]*w[:,:,None]).sum(1)); N.append(unit((np.asarray(n,float)[f][of]*w[:,:,None]).sum(1))); K.append(np.full(len(of),fins.index(fin)))
    return tuple(np.concatenate(q) for q in(P,N,K))
def numbers(body,copy,fins,many=10,cl=None):
    """error (degrees: middle, nine tenths) and jump: how far the mean error of a triangle is from that of its neighbour across a smooth edge. Weighted by area."""
    out={}; cl=cl or {}
    for fin in fins:
        c=[r for r in copy if r[1]==fin]
        if not c: continue
        if fin not in cl: P,N,_=cloud(body,[fin]); cl[fin]=(P,N,cKDTree(P))
        P,N,T=cl[fin]; _,_,v,n,f,*_=c[0]; v=np.asarray(v,float); n=unit(np.asarray(n,float)); f=np.asarray(f,int); t=v[f]; rng=np.random.default_rng(1); w=rng.dirichlet((1.5,1.5,1.5),many); p=np.einsum('ki,tij->tkj',w,t).reshape(-1,3); m=unit(np.einsum('ki,tij->tkj',w,n[f]).reshape(-1,3))
        d,i=T.query(p,k=6,distance_upper_bound=.03); ok=np.isfinite(d); i=np.where(ok,i,0); ok&=(N[i]*m[:,None]).sum(2)>.9; first=ok.argmax(1); good=ok.any(1); b=N[i[np.arange(len(p)),first]]; e=np.degrees(m-b); e[~good]=np.nan
        area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2; E=e.reshape(-1,many,3); share=good.reshape(-1,many).mean(1); mean=np.nanmean(np.where(share[:,None,None]>.6,E,np.nan),1)
        # neighbours across edges whose corners have the same places and directions
        key=np.unique(np.round(np.c_[v*2000,n*200]),axis=0,return_inverse=True)[1].ravel(); g=key[f]; ed=np.sort(np.concatenate([g[:,[0,1]],g[:,[1,2]],g[:,[2,0]]]),1); of=np.tile(np.arange(len(f)),3); o=np.lexsort(ed.T); s=(ed[o][1:]==ed[o][:-1]).all(1); A,B=of[o][:-1][s],of[o][1:][s]
        j=np.linalg.norm(mean[A]-mean[B],axis=1); wj=np.minimum(area[A],area[B]); k=np.isfinite(j)
        if not k.any() or area.sum()<.05: continue
        q=lambda x,w,p:float(x[np.argsort(x)][np.searchsorted(np.cumsum(w[np.argsort(x)])/w.sum(),p)]); en=np.linalg.norm(e,axis=1); ge=np.isfinite(en); we=np.repeat(area,many)
        out[fin]=dict(triangles=len(f),err=(round(q(en[ge],we[ge],.5),2),round(q(en[ge],we[ge],.9),2)),jump=(round(q(j[k],wj[k],.5),2),round(q(j[k],wj[k],.9),2)),area=round(float(area.sum()),2))
    return out
VIEWS=lambda size:{'rear':((-size[1]*1.9-1.2,1.75,size[0]*.5+4.2),(0,size[2]*.42,size[0]*.1)),'front':((size[1]*1.9+1.4,1.75,-size[0]*.5-4.2),(0,size[2]*.42,-size[0]*.1)),'side':((-6.5-size[0]*.2,1.7,.4),(0,size[2]*.42,0))}
def picture(copies,sheet,out,views=('rear','side'),size=(640,400),clear=()):
    rows=[]
    for vn in views:
        at,to=VIEWS(sheet['size'])[vn]; cam=Camera.rough(at,to,size[0]*.98*(np.linalg.norm(np.array(at)-to))/max(sheet['size'][0]*1.05,3),size)
        for mode in('stripes','street'):
            r=[]
            for name,h in copies.items():
                i=shine(buffers(h,cam,size),cam,mode); cv2.putText(i,name,(8,18),0,.5,255,1); r.append(i)
            rows.append(np.hstack(r))
    cv2.imwrite(str(out),np.vstack(rows))
def finishes(sheet): return [k for k,f in sheet['finishes'].items() if f['kind']=='paint' or f['kind']=='trim' and f.get('rough',1)<.25 and f.get('metal',0)<.5],[k for k,f in sheet['finishes'].items() if f['kind']=='glass' and not f.get('lamp')]
if __name__=='__main__':
    import json
    a=Path(sys.argv[1]); body,sheet,_=far.folder(a); p,g=finishes(sheet); c=list(far.rows(a/'mid.glb.bin')); print(numbers(body,c,p+g)); picture(dict(body=heap(body),mid=heap(c)),sheet,sys.argv[2])
