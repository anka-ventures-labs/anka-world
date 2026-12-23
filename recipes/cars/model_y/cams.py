# Puts the photogrammetry cameras into the car's frame, using the marked points and the known wheelbase, then refines everything together.
import numpy as np,json,sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
from PIL import Image
from marks import pixels
import os
Image.MAX_IMAGE_PIXELS=None
def size(v):
    return Image.open(f'../ref/full/{v}.jpg').size if os.path.exists(f'../ref/full/{v}.jpg') else Image.open(f'../ref/big/{v}.jpg').size
def proj(c,X):   # c: rvec3, centre3, log f, cx, cy, k1 ; pixels
    Y=R.from_rotvec(c[...,:3]).apply(X-c[...,3:6]); q=Y[:,:2]/Y[:,2:]; r=1+c[...,9:10]*(q**2).sum(1,keepdims=True); return q*r*np.exp(c[...,6:7])+c[...,7:9]
if __name__=='__main__':
    import pycolmap   # only to solve the cameras again
    B=json.load(open('ba.json')); rec=pycolmap.Reconstruction(sys.argv[1]); S={}
    for im in rec.images.values():
        if not im.has_pose: continue
        P=im.cam_from_world(); cam=rec.cameras[im.camera_id]; f,cx,cy,k=cam.params; S[im.name[:3]]=(np.array(P.rotation.matrix()),np.array(im.projection_center()),f,cx,cy,k)
    obs=[]
    for n,v,x,y in pixels():
        w,h=size(v); s=w/1920; obs.append((n[:-1] if n.endswith('R') else n,-1 if n.endswith('R') else 1,v,x*s,y*s))
    PT={k:np.array(p) for k,p in B['points'].items()}
    use=[o for o in obs if o[2] in S]; X=np.array([PT[o[0]]*[o[1],1,1] for o in use]); uv=np.array([o[3:] for o in use])
    # similarity car->sfm: start from the camera centres of the two views both solutions know
    def cam(v,rv,ls,t):
        Rm,C,f,cx,cy,k=S[v]; A=R.from_rotvec(rv).as_matrix(); return A,np.exp(ls)
    def full(p):
        A=R.from_rotvec(p[:3]).as_matrix(); out={}
        for v,(Rm,C,f,cx,cy,k) in S.items(): out[v]=np.concatenate([R.from_matrix(Rm@A).as_rotvec(),A.T@(C-p[4:7])/np.exp(p[3]),[np.log(f),cx,cy,k]])
        return out
    def res(p):
        c=full(p); return ((proj(np.array([c[o[2]] for o in use]),X)-uv)/8).ravel()
    best=None
    for v in ('044','045'):   # orientation from one view of the old solution
        b=np.array(B['cams'][v]); Rc=R.from_rotvec(b[:3]).as_matrix(); Rm,C,*_=S[v]; A=Rm.T@Rc; o=[u for u in ('044','045') if u!=v][0]; 
        sc=np.linalg.norm(S[o][1]-C)/np.linalg.norm(np.array(B['cams'][o][3:6])-b[3:6]); p=np.concatenate([R.from_matrix(A).as_rotvec(),[np.log(sc)],C-sc*A@b[3:6]])
        r=least_squares(res,p,loss='soft_l1',x_scale='jac',max_nfev=300)
        if best is None or r.cost<best.cost: best=r
    c=full(best.x); e=np.linalg.norm(proj(np.array([c[o[2]] for o in use]),X)-uv,axis=1); print('car frame: median',np.median(e).round(1),'px of',size('045')[0],'wide; worst',sorted(((round(a,1),o[0],o[2]) for a,o in zip(e,use)),reverse=True)[:8])
    A=R.from_rotvec(best.x[:3]).as_matrix(); pts=np.array([A.T@(p.xyz-best.x[4:7])/np.exp(best.x[3]) for p in rec.points3D.values()]); 
    for v in sorted(c): print(v,c[v][3:6].round(2),'f35 %.0f'%(np.exp(c[v][6])/size(v)[0]*36))
    g=pts[(abs(pts[:,0])<4)&(abs(pts[:,2])<5)&(pts[:,1]<.25)]; print('ground points',len(g),'height',np.percentile(g[:,1],[10,50,90]).round(3)); np.save('sfm_pts.npy',pts)
    json.dump({v:x.tolist() for v,x in c.items()},open('cams0.json','w'))
