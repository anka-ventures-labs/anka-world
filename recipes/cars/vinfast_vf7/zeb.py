"""Stripes of light mirrored in the large sheets, before any panel is cut: zeb.py OUT [nofold]. Even curves are good, waves and rings are dents."""
import sys,cv2,numpy as np,quick as Q
import flatmap as F
from vehicles.photos import Camera
def stripes(R,rough):
    y=R[...,1]; e=np.degrees(np.arcsin(np.clip(y,-1,1))); s=.5+.5*np.tanh(6*np.sin(np.radians(e*18))); s=np.where(y<0,.12+.12*s,.1+.9*s); return s[...,None]*np.ones(3)
def show(SK,out,views=('side','front','tail','top')):
    Q.env=stripes; Q.FIN['paint']=((.95,.95,.95),1,0,0); Q.FIN['x']=((.0,.0,.0),0,.9,0); H={}
    for n in('band','bonnet','roof'):
        S=SK[n]; m,k=S.shape; i=np.arange(m*k).reshape(m,k); f=np.r_[np.c_[i[:-1,:-1].ravel(),i[1:,:-1].ravel(),i[1:,1:].ravel()],np.c_[i[:-1,:-1].ravel(),i[1:,1:].ravel(),i[:-1,1:].ravel()]]
        for s in(1,-1): H.setdefault(('body','paint'),[]).append((S.P*[s,1,1],S.N*[s,1,1],f))
    V=dict(side=((-6,1.2,.1),(0,.8,.1)),front=((-3.0,1.6,-4.6),(0,.75,-.6)),tail=((-2.6,1.6,4.7),(0,.8,.5)),top=((-1.6,2.6,-4.4),(0,.9,-1.2)))
    I=[Q.draw(H,Camera.rough(*V[v],1250,(1280,640)),900) for v in views]; cv2.imwrite(out,np.vstack([np.hstack(I[:2]),np.hstack(I[2:])]),[1,90])
if __name__=='__main__':
    if 'nofold' not in sys.argv: F.folds()
    show(F.SK,sys.argv[1])
