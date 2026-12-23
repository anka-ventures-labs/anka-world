"""The same 478 face landmarks on any head, in 3D."""
import sys; sys.path.insert(0,'lab')
from scan import *; import gl,mediapipe as mp
from mediapipe.tasks.python import vision,BaseOptions
D=vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions('lab/face.task'),num_faces=1,min_face_detection_confidence=.2,min_face_presence_confidence=.2))
def find(meshes,v,f,at,half=.17,S=900,views=((0,0),(.45,0),(-.45,0),(0,.3),(0,-.3)),save=None):
    got=[];ims=[]
    for yaw,pit in views:
        im=gl.draw(meshes,yaw,at,half,(S,S),pit); r=D.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.asarray(im).copy())); ims.append(im)
        if not r.face_landmarks: print('no face',yaw,pit); continue
        p=np.array([[a.x,a.y,a.z] for a in r.face_landmarks[0]]); pos=gl.positions(v,f,yaw,at,half,(S,S),pit)
        x=(p[:,0]*S).astype(int).clip(0,S-1); y=(p[:,1]*S).astype(int).clip(0,S-1); q=pos[y,x]
        fw=np.array([np.sin(yaw)*np.cos(pit),np.sin(pit),np.cos(yaw)*np.cos(pit)]); n=np.stack([np.gradient(pos,axis=1)[y,x],np.gradient(-pos,axis=0)[y,x]],1); n=np.cross(n[:,0],n[:,1]); n/=np.linalg.norm(n,axis=1,keepdims=True)
        c=n@fw; q[~(c>.45)]=np.nan; got.append((q,np.where(c>.45,c**2,0)))
        a=np.asarray(im).copy(); a[y,x]=[0,255,0]; ims[-1]=Image.fromarray(a)
    w=np.stack([g[1] for g in got]); q=np.nan_to_num(np.stack([g[0] for g in got])); s=w.sum(0); o=(q*w[...,None]).sum(0)/np.maximum(s,1e-9)[:,None]; spread=np.sqrt((w*((q-o)**2).sum(2)).sum(0)/np.maximum(s,1e-9)); o[s<.3]=np.nan
    print('landmarks',int((s>=.3).sum()),'spread between views mm: median %.2f p90 %.2f'%tuple(1000*np.quantile(spread[s>=.3],[.5,.9])))
    if save: gl.sheet(ims[:3],save)
    return o
if __name__=='__main__':
    KEY=sys.argv[1]; FINE=len(sys.argv)>2; b=np.load(ROOT+KEY+'/body.npz',allow_pickle=True); s=json.load(open(f'lab/{KEY}.json')); v,f,t,g=load(KEY,s['stem'])
    at=b['P'][b['part']=='head'].mean(0)+[0,-.01,0]; tx=gl.tex(Image.open(ROOT+KEY+'/color8k.jpg'))
    if FINE: A=find([gl.mesh(v,f,t=t,g=g,tx=tx,lit=.0)],v,f,at,S=1800,half=.13,views=((0,0),(.25,0),(-.25,0))); np.savez(ROOT+KEY+'/fine.npz',scan=A); sys.exit()
    A=find([gl.mesh(v,f,t=t,g=g,tx=tx,lit=.0)],v,f,at,save='o1.png')
    P,F=b['P'],b['F']; B=find([gl.mesh(P,F,c=np.tile([.87,.68,.58],(len(P),1)),lit=.7)],P,F,at,save='o2.png')
    import igl; ok=~np.isnan(B[:,0]); d,fi,c=igl.point_mesh_squared_distance(B[ok].astype(float),P.astype(float),F.astype(np.int64))[:3]
    e=np.linalg.norm(A-B,axis=1); print('scan to model mm median',np.nanmedian(e)*1000)
    np.savez(ROOT+KEY+'/marks.npz',scan=A,model=B); np.savez(ROOT+KEY+'/mhr_marks.npz',ok=ok,face=fi,point=c)
