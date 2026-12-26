"""Traces: rough clicks pulled onto the real edge in the photograph, carried to other photographs over a rough surface, and pulled again."""
import json,sys,cv2,numpy as np
from pathlib import Path
from scipy.ndimage import map_coordinates,gaussian_filter1d
from ba import load
from crop import photo,piece
from vehicles.photos import dense
K=load('cam0.json')
_g={}
def grey(v):
    v=v.rstrip("'")
    if v not in _g: _g[v]=cv2.GaussianBlur(cv2.cvtColor(photo(v),cv2.COLOR_BGR2LAB)[...,0],(0,0),1.0 if v!='rear' else .7).astype(np.float32)
    return _g[v]
def resamp(p,step):
    p=np.asarray(p,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; k=np.r_[True,np.diff(s)>1e-6]; s,p=s[k],p[k]; n=max(6,int(s[-1]/step)); t=np.linspace(0,s[-1],n)
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(s,p)(t)
def snap(v,pts,kind='edge',w=14,step=6,along=2.5,bend=1.0,closed=False,smooth=1.5):
    """kind: 'dark' a dark line, 'light' a light one, 'edge' any step, 'L' brighter on the left of the direction of travel (in the picture), 'R' on the right."""
    k=.5 if v.startswith('rear') else 1; w=w*k; step=step*k; P=resamp(pts,step); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; N=np.c_[T[:,1],-T[:,0]]   # left of travel, y down
    o=np.arange(-w-8*k,w+8*k+.01,.5*k); Q=P[:,None]+o[None,:,None]*N[:,None]
    G=map_coordinates(grey(v),[Q[...,1],Q[...,0]],order=1,mode='nearest'); G=gaussian_filter1d(G,along,axis=0)
    d=int(round(4)); sh=lambda a:np.roll(G,a,1)
    if kind in('dark','light'):
        m=int(5*2); c=gaussian_filter1d(G,1.5,axis=1); s=np.minimum(np.roll(c,m,1),np.roll(c,-m,1))-c if kind=='dark' else c-np.maximum(np.roll(c,m,1),np.roll(c,-m,1)); R=s
    else:
        g=gaussian_filter1d(G,2.0,axis=1,order=1); R={'edge':np.abs(g),'L':g,'R':-g}[kind]*6
    keep=(np.abs(o)<=w); R=R[:,keep]; oo=o[keep]; C=-R/ (np.percentile(np.abs(R),95)+3) + (oo/w)**2*.35
    n=len(oo); D=np.abs(np.arange(n)[:,None]-np.arange(n)[None]); tr=np.where(D<=4,bend*.12*D**2,1e6); tot=C[0].copy(); back=[]
    for r in C[1:]:
        q=tot[None]+tr; b=q.argmin(1); back.append(b); tot=q[np.arange(n),b]+r
    i=[tot.argmin()]
    for b in back[::-1]: i.append(b[i[-1]])
    i=np.array(i[::-1]); a=gaussian_filter1d(oo[i],smooth,mode='nearest'); 
    strength=R[np.arange(len(i)),i]
    return P+a[:,None]*N, strength
def show(out,v,box,traces,s=1.0,grid=100):
    im=piece(v,*box,s,grid)
    x0,y0=(max(0,box[0]),max(0,box[1])) if s<.8 else box[:2]
    col=[(0,0,255),(0,255,0),(255,128,0),(0,220,255),(255,0,255),(255,255,0)]
    for j,(n,p) in enumerate(traces.items()):
        q=((np.asarray(p)-[x0,y0])*s*8).astype(np.int32); cv2.polylines(im,[q],False,col[j%6],1,cv2.LINE_AA,3); m=q[len(q)//2]//8; cv2.putText(im,n,(int(m[0])+4,int(m[1])-4),0,.45,(0,0,0),3); cv2.putText(im,n,(int(m[0])+4,int(m[1])-4),0,.45,col[j%6],1)
    cv2.imwrite(out,im,[1,88])
class Lines(dict):
    path='traces.json'
    def __init__(s):
        if Path(s.path).exists(): s.update(json.loads(Path(s.path).read_text()))
    def save(s): Path(s.path).write_text(json.dumps(s,separators=(',',':')).replace('},"','},\n"'))
    def put(s,name,v,pts,kind='edge',w=14,off=(0,0),raw=False,**k):
        p=np.asarray(pts,float)+off; q=p if raw else snap(v,p,kind,w,**k)[0]
        s.setdefault(name,dict(kind=kind,tr={}))['tr'][v]=np.round(q,1).tolist(); return q
