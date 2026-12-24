"""The pattern of the wheel from one photograph taken almost face on: turned onto itself five times, so that what the blades mirror cancels out."""
import cv2,numpy as np,json,os,sys
from scipy.optimize import minimize
im=cv2.imread(sys.argv[1]).astype(np.float32); k=im.shape[0]/700.   # "VF8 wheel.jpg"
N=900; a=np.linspace(-1.04,1.04,N); X,Y=np.meshgrid(a,-a)
def flat(p):
    cx,cy,rx,ry,t=p; c,s=np.cos(t),np.sin(t); u,v=X*rx,-Y*ry; return cv2.remap(im,((cx+c*u-s*v)*k).astype(np.float32),((cy+s*u+c*v)*k).astype(np.float32),cv2.INTER_LINEAR)
def five(q): return np.stack([cv2.warpAffine(q,cv2.getRotationMatrix2D(((N-1)/2,(N-1)/2),72*i,1),(N,N)) for i in range(5)])
R=np.hypot(X,Y); ring=(R<.98)&(R>.25)
def cost(p):
    q=five(cv2.GaussianBlur(flat(p),(0,0),3).mean(2)); return float(np.abs(q-np.median(q,0))[:,ring].mean())
full=lambda q:(q[0],q[1],256.,256.*q[2],q[3])
best=min((minimize(lambda q:cost(full(q)),(540,y,.95,0.),method='Nelder-Mead',options=dict(initial_simplex=[(540,y,.95,0),(545,y,.95,0),(540,y+6,.95,0),(540,y,.98,0),(540,y,.95,.03)],xatol=.02,fatol=1e-3,maxiter=300)) for y in(388,398)),key=lambda o:o.fun); print(best.x.round(3),best.fun); p=full(best.x)
F=five(flat(p)); q=np.median(F,0).astype(np.uint8); g=np.median(F.min(3),0)
import shapely.geometry as sg, shapely.ops as so
m=((cv2.GaussianBlur(g,(0,0),1.5)>165)&(R<1.0)&(R>.17)).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
c,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
P=[sg.Polygon((a[:,0]-[(N-1)/2]*2)*[1,-1]/((N-1)/2/1.04)).buffer(0) for a in c if len(a)>60]
big=[p for p in P if p.area>.05]; small=[p for p in P if p.area<.05]
from shapely import affinity
ang=lambda p:np.degrees(np.arctan2(p.centroid.y,p.centroid.x))
def mean(L):
    "all five laid onto the first, what three of them cover"
    a0=ang(L[0]); Q=[affinity.rotate(p,-72*round((ang(p)-a0)/72),origin=(0,0)) for p in L]; n=np.linspace(-1.02,1.02,1400); X1,Y1=np.meshgrid(n,n); import shapely; s=sum(shapely.contains_xy(p,X1.ravel(),Y1.ravel()).reshape(X1.shape).astype(int) for p in Q); k,_=cv2.findContours((s>=3).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); k=max(k,key=cv2.contourArea)[:,0]; return sg.Polygon(np.c_[n[k[:,0]],n[k[:,1]]]).simplify(.006)
fr,tr=mean(big),mean(small); d=round((ang(tr)-ang(fr))/72)*72; tr=affinity.rotate(tr,-d,origin=(0,0)); print('frame',ang(fr),np.round(fr.exterior.coords,3).tolist()); print('corner',ang(tr),np.round(tr.exterior.coords,3).tolist())
json.dump(dict(about="The bright faces of the wheel as fractions of the rim's outer radius, seen from outside, x to the right, y up; one fifth, the rest by turns of 72 degrees. From VF8 wheel.jpg",frame=np.round(fr.exterior.coords,4).tolist(),corner=np.round(tr.exterior.coords,4).tolist()),open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../measured/wheel.json'),'w'))
