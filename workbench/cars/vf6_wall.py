"""s6.py OUT.png TAG:SMOOTH ... : the VF 6's wall by itself, stripes from side, rear quarter and rear, its waver and what it misses."""
import sys,os,numpy as np,cv2,io,contextlib; sys.path[:0]=[os.environ['ENGINE']+'/recipes/cars/vinfast_vf6']; import skins,gloss; from tools.vehicles.photos import Camera
from scipy.spatial import cKDTree
rows=[]
for tag,sm in [a.split(':') for a in sys.argv[2:]]:
    skins.SMOOTH=float(sm); log=io.StringIO()
    with contextlib.redirect_stdout(log): S,_=skins.band()
    P,w=skins.places(); d=S.foot(P)[2]*1000; n=1100,360; gu,gv=np.linspace(0,skins.S3,n[0]),np.linspace(0,1,n[1]); U,V=np.meshgrid(gu,gv,indexing='ij'); X=S.eval(U.ravel(),V.ravel()); N=S.frame(U.ravel(),V.ravel())[2]; i=np.arange(n[0]*n[1]).reshape(n)
    f=np.concatenate([np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:]],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,3)]); g=np.cross(X[f[:,1]]-X[f[:,0]],X[f[:,2]]-X[f[:,0]]); f=np.where(((g*N[f[:,0]]).sum(1)<0)[:,None],f[:,::-1],f)
    H={('b','paint'):[(X,N,f),(X*[-1,1,1],N*[-1,1,1],f[:,::-1])]}; r=[]
    for at,to,foc in(((6.2,1.35,.1),(0,.8,.15),1180),((1.9,1.35,5.4),(.15,.75,1.7),1250),((0,1.2,5.6),(0,.75,1.7),1400)):
        c=Camera.rough(np.array(at),np.array(to),foc,(860,500)); r.append(gloss.shine(gloss.buffers(H,c,(860,500)),c,'stripes'))
    def waver(where,far=.12):
        k=np.flatnonzero(where)[::29]; T=cKDTree(X); t=np.cross([0,1.,0],N[k]); t/=np.linalg.norm(t,axis=1)[:,None]; a,b=T.query(X[k]+t*far)[1],T.query(X[k]-t*far)[1]; x=np.degrees(np.linalg.norm(N[a]+N[b]-2*N[k],axis=1)); return [round(float(np.percentile(x,p)),2) for p in(50,90)]
    tail=P[:,2]>1.7
    m=f'{tag} doors {waver((np.abs(X[:,2])<1)&(X[:,1]>.45)&(X[:,1]<.95))} tail {waver((X[:,2]>1.8)&(X[:,0]>.1)&(X[:,1]>.4))} missed mm {np.percentile(d,[50,90]).round(1).tolist()} tail {np.percentile(d[tail],[50,90]).round(1).tolist()}'; print(m,flush=True); cv2.putText(r[0],m,(6,20),0,.42,255,1); rows.append(np.hstack(r))
cv2.imwrite(sys.argv[1],np.vstack(rows))
