"""The 21 inch wheel: five hooked arms, traced from a photograph of a rear wheel laid flat (measured/wheel). The same wheel is on both
sides, so it is not mirrored: both photographs of the right side show the hooks the same way round."""
import numpy as np,shapely,shapely.geometry as sg,tools_path
from shapely import affinity
from tools.vehicles import wheels as w
from tools.vehicles.shapes import join
C=np.array([442,466.]); K=.2745/424     # pixels of the laid-flat picture to metres; the arms' outer edge is 549 mm across
q=lambda *p:sg.Polygon([((x-C[0])*K,(C[1]-y)*K) for x,y in p])
ARM=q((285,70),(330,55),(380,46),(432,42),(485,43),(540,53),(590,71),(655,107),(715,155),(660,240),(590,345),(525,447),(513,441),(560,340),(612,232),(640,178),(636,155),(600,127),(560,105),(520,90),(480,81),(410,76),(340,85),(327,98),(338,130),(368,165),(345,245),(290,185),(283,120))
WINDOW=q((352,103),(410,88),(480,93),(550,116),(622,164),(604,222),(533,345),(515,348),(450,275),(405,205),(385,165))
def wheel():
    R=.2790; arms=[affinity.rotate(ARM,72*k,origin=(0,0)) for k in range(5)]; holes=shapely.union_all([affinity.rotate(WINDOW,72*k,origin=(0,0)).buffer(-.002).buffer(.002) for k in range(5)])
    bolts=shapely.union_all([sg.Point(.0572*np.cos(a),.0572*np.sin(a)).buffer(.0125,quad_segs=5) for a in np.radians(np.array([129,57,-15,-87,-159]))])
    face=sg.Point(0,0).buffer(R-.002,quad_segs=40).difference(holes)
    dish=lambda r:-.004-.022*np.clip(1-r/.25,0,1)**1.3
    sd=w.inside_by(holes.buffer(0)); sb=w.inside_by(bolts)
    h=lambda p:dish(np.hypot(*p.T))-.0055*np.exp(-np.clip(-sd(p),0,1)/.007)
    black=w.relief(face,h,cell=.007,step=.006,wall=.045,draft=.12)
    arm=[]
    for a in arms:
        s=w.inside_by(a); arm.append(w.relief(a,lambda p,s=s:dish(np.hypot(*p.T))+.0022-.0016*np.exp(-np.clip(s(p),0,1)/.0016),cell=.009,step=.006,wall=.004,draft=.05))
    cap=sg.Point(0,0).buffer(.031,quad_segs=10); c=w.relief(cap,lambda p:dish(0)+.006-.004*(np.hypot(*p.T)/.031)**4,cell=.007,step=.006,wall=.01)
    vee=affinity.rotate(affinity.translate(affinity.scale(sg.Polygon([(-.95,1),(-.62,1),(0,-.35),(.62,1),(.95,1),(0,-1)]),.017,.014,origin=(0,0)),0,-.001),12,origin=(0,0)); v=w.relief(vee,lambda p:np.full(len(p),dish(0)+.0085),cell=.006,step=.005,wall=.004)
    nuts=[w.relief(b,lambda p:np.full(len(p),dish(.057)+.0012),cell=.02,step=.006,wall=.003) for b in bolts.geoms]
    lip=w.lathe(w.sharp([(R-.016,-.012),(R-.004,-.003),(R+.001,-.0008),(R+.0045,-.005),(R+.002,-.012),(.2665,-.020),(.262,-.045),(.243,-.062),(.241,-.11),(.252,-.135),(.257,-.2),(.27,-.222),(.279,-.226)],.003),96)
    lip=w.orient(lip,lambda V:np.c_[np.full(len(V),.3),-V[:,1:]/np.linalg.norm(V[:,1:],axis=1)[:,None]])
    tyre=w.tyre(275,40,21,.2413,-.121,OD=.7534,pitches=30); tyre=(tyre[0],-tyre[1],tyre[2][:,::-1]) if (tyre[1][:,1:]*tyre[0][:,1:]).sum()<0 else tyre
    disc=w.disc(r=.178,a=-.10); cal=w.caliper(r0=.12,r1=.195,a=-.066,mid=np.pi)
    back=w.lathe([(.05,-.16),(.235,-.16)],40); back=w.orient(back,lambda V:np.tile([1.,0,0],(len(V),1)))
    return dict(wheel=dict(rim=[black],face=arm,black=[c],chrome=[v],rimdark=[lip],rubber=[tyre],within=nuts),hub=dict(metal=[disc],caliper=[cal],within=[back]))
def place(m,side,x,y,z):
    v,n,f=m; g=lambda a:np.c_[side*a[:,0],a[:,2],-side*a[:,1]]; return g(v)+[side*x,y,z],g(n),f
if __name__=='__main__':
    import see; from tools.vehicles.photos import Camera
    W=wheel(); see.COL.update(rimdark=(.05,.05,.055),face=(.55,.55,.56),caliper=(.1,.1,.1),within=(.01,.01,.01)); ms=[]
    for part in W.values():
        for k,l in part.items(): ms+=[(*place(m,1,0,.3767,0),k) for m in l]
    print(sum(len(m[2]) for m in ms),{k:sum(len(m[2]) for m in l) for p in W.values() for k,l in p.items()})
    from PIL import Image
    a=see.draw(ms,Camera.rough((1.6,.6,-.5),(0,.37,0),1500,(1000,800)))[0]; b=see.draw(ms,Camera.rough((1.9,.377,0),(0,.377,0),1700,(1000,800)))[0]; Image.fromarray(np.hstack([a,b])).save('crops/wheel.jpg')
