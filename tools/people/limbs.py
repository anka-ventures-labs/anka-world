"""Skin below the head: chest, forearms, hands. The better hand serves both."""
import sys
from skin import *; from scipy.spatial import cKDTree
SZ=4096; R=ROOT+KEY+'/'; side=1 if mk['hand']=='l' else -1; Z=np.load(R+'head_raw.npz'); rest=np.ones(len(F),bool); rest[Z['ff']]=False
b=uv[uf[rest]].reshape(-1,2); u2=uv.copy(); P,n,B,m=layout(X,N,base,F[rest],u2,uf[rest],SZ); idx=np.where(m)
hnd=np.isin(part,['hand'])[F].all(1); 
C=np.zeros((SZ,SZ,3),np.float32); G=np.zeros((SZ,SZ),np.float32); rel=np.zeros((SZ,SZ,3),np.float32)
b=B[idx]; near=(np.abs(b[:,0])>.45)|(b[:,1]>1.15); jj=np.where(near)[0]; idn=(idx[0][jj],idx[1][jj]); q=P[idn]; d,fi,w=S.at(q,ok[S.f].min(1)>.5); col=S.color(fi,w); sn=S.normal(fi,w); nn=n[idn]; nn/=np.linalg.norm(nn,axis=1,keepdims=True); bb=B[idn]; ish=np.abs(bb[:,0])>.45
g=np.where(ish,np.clip((.016-d)/.004,0,1),np.clip((.007-d)/.002,0,1))*np.clip(((sn*nn).sum(1)-.1)/.3,0,1); g[ish&(bb[:,0]*side<0)]=0; g[ish]*=np.clip((cKDTree(S.v[S.lab==2]).query(q[ish],workers=-1)[0]-.010)/.006,0,1)
g[~ish]*=np.clip((cKDTree(S.v[S.lab==2]).query(q[~ish],workers=-1)[0]-.012)/.025,0,1)*np.clip((cKDTree(S.v[S.lab==1]).query(q[~ish],workers=-1)[0]-.006)/.02,0,1)       # no ribs or shadow of a collar on the neck, nor of the hair
C[idn]=col; G[idn]=g; rel[idn]=sn; print('hand texels',ish.sum(),'covered on the good side %.2f'%g[ish&(bb[:,0]*side>0)].mean())
med=np.median(C[G>.9],0); l_=C@np.array([.3,.59,.11],np.float32); bad=((C[...,0]<C[...,2]*1.22)|(l_<.55*med@[.3,.59,.11]))&(G>0); bad=cv2.morphologyEx(bad.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5))); hu=np.zeros((SZ,SZ),np.uint8); hu[idn[0][ish&(np.abs(bb[:,0])>.62)],idn[1][ish&(np.abs(bb[:,0])>.62)]]=1; print('hand x range',np.abs(bb[ish][:,0]).min(),np.abs(bb[ish][:,0]).max()); bad=cv2.dilate(bad*(1-hu),np.ones((45,45))); G*=1-bad; ed=cv2.erode((G>.5).astype(np.uint8),np.ones((15,15))); G=np.where(hu>0,G,G*cv2.GaussianBlur(ed.astype(np.float32),(0,0),5)); g=G[idn]
C1=fill(C,G); skin_=np.median(C[G>.9],0); print('skin',skin_)
# the other side: same place on the body, mirrored
src=np.where((g>.6)&ish)[0]; t=cKDTree(bb[src]*[-1,1,1]); dst=np.where(ish&(bb[:,0]*side<0))[0]; dd,ii=t.query(bb[dst],workers=-1); 
C2=C.copy(); G2=G.copy(); o=np.clip((.004-dd)/.002,0,1); C2[idn[0][dst],idn[1][dst]]=col[src][ii]; G2[idn[0][dst],idn[1][dst]]=o
mi=np.zeros((SZ,SZ),bool); mi[idn[0][dst],idn[1][dst]]=True; bl=cv2.GaussianBlur(C2,(0,0),1.0); C2=np.where(mi[...,None],bl,C2)
handtone=np.median(C2[idn[0][ish],idn[1][ish]][g[ish]>.9],0); far=cv2.GaussianBlur((cv2.distanceTransform((G2<.5).astype(np.uint8),cv2.DIST_L2,5)<80).astype(np.float32),(0,0),25)[...,None]
tone=np.where((np.abs(B[...,0])>.3)[...,None],handtone,skin_).astype(np.float32); out=fill(C2,G2)*far+tone*(1-far); out=np.where(m[...,None],out,fill(out,m.astype(np.float32))).astype(np.float32)
# where the head's picture ends the body takes over its colour, and goes back to its own over 12 cm
hd_=np.asarray(Image.open(R+'out/head_albedo.png').convert('RGB')).astype(np.float32); ab=Z['ab']; uh=(uv-ab[:2])/(ab[2:]-ab[:2]); shared=np.intersect1d(F[Z['ff']],F[rest]); look=lambda im,U:cv2.remap(cv2.GaussianBlur(im,(0,0),im.shape[0]/300),np.float32(U[:,:1]*im.shape[1]),np.float32((1-U[:,1:])*im.shape[0]),cv2.INTER_LINEAR)[:,0]
def of(faces): c=np.zeros(len(X),int); c[F[faces].ravel()]=uf[faces].ravel(); return c[shared]
jump=look(hd_,uh[of(Z['ff'])])-look(out,uv[of(np.where(rest)[0])]); print('seam at the neck, before: median jump',np.abs(np.median(jump,0)).round(1)); s2=4; q=P[::s2,::s2].reshape(-1,3); d_,i_=cKDTree(X[shared]).query(q,k=24,workers=-1); w_=1/(d_+.01)**2; w_/=w_.sum(1,keepdims=True); k_=np.clip(1-d_[:,:1]/.12,0,1); k_=k_*k_*(3-2*k_); fix=((jump[i_]*w_[...,None]).sum(1)*k_).reshape(SZ//s2,SZ//s2,3).astype(np.float32); out=out+cv2.resize(cv2.GaussianBlur(fix,(0,0),3),(SZ,SZ))*m[...,None]
L=out@np.array([.3,.59,.11],np.float32); h1=cv2.GaussianBlur(np.clip((L-cv2.GaussianBlur(L,(0,0),9))/255,-.06,.06),(0,0),1.); gx,gy=cv2.Sobel(h1,cv2.CV_32F,1,0),cv2.Sobel(h1,cv2.CV_32F,0,1); nm=np.dstack([-gx,gy]); nm=np.dstack([nm,np.sqrt(np.clip(1-(nm**2).sum(-1),.05,1))])
sur=np.dstack([np.full((SZ,SZ),.13*255)+h1*200,np.full((SZ,SZ),255),np.zeros((SZ,SZ))])
sv=lambda a,n_,s: Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8)).resize((s,s),Image.LANCZOS).save(R+'out/'+n_)
sv(out,'body_albedo.png',4096); sv((nm*.5+.5)*255,'body_normal.png',4096); sv(sur,'body_surface.png',512)
me=gl.mesh(X,F[rest],N,t=uv,g=uf[rest],tx=gl.tex(Image.fromarray(out.astype(np.uint8))),lit=0.); ms=[]
for s_ in (side,-side):
    at=X[(part=='hand')&(X[:,0]*s_>0)].mean(0); ms+=[gl.draw([me],y,at,.1,(420,480)) for y in (0,1.57*s_)]
ms.append(gl.draw([me],0,X[part=='neck'].mean(0)+[0,-.08,0],.16,(480,480))); gl.sheet(ms,'o1.png')
