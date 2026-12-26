"""Cameras and marks together, as photos.solve does, with two additions: the lens axis may lie off the middle of a cropped picture, and marks
on one plane or at one distance can be held. Run: ba.py marks.json out.json"""
import json,sys
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
import os; from pathlib import Path
sys.path.insert(0,os.path.join(os.environ.get('ATUM') or next((str(p) for p in Path(__file__).resolve().parents if (p/'tools/vehicles').is_dir()),'.'),'tools'))
from vehicles.photos import Camera,_calm,meet
SIZE=dict(g1=(3840,2880),g2=(3840,2880),g3=(3840,2880),g4=(3840,2880),g5=(3840,2880),g6=(3840,2880),g7=(3840,2880),g8=(3840,2880),g9=(3840,2880),blue=(3840,2469),green=(3840,2880),mias=(3840,2880),high=(3840,2880),van=(3840,2560),red=(3840,2469),rear=(1920,926),black=(3840,2880),siam=(1920,1411),cab=(3840,2560),far=(4405,3304))
CROPPED={'blue','mias','red','rear','high','siam','far'}
D=lambda mm,w,h:mm/43.27*np.hypot(w,h)
FOC=dict(blue=D(22,3840,2880),green=D(22,3840,2880),mias=19/22.3*3840*1.08,high=2700,van=50/36*3840,red=70/36*3840,rear=2600,far=9000,siam=28/43.27*2383,cab=17/22.3*3840)
for k in SIZE: FOC.setdefault(k,D(24,3840,2880))
SAME=[('g1','g2','g3','g4','g5','g6','g7','g8','g9'),('blue','green')]
START=dict(g1=((.3,1.0,-5),(0,.8,0)),g2=((-.1,1.6,-5),(0,.8,0)),g3=((-.3,1.7,-5),(-.3,.8,0)),g4=((-.4,1.4,-4.6),(-.3,.8,0)),g5=((-2.6,1.45,-3.9),(-.3,.8,0)),g6=((-5.2,1.5,-.4),(0,.8,-.1)),g7=((-5.2,1.5,0),(0,.8,-.1)),g8=((-2,1.6,4.6),(-.2,.8,0)),g9=((-.2,1.5,5),(0,.8,0)),
 blue=((2.6,1.5,-3.6),(.5,.7,0)),green=((1.8,1.5,-4.2),(.3,.7,0)),mias=((-1.8,1.4,-4),(-.2,.7,0)),high=((-.6,1.75,-4.2),(-.1,.7,0)),van=((-5,1.5,-6.5),(0,.9,0)),red=((3,1.7,-6),(0,.8,0)),rear=((-5,1.6,6.5),(0,.7,0)),black=((.1,1.3,-5.5),(0,.8,0)),far=((0,1.2,-9.2),(0,.8,0)),siam=((1.8,1.6,-4),(.2,.7,0)))
LEN=[('wf_l','wr_l',2.840),('wf_r','wr_r',2.840)]
PLATE=(.520,.110)
class Cam(Camera):
    def __init__(s,c,size,mid=(0,0)): super().__init__(c,size); s.mid=np.array(mid,float)
    def project(s,p): q,z=super().project(p); return q+s.mid,z
    def sight(s,p): return super().sight(np.atleast_2d(p)-s.mid)
    def save(s): return dict(c=s.c.tolist(),size=s.size,mid=s.mid.tolist())
def load(path): return {k:Cam(r['c'],r['size'],r.get('mid',(0,0))) for k,r in json.load(open(path)).items()}
def solve(marks,old=None,sigma=2.0,even=.004,fixed_first=True,views=None,lens=.04,loose=()):
    names=list(marks); at={n:i for i,n in enumerate(names)}
    order=sorted({v for m in marks.values() for v in m['seen']}) if views is None else list(views)
    order=[v for v in order if sum(v in m['seen'] for m in marks.values())>=5]
    X0=np.array([m['at'] for m in marks.values()],float)
    seen={v:[(at[n],m['seen'][v]) for n,m in marks.items() if v in m['seen']] for v in order}
    idx={v:np.array([i for i,_ in s]) for v,s in seen.items()}; px={v:np.array([p for _,p in s],float) for v,s in seen.items()}
    nc=len(order); C0=[]
    for v in order:
        if old and v in old: c=np.r_[old[v].c,old[v].mid/1000]
        else: c=np.r_[Camera.rough(*START[v],FOC[v],SIZE[v]).c,0,0]
        C0.append(c)
    C0=np.array(C0)
    def cams(p): return {v:Cam(c[:9],SIZE[v],c[9:]*1000) for v,c in zip(order,p[:11*nc].reshape(-1,11))}
    pairs=[(at[n],at[n[:-1]+'r']) for n in names if n.endswith('_l') and n[:-1]+'r' in at]
    mid=[at[n] for n in ('vf','vb','fin') if n in at]
    lens_=[(at[a],at[b],d) for a,b,d in LEN if a in at and b in at]
    for e in('pf','pr'):
        for a,b,d in (('l','r',.520),('L','R',.520),('l','L',.113),('r','R',.113)):
            if e+a in at and e+b in at: lens_.append((at[e+a],at[e+b],d))
    def res(p,parts=False):
        X=p[11*nc:].reshape(-1,3); r=[]
        for v,c in zip(order,p[:11*nc].reshape(-1,11)):
            cam=Cam(c[:9],SIZE[v],c[9:]*1000); q,z=cam.project(X[idx[v]]); e=(q-px[v])/(sigma*SIZE[v][0]/1500)
            r.append((_calm(e)).ravel()); r.append(np.minimum(z-.05,0)*100)
            f=.25 if v in('high','rear','mias','far') else lens
            r.append([(c[6]-np.log(FOC[v]))/f,(c[7])/.05,c[8]/.02]); m=.4 if v in CROPPED else .012
            r.append(c[9:]/m)
        for g in SAME:
            k=[order.index(v) for v in g if v in order]
            if len(k)>1:
                A=p[:11*nc].reshape(-1,11)[k][:,[6,7,8]]; r.append(((A-A.mean(0))/[.006,.01,.01]).ravel())
        for a,b in pairs: r.append((X[a]*[-1,1,1]-X[b])/even)
        for a in mid: r.append([X[a,0]/.003])
        for a,b,d in lens_: r.append([(np.linalg.norm(X[a]-X[b])-d)/.004])
        for n,y in(('wf_l',0),('wr_l',0)):
            if n in at: r.append([(X[at[n],1]-.358)/.02, (abs(X[at[n],2])-1.42)/.001])
        r.append(((X-X0)/.5).ravel())
        return np.concatenate([np.ravel(q) for q in r])
    p=np.r_[C0.ravel(),X0.ravel()]
    if fixed_first and not old:
        n=11*nc
        p[:n]=least_squares(lambda c:res(np.r_[c,p[n:]]),p[:n],x_scale='jac',max_nfev=60).x
    # sparsity by trial: which residual depends on which unknown
    base=res(p); 
    S=lil_matrix((len(base),len(p)),dtype=int); rng=np.random.default_rng(0)
    for j in range(len(p)):
        q=p.copy(); q[j]+=1e-4; S[np.nonzero(res(q)!=base)[0],j]=1
    for _ in range(2): p=least_squares(res,p,x_scale='jac',jac_sparsity=S.tocsr(),max_nfev=150).x
    K=cams(p); X=p[11*nc:].reshape(-1,3); miss={}
    for v in order:
        e=np.linalg.norm(K[v].project(X[idx[v]])[0]-px[v],axis=1); miss[v]={names[i]:round(float(d),1) for i,d in zip(idx[v],e)}
    return K,dict(zip(names,X)),miss
def tell(K,X,miss):
    for v,m in miss.items():
        s=sorted(m.items(),key=lambda a:-a[1]); a=np.array(list(m.values())); print(v,'at',K[v].place.round(2),'f',round(K[v].focal),'k',K[v].c[7:9].round(3),'mid',K[v].mid.round(),'median',np.median(a).round(1),'worst',s[:6])
if __name__=='__main__':
    marks=json.load(open(sys.argv[1])); old=load(sys.argv[3]) if len(sys.argv)>3 else None
    K,X,miss=solve(marks,old); tell(K,X,miss)
    for n,x in X.items():
        if not n.endswith('_r'): print(n,x.round(3),end='; ')
    json.dump({k:c.save() for k,c in K.items()},open(sys.argv[2],'w')); json.dump({n:x.tolist() for n,x in X.items()},open(sys.argv[2].replace('.json','_pts.json'),'w'))
