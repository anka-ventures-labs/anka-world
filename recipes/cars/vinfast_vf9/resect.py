"""Place further views on the solved marks: resect.resect(view, marks) -> Camera, misses."""
import json,numpy as np,ba,crop,marks as K
from ba import Camera,key
from scipy.optimize import least_squares
def resect(v,mk,pts,start=None):
    size=crop.load(v).size; a,t,f=ba.G[v]
    X=np.array([np.array(pts[key(n)[0]])*[(key(n)[1] or 1),1,1] for n in mk]); P=np.array([mk[n] for n in mk],float)
    f0=np.log(size[0]*f/36); s=2*size[0]/1500
    def r(c):
        q,d=Camera(c,size).project(X); e=((q-P)/s).ravel(); e=np.sign(e)*np.sqrt(np.log1p(e**2/9)*9)
        return np.r_[e,np.minimum(d-.05,0)*100,(c[6]-f0)/ba.WIDE_FREE.get(v,.08),c[7]/.03,c[8]/.01]
    best=None
    for g in ([start.c] if start is not None else [Camera.rough(np.array(a)*[1,1,m],t,np.exp(f0),size).c for m in (.8,1,1.3)]):
        o=least_squares(r,g,x_scale='jac',max_nfev=200)
        if best is None or o.cost<best.cost: best=o
    c=Camera(best.x,size); e=(c.project(X)[0]-P)/(size[0]/1500)
    return c,{n:tuple(x.round(1)) for n,x in zip(mk,e)}
def patches(v,cam,pts,names,out,half=45,zoom=4,cols=6):
    from PIL import Image,ImageDraw
    im=crop.load(v); W=half*2*zoom; 
    s=Image.new('RGB',(cols*(W+6),((len(names)-1)//cols+1)*(W+20)))
    for i,n in enumerate(names):
        k,sg=key(n); q=cam.project(np.array(pts[k])*[(sg or 1),1,1])[0][0]; x,y=q.round().astype(int)
        t=im.crop((x-half,y-half,x+half,y+half)).resize((W,W),Image.LANCZOS); d=ImageDraw.Draw(t)
        for j in range(0,2*half+1,10):
            c=(255,230,0) if j!=half else (255,0,0)
            if j%10==0: d.line((j*zoom,0,j*zoom,6),fill=c); d.line((0,j*zoom,6,j*zoom),fill=c)
        for a in range(-40,41,20): 
            d.line(((a+half)*zoom,0,(a+half)*zoom,W),fill=(120,120,0) if a else (255,0,0)); d.line((0,(a+half)*zoom,W,(a+half)*zoom),fill=(120,120,0) if a else (255,0,0))
        o=(i%cols*(W+6),i//cols*(W+20)); s.paste(t,(o[0],o[1]+16)); ImageDraw.Draw(s).text(o,f'{n} ({x},{y})',fill=(255,255,255))
    s.save(out,quality=85)
