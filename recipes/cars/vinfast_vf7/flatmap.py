"""Lines laid on the wall sheet, in its flat metres."""
import pickle
from band import *
from trace import Lines
from vehicles import panels
import shapely.geometry as sg
TR=Lines(); SK=pickle.load(open('skins.pkl','rb'))
for S in SK.values(): S.g=lambda t,n:A([t[i+1:i+4].mean() for i in range(n)])
def laid(o,D,S,F):
    "panels.lay for all rays at once"
    W=S.P-o; see=np.where((-W*S.N).sum(1)>0,0,9.); U=np.empty(len(D)); V=U.copy()
    for a,r in enumerate(D):
        t=W@r; e=np.linalg.norm(W-t[:,None]*r,axis=1)+see; k=np.nonzero(e<e.min()+.03)[0]; i=k[np.argmin(t[k]+e[k]*20)]; U[a],V[a]=S.U[i],S.V[i]
    for _ in range(14):
        X=S.eval(U,V); a,b,_n=S.frame(U,V); M=np.stack([a,b,-D],2)+1e-12*np.eye(3); x=np.linalg.solve(M,(o-X)[...,None])[...,0]
        U=np.clip(U+np.clip(x[:,0],-.1,.1),S.tu[0],S.tu[-1]); V=np.clip(V+np.clip(x[:,1],-.1,.1),S.tv[0],S.tv[-1])
    return F.to(U,V)
class Skin:
    def __init__(s,S): s.S=S; s.b=getattr(S,'base',S) if S.__class__.__name__=='Creased' else S; s.F=panels.Flat(s.b)
    def lay(s,v,p,step=None):
        r=v.endswith("'"); c=K[v.rstrip("'")]; c=c if r else Mir(c); p=A(p,float)
        if step: p=resamp(p,step)
        return laid(c.place,c.sight(p),s.b,s.F)
    def tr(s,n,v,m=26):
        p=A(TR[n]['tr'][v]); p=resamp(p,1.0); p=p[np.linspace(0,len(p)-1,m).astype(int)]; return s.lay(v,p)
    def on(s,P,ext=0.): return panels.on(s.b,s.F,P,n=60,ext=ext)
    def at(s,q,h=0.):
        u,v=s.F.back(np.atleast_2d(q)); return s.S.eval(u,v)+s.S.frame(u,v)[2]*np.reshape(h,(-1,1))
def ext(q,a=.0,b=.0):
    q=A(q,float); k=min(3,len(q)-1); n=lambda d:d/np.linalg.norm(d)
    if a: q=np.vstack([q[0]+n(q[0]-q[k])*a,q])
    if b: q=np.vstack([q,q[-1]+n(q[-1]-q[-1-k])*b])
    return q
from vehicles.crease import Creased
def folds():
    "pressed lines, seen in the photographs as breaks in the reflections: places traced, heights estimated"
    B,HD=Skin(SK['band']),Skin(SK['bonnet'])
    def even_(q,k,a,n=60):
        "a fold is a clean curve, a trace is not: one height for each place along axis a, so that it cannot double back"
        t=np.linspace(np.percentile(q[:,a],3),np.percentile(q[:,a],97),n); m=(t[0]+t[-1])/2; w=np.ptp(t)/2; o=np.polyval(np.polyfit((q[:,a]-m)/w,q[:,1-a],k),(t-m)/w); return np.stack([t,o] if a==0 else [o,t],1)
    sh=B.lay('g7',resamp(A([(1330,1500),(1640,1488),(1900,1478),(2130,1465),(2400,1427),(2700,1406),(3000,1402),(3250,1401),(3370,1404)]),60)); sh=even_(sh,4,0); n=len(sh); h=np.interp(np.linspace(0,1,n),[0,.25,.6,.93,1],[0,.003,.005,.004,0])
    SK['band']=Creased(SK['band'],[dict(line=sh,high=h,wide=(.09,.14),sharp=.016)])
    r1=HD.lay('g4',resamp(A([(2205,1262),(2175,1330),(2130,1410),(2070,1500),(1990,1610)]),30)); r1=even_(r1,2,1)[::-1]; n=len(r1); h=np.interp(np.linspace(0,1,n),[0,.12,.3,.6,1],[0,.004,.009,.006,0])
    SK['bonnet']=Creased(SK['bonnet'],[dict(line=r1,high=h,wide=(.12,.18),sharp=.022)])
if __name__=='__main__':
    import cv2
    B=Skin(SK['band']); U,V=B.F.pu[-1],B.F.pv[-1]; print(U,V,B.F.sym)
    im=np.full((int(V*600)+40,int(U*600)+40,3),255,np.uint8); rng=np.random.default_rng(1)
    todo=[(n,'g7') for n in('doorF','doorB','doorR','clad','belt','flap','archF','archR','quarter','seamF','seamR','hatchT')]+[(n,'far') for n in('stripT','stripB','lampO','intake','chinT','bonnet')]+[(n,'g9') for n in('hatchL','hatchS','panelT','stripRC','tri','rglass','panelB','clamp','stripRB','stripRT')]+[(n,'g8') for n in('hatchS','clamp','stripRT','stripRB','hatchL')]+[('bonnet','3'),('stripT','3'),('belt','3'),('hatchS','3'),('quarter','3')]
    for n,v in todo:
        q=B.on(L3[n]) if v=='3' else B.tr(n,v); c=tuple(int(x) for x in rng.integers(0,190,3)); z=np.int32(np.c_[q[:,0]*600+20,im.shape[0]-20-q[:,1]*600]); cv2.polylines(im,[z],False,c,2); cv2.putText(im,n+':'+v,tuple(int(x) for x in z[len(z)//2]),0,.42,c,1)
    for z in np.arange(-2,2.1,.5):
        pass
    cv2.imwrite('c/fm.png',im)
