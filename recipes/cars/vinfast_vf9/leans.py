"""The creases of the body: where each runs, and how far the paint leans on either side of it. leans.py [PHOTOGRAPHS...] measures them again, in WORK/ph;
measured/leans.json holds the lines and what was taken. Lines: places on the car (metres), read off lean.unrolled, where a crease lies in the same place in
every photograph and a mirrored edge does not."""
import json,sys,numpy as np,tools_path,field
from tools_path import MEASURED
from tools.vehicles import lean,panels
from tools.vehicles.crease import Creased
from scipy.ndimage import gaussian_filter1d
KEYS=('axis','keep','sharp','crest')
def rows(): return json.load(open(MEASURED/'leans.json'))
def flat(S,F,P,deg,n=60):
    """A clean curve in flat metres through places on the car. What a trace is off by a millimetre would tilt the paint beside it."""
    u,v,_=S.foot(np.array(P,float)); q=F.to(u,v); m,w=q[:,0].mean(),np.ptp(q[:,0])/2; t=np.linspace(q[0,0],q[-1,0],n); return np.c_[t,np.polyval(np.polyfit((q[:,0]-m)/w,q[:,1],deg),(t-m)/w)]
def strip(S,F,q,**k):
    l=flat(S,F,q['line'],q['deg']); each=lambda a:np.interp(np.linspace(0,1,len(l)),np.linspace(0,1,np.size(a)),np.atleast_1d(a))
    return lean.Strip(S,F,l,each(q['up']),each(q['down']),**{a:q[a] for a in KEYS if a in q},**k)
def shelf(S,F,n=160,sharp=.004,step=.0015):
    """The bumper's shelf, as deep as the lines above and below it say (field.SHELF): a fold that does not come back below it."""
    H=field.SHELF; u=np.linspace(H['u'][0],field.END,n); at=lambda k:np.interp(u,H['u'],H[k]); f=lambda y:np.stack([F.to(np.full(80,a),np.linspace(0,1,80))[np.argmin(np.abs(S.eval(np.full(80,a),np.linspace(0,1,80))[:,1]-b))] for a,b in zip(u,y)])
    fine=lambda y:np.stack([[np.interp(a,S.gu,F.pu),np.interp(np.interp(b,S.eval(np.full(80,a),np.linspace(0,1,80))[:,1],np.linspace(0,1,80)),S.gv,F.pv)] for a,b in zip(u,y)])
    o,i=fine(at('outer')),fine(at('inner')); calm=lambda a:gaussian_filter1d(a,8,mode='nearest'); wide=calm(i[:,1]-o[:,1]); o[:,1]=calm(o[:,1]); d=np.arange(-.36,.06,step)
    h=np.clip(1-d[None]/wide[:,None],0,1)*calm(S.F.deep(u))[:,None]; return dict(line=o,across=d,rise=gaussian_filter1d(h,sharp/step,axis=1,mode='nearest'),inner=np.c_[i[:,0],o[:,1]+wide])
def pressed(W):
    """The body's sheet with its creases, the flat that both share, the creases as lines, and where the shelf ends under the tailgate."""
    F=panels.Flat(W); f=[shelf(W,F)]+[strip(W,F,q,stations=120).fold(q['above'],q['below'],q['ends']) for q in rows().values()]; return Creased(W,f,table=.0025),F,[q['line'] for q in f],f[0]['inner']
if __name__=='__main__':
    import cv2,car,skins
    from tools.vehicles.photos import Camera
    class Mirrored:
        "a photograph of the left side, as one of the right"
        def __init__(s,c): s.c=c; s.place=c.place*[-1,1,1]
        def project(s,p): return s.c.project(np.asarray(p,float)*[-1,1,1])
    W=skins.wrap(); F=panels.Flat(W); V={}; W=Creased(W,[shelf(W,F)],table=.0025)
    for n in sys.argv[1:] or ('b3','b2','h3','h1','a3','a2','g2','m2'):
        c=skins.cams[n]; V[n]=lean.View(Mirrored(c) if c.place[0]<0 else c,cv2.imread(str(tools_path.WORK/'ph'/(n+'.jpg'))),car.G,name=n,wide=1920)
    for n,q in rows().items():
        s=strip(W,F,q); v=[V[a] for a in q['seen'] if a in V]; print(n,'taken',q['above'],q['below'],'\n  found',lean.measure(v,[s],knots=len(q['above']))[0] if v else '')
