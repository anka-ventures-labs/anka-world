"""Where the pillar's sheet runs on beneath the wing: a line on the wing's own surface, below the visible gap. -> corner.json"""
from body import *
band.C=np.load('band.npz')['C']; band.grid(); J=json.load(open('corner.json')); W=np.array(J['foot'][-1]); F=np.array(J['foot'])
def pt(z,y):   # the wing at a given height and station
    k=(band.P[:,1]>.95)&(band.P[:,0]<-.6)&(band.P[:,2]<-.6); d=np.hypot(band.P[k,2]-z,band.P[k,1]-y); i=np.nonzero(k)[0][d.argmin()]; u,v=band.U[i],band.V[i]
    for _ in range(12):
        p=band.eval(np.array([u]),np.array([v]))[0]; e=1e-3; a=(band.eval(np.array([u+e]),np.array([v]))[0]-p)/e; b=(band.eval(np.array([u]),np.array([v-e]))[0]-p)/-e; s=np.linalg.solve(np.array([[a[2],b[2]],[a[1],b[1]]]),[z-p[2],y-p[1]]); u,v=u+np.clip(s[0],-.05,.05),min(v+np.clip(s[1],-.03,.03),.9)
    return band.eval(np.array([u]),np.array([v]))[0]
l=np.array(J['dlo_low']); l=l[np.argsort(l[:,2])]; ZE=-.80; E=np.array([np.interp(ZE,l[:,2],l[:,i]) for i in range(3)]); J['belt']=resample(np.vstack([E,l[l[:,2]>ZE+.003]]),120).tolist()
zs=np.array([-1.105,-1.07,-1.035,-1.0,-.965,-.93,-.90,-.87,-.84]); ys=np.array([1.028,1.031,1.033,1.034,1.034,1.034,1.035,1.038,1.0435]); L=np.array([pt(z,y) for z,y in zip(zs,ys)]+[E]); print(L.round(3).tolist())
s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]; L=PchipInterpolator(s,L)(np.linspace(0,s[-1],120)); J['under']=L.tolist()
C=np.array(J['crease']); c=np.array([np.interp(-1.094,C[:,2],C[:,i]) for i in range(3)]); cl=np.array(J['cowl_h']); cl=cl if cl[0,0]<cl[-1,0] else cl[::-1]; J['cowl_c']=resample(np.vstack([L[:1],c,cl]),240).tolist(); print(c.round(3),cl[0].round(3))
# the wing just below the gap, for the pillar to continue
P=[]
for f in resample(F[:-1],24):
    u,v,_=band.foot(f[None]); P+=[band.eval(u,np.maximum(v-d,0))[0] for d in(.006,.014,.022)]
J['skin']=np.array(P).tolist(); json.dump(J,open('corner.json','w'))
