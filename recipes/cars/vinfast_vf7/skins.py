"""The other large sheets: bonnet, windscreen, roof, side glass, rear glass, rear bumper. Each through measured lines, touching measured outlines."""
from band import *
from vehicles.shapes import lerp,even
def rows_fit(rows,bu,bv,pts,out=(),stiff=2e-3,centre=(),inner=(0,.8,0),nu=160,nv=80,verbose='',k=20):
    S=outside(lofted(rows,A(bu,float),A(bv,float),nu,nv),A(inner))
    p=np.vstack([A(q,float).reshape(-1,3) for q,_ in pts]); w=np.concatenate([np.full(len(A(q).reshape(-1,3)),v) for q,v in pts])
    S.fit(p,w,stiff=stiff,centre=centre,rounds=6)
    pl=[skim.planes(Mir(K[v.rstrip('_+')]),A(O[n]['tr'][v]),ins,n=30,where=wh) for n,v,ins,wh in out]
    if pl:
        m,o=skim.fit(S,p,w,pl,hold=1.0,stiff=stiff*k,centre=centre,rounds=10)
    else: m,o=S.foot(p)[2],[]
    print(verbose,'points med',round(np.median(m)*1000,1),'max',round(m.max()*1000,1),{n[0]:(round(float(np.nanmedian(q))*1000,1),round(float(np.nanmax(np.abs(q)))*1000)) for n,q in zip(out,o)})
    return S
pos=lambda n,x=.02:(lambda q:q[q[:,0]>x])(resamp(L3[n],.03))
anyw=lambda P:np.ones(len(P),bool)
def bonnet(wall):
    """Heights over the ground plan. Measured: both ends, the seam, two leaves lying on it (seen in two photographs each), the outline from the side,
    which the ridge at 0.38 m from the middle makes. Between ridge and middle: 12 mm lower, estimated from the leaf."""
    from scipy.interpolate import RBFInterpolator
    f=resamp(np.vstack([[(0,.79,-2.222)],L3['stripT'][L3['stripT'][:,0]>.13]]),.03)
    b=L3['wsB'][np.argsort(L3['wsB'][:,0])]; b=np.vstack([[(0,1.083,-1.272)],b[(b[:,0]>.02)&(b[:,0]<.72)],[(.76,1.092,-1.04),(.80,1.100,-1.0),(.824,1.105,-.985)]]); b=resamp(b,.03)
    e=wall.P.reshape(*wall.shape,3)[:,-1]; q=L3['bonnet']; u_,v_,_=wall.foot(q); zt=float(q[(q[:,2]<-1.45)][np.argmax(v_[q[:,2]<-1.45]),2]); e=e[(e[:,0]>.6)&(e[:,2]>zt)&(e[:,2]<-.985)]; s=np.vstack([q[q[:,2]<zt]+[.001,0,0],e+[.002,-.003,0]]); print('the seam meets the shoulder at z',round(zt,3)); s=resamp(s[np.argsort(s[:,2])],.03)
    o=onplane("g7'",resamp(A(O['hoodS']['tr']['g7']),12),0,-.38)*[-1,1,1]; o=o[(o[:,2]>-1.98)&(o[:,2]<-1.52)]
    mid=o*[0,1,1]-[0,.012,0]; leaf=A([(.048,.954,-1.992),(.525,.968,-1.880)])
    front=A([(0,.850,-2.170),(.30,.862,-2.125)])*[1,1,1]; back=A([(.38,1.090,-1.36),(0,1.080,-1.36)])
    D=np.vstack([f,b,s,o,mid,leaf,front,back]); D=np.vstack([D,D[D[:,0]>.01]*[-1,1,1]])
    # Of low order, or every millimetre of a trace becomes a dent that the houses in the paint show. What the edges still miss is given back near them, evened out along them.
    W=np.r_[np.full(len(f),2.),np.full(len(b),2.),np.full(len(s),2.),np.full(len(o)+len(mid),.4),[3,3],np.full(len(front)+len(back),.5)]; W=np.r_[W,W[D[:len(W),0]>.01]] if len(W)<len(D) else W
    M=lambda x,z:np.stack([(x/.8)**i*((z+1.6)/.6)**j for i in(0,2,4,6) for j in range(4) if i+2*j<9],1)
    co=np.linalg.lstsq(M(D[:,0],D[:,2])*W[:,None],D[:,1]*W,rcond=None)[0]; low=lambda q:M(q[:,0],q[:,1])@co
    ed=[]
    for q,n in((f,3),(s,7),(b,2)):
        t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; t=2*t/t[-1]-1; miss=q[:,1]-low(q[:,[0,2]]); p_=np.polyfit(t,miss,n); q2=resamp(q,.004); t2=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q2,axis=0),axis=1))]; ed.append((q2,np.polyval(p_,2*t2/t2[-1]-1)))  # dense, or the distance to it ripples
    E_=np.vstack([q for q,_ in ed]); e_=np.concatenate([m for _,m in ed]); E_=np.vstack([E_,E_*[-1,1,1]]); e_=np.r_[e_,e_]
    def g(q):
        q=np.atleast_2d(A(q,float)); d=np.linalg.norm(q[:,None]-E_[None][:,:,[0,2]],axis=2); w=np.exp(-(d-d.min(1)[:,None])/.05); return low(q)+(w*e_).sum(1)/w.sum(1)*np.exp(-(d.min(1)/.13)**2)
    if True: print('bonnet edges miss before',[round(float(np.abs(m).max())*1000,1) for _,m in ed])
    fr=resamp(f,.005); fr=fr[np.linspace(0,len(fr)-1,24).astype(int)]; bk=resamp(b,.005); bk=bk[np.linspace(0,len(bk)-1,24).astype(int)]; se=resamp(np.vstack([f[-1:],s[s[:,2]>f[-1,2]]]),.005); rows=[]
    for t in np.linspace(0,1,16):
        q=lerp(fr,bk,t); e=se[int(t*(len(se)-1))]; h=np.linspace(0,1,24)[:,None]; q=q+(e-q[-1])*h**2; q[:,1]=g(q[:,[0,2]]); rows.append(q)
    S=outside(lofted(rows,A([0,.3,.6,.82,1.]),A([0,.12,.35,.65,1.]),160,80),A([0,.6,-1.5]))
    S.fit(S.P[::5],stiff=1e-5,centre=('u0',),rounds=3)  # square to the centre plane, so that both halves meet without a crease
    d=S.foot(np.vstack([f,b,s,leaf]))[2]; print('bonnet miss med',round(np.median(d)*1000,1),'max',round(d.max()*1000,1),'leaves',(d[-2:]*1000).round(1),'middle',g([[0,-1.65]]).round(3))
    return S
def screen(tell=True,ztop=-.44,ytop=1.487,bow=.012):
    """Straight between two even curves, with one bow: a screen that waves would curl every reflection. The sides are the traced edges. The middle of the upper
    edge and the bow come from fitws.py: three front photographs and two side ones agree on them within 10 mm."""
    e=L3['wsS'][np.argsort(L3['wsS'][:,1])]; q=np.polyfit(e[:,1],e[:,[0,2]],2); side_=lambda y:A([np.polyval(q[:,0],y),y,np.polyval(q[:,1],y)])
    y0,y1=1.070,1.478; lo1,hi1=side_(y0),side_(y1); g=np.linspace(0,1,16)[:,None]
    lo0,hi0=A([0,1.070,-1.225]),A([0,ytop,ztop]); shape=lambda a,b,k:np.c_[g*b[0],a[1]+(b[1]-a[1])*g**2,a[2]+(b[2]-a[2])*g**k]
    lo,hi=shape(lo0,lo1,2.2),shape(hi0,hi1,2.); n=A([0,.55,-.835]); mid=side_((y0+y1)/2); edge=float((mid-(lo1+hi1)/2)@n)
    def make(c):
        rows=[lerp(lo,hi,t)+(c+(edge-c)*g**2)*n*4*t*(1-t) for t in np.linspace(0,1,7)]
        return outside(lofted(rows,A([0,.35,.7,1.]),A([0,.35,.7,1.]),160,80),A([0,.8,0]))
    out=skim.planes(Mir(K['g7']),A(O['wsR']['tr']['g7'])[:6],(1500,1300),n=30)
    best=(0,bow) if bow is not None else min(((float(np.median(np.abs(skim.touch(S:=make(c),out)[0]))),c) for c in np.arange(0,.045,.003))); S=make(best[1]); t=skim.touch(S,out)[0]
    if tell: print('windscreen bow',round(best[1],3),'edge',round(edge,3),'outline med',round(float(np.median(t))*1000,1),'worst',round(float(np.abs(t).max())*1000),'edge line miss',(S.foot(e)[2]*1000).max().round(1),'corner',(S.foot((X3['wt_l']*[-1,1,1])[None])[2]*1000).round(1))
    return S
def roof():
    r=L3['rail'][np.argsort(L3['rail'][:,2])]; r=r[r[:,2]>-.12]; zz=(r[:,2]-.8)/.9; r=np.c_[np.polyval(np.polyfit(np.r_[zz,-1.26,-1.26],np.r_[r[:,0],.642,.642],3),zz),np.polyval(np.polyfit(zz,r[:,1],6),zz),r[:,2]]  # sideways a trace is only good to 2 cm
    r=np.vstack([[(.640,1.480,-.335)],r,[(.655,1.36,1.78),(.648,1.372,1.86)]])
    top=A([(0,1.491,-.430),(0,1.543,-.2),(0,1.566,.1),(0,1.572,.4),(0,1.566,.8),(0,1.545,1.2),(0,1.508,1.55),(0,1.452,1.955)])
    rows=[]; zs=np.linspace(0,1,13)
    tp=resamp(top,.01); rp=resamp(r,.01)
    for t in zs:
        c=tp[int(t*(len(tp)-1))]; e=rp[int(t*(len(rp)-1))]; g=np.linspace(0,1,12); 
        rows.append(np.stack([g*e[0],c[1]+(e[1]-c[1])*g**4,c[2]+(e[2]-c[2])*g**2],1))
    pts=[(r[1:-2],1),(resamp(L3['hatchT'],.03),1),(top[[0]],1),([(.47,1.44,1.931),(.218,1.438,1.945),(0,1.440,1.955)],1),(X3['wt_l']*[-1,1,1],1),([(.476,1.503,1.57)],1)]
    O['wsR']['tr']['g7+']=O['wsR']['tr']['g7'][4:]; o=[('wsR','g7+',(2000,1025),anyw),('roofS','g7',(2000,1025),anyw),('roofR','g7',(2700,1050),anyw),('roofH','g7',(3200,1130),anyw),('roofB','g9',(1450,930),lambda P:P[:,2]>1),('roofC','g9',(1700,930),anyw),('roof5','g5',(2850,980),anyw),('roofF','g4',(2150,890),lambda P:P[:,2]<.8)]
    return rows_fit(rows,[0,.45,.8,1],[0,.3,.6,.85,1],pts,o,centre=('u0',),verbose='roof',stiff=4e-3)
def side():
    """Distance from the middle over height and length, of low order: window glass bends evenly. Through the belt, the roof's edge, the pillar and the last window."""
    be=L3['belt']; ra=L3['rail']; ra=ra[(ra[:,2]>-.05)&(ra[:,2]<1.5)]; q=L3['quarter']
    ap=A([(.855,1.114,-.897),(.787,1.225,-.71),(.745,1.295,-.579),(.722,1.340,-.500),(.682,1.415,-.365),(.650,1.493,-.222),(.671,1.464,.202),(.744,1.214,1.251)])
    D=np.vstack([resamp(be,.03),resamp(ra,.03),resamp(q,.03),np.repeat(ap,3,0)]); w=np.r_[np.ones(len(D)-24),np.full(24,1.)]
    M=lambda y,z:np.stack([y**i*z**j for i,j in((0,0),(1,0),(2,0),(0,1),(1,1),(0,2),(1,2),(0,3),(1,3),(0,4))],1)
    co=np.linalg.lstsq(M(D[:,1]-1.3,D[:,2]-.4)*w[:,None],D[:,0]*w,rcond=None)[0]; x=lambda y,z:M(y-1.3,z-.4)@co
    z=np.linspace(-1.0,1.80,24); lo=np.interp(z,[-1,-.8,-.3,.5,1.22,1.8],[1.07,1.085,1.115,1.15,1.185,1.21]); hi=np.interp(z,[-1,-.3,.3,.9,1.35,1.8],[1.50,1.515,1.515,1.49,1.43,1.40])
    rows=[np.stack([x(lerp(lo,hi,t),z),lerp(lo,hi,t),z],1) for t in np.linspace(0,1,7)]
    S=outside(lofted(rows,A([0,.2,.4,.6,.8,1.]),A([0,.33,.67,1.]),160,60),A([0,1.2,0])); d=S.foot(D)[2]; print('side glass miss med',round(np.median(d)*1000,1),'max',round(d.max()*1000,1)); return S
def keep(D,path='skins.pkl'):
    import pickle
    for S in D.values():
        for k in ('g','F','soft'): S.__dict__.pop(k,None)
    pickle.dump(D,open(path,'wb'))
if __name__=='__main__':
    import pickle
    from kit import GEAR, measured
    marks = measured("points")
    GEAR.check_marks({a + b: marks["w" + a + "_" + b] for a in "fr" for b in "lr"}, .005)
    # Let the long flank carry the broad curvature. The measured creases
    # are fitted separately in flatmap, after the shell has settled.
    B_=build(stiff=.016, verbose=False); D_=dict(band=B_,bonnet=bonnet(B_),screen=screen(),roof=roof(),side=side()); keep(D_)
