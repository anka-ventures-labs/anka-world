"""The smooth sheets of the body: wrap (below glass and bonnet, half way round the car), hood, canopy (from the belt over
the roof edge to the middle of the roof), windscreen, back glass. Right half only; the car is its own mirror image."""
import json,numpy as np,tools_path,plan,field
from field import L,M,END,curve
from tools_path import MEASURED
from tools.vehicles.sheet import Sheet
from tools.vehicles import skim
from tools.vehicles.photos import Camera
from scipy.interpolate import PchipInterpolator as PI, CubicSpline
import traces
cams={v:Camera(q['c'],q['size']) for v,q in json.load(open(MEASURED/'cams.json')).items()}
def even(p,n):
    p=np.array(p,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; return CubicSpline(s,p)(np.linspace(0,s[-1],n)) if n>0 else p
def right(k):
    """A line across the car, folded and averaged: from the middle to the right."""
    q=L[k].copy(); q=q if q[0,0]<q[-1,0] else q[::-1]; w=min(-q[0,0],q[-1,0]); t=np.linspace(0,1,40)*w
    f=lambda x:np.stack([np.interp(x,q[:,0],q[:,i]) for i in (1,2)],1); a=(f(t)+f(-t))/2; return np.c_[t,a]
def smoothline(p,n=40,deg=4):
    p=np.asarray(p,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; s/=s[-1]; t=np.linspace(0,1,n); return np.stack([np.polyval(np.polyfit(s,p[:,i],deg),t) for i in range(3)],1)
def across(k,n=40,deg=3):
    """A line over the car's middle as an even function of x, so that its mirror image goes on without a fold."""
    q=right(k); x=np.linspace(0,1,n)*q[-1,0]; f=lambda i:np.polyval(np.polyfit((q[:,0]/q[-1,0])**2,q[:,i],deg),(x/q[-1,0])**2); return np.c_[x,f(1),f(2)]
def wrap(bu=66,nk=16,nu=460,nv=90):
    F=field.Field(3e-5,8e-7,lxy=3e-6,hy=.04,tail=3.)
    z=np.linspace(-.95,2.36,60); b=plan.of(np.c_[ZB(z),YB(z),z])
    # the edge of the bonnet, then the belt that the canopy stands on, then the lower edge of the back glass
    e=np.array([(0,.961,-.028),(.25,.969,-.024),(.46,.979,-.036),(.55,.983,-.055),(.66,.989,-.080),(.83,.997,-.106),(.95,1.002,-.104),(1.12,1.012,-.088),(1.3,1.066,-.086),(1.45,1.092,-.074),(1.6,1.106,-.062),(1.75,1.116,-.062),(1.88,1.131,-.085),(1.99,1.166,-.128)])
    gb=plan.of(smoothline(right('gb'),30,6)[::-1]); e=np.vstack([e,b[b[:,0]>2.1],gb[(gb[:,0]>b[-1,0]+.06)&(gb[:,0]<END-.02)],[[END,gb[-1,1],gb[-1,2]]]]); T,D=curve(e[:,[0,1]]),curve(e[:,[0,2]])
    def init(u,v):
        uu=np.clip(u,0,END); lo,hi=field.BOT(uu),T(uu); y=lo+(hi-lo)*v; d=F(uu,y); w=np.clip((v-.72)/.28,0,1); w=w*w*(3-2*w)
        d=d+w*(D(uu)-F(uu,hi)); p,n=plan.at(uu,d); return np.c_[np.maximum(p[:,0],0),y,p[:,1]]
    s=Sheet(np.linspace(0,END,bu),np.linspace(0,1,nk),init,nu=nu,nv=nv); net=np.arange(s.nu*s.nv).reshape(s.nu,s.nv)
    for a,b in ((0,1),(-1,-2)): m=(s.C[net[a],1:]*2+s.C[net[b],1:])/3; s.C[net[a],1:]=s.C[net[b],1:]=m; s.C[net[a],0]=0      # square to the middle at the nose and the tail
    s.sign=-1; s.grid(); s.F=F; s.T=T; s.D=D
    s.edge=lambda u:np.c_[plan.at(u,D(u))[0][:,0],T(u),plan.at(u,D(u))[0][:,1]]; return s
def calm(pts,deg):
    """One even bend through measured places instead of a curve that turns at each of them: glass mirrors every turn."""
    p=np.array(pts,float); m=p[:,0].mean(); r=np.ptp(p[:,0])/2; c=np.polyfit((p[:,0]-m)/r,p[:,1],deg); return lambda z:np.polyval(c,(np.asarray(z,float)-m)/r)
ZB=calm([(-1.0,.850),(-.95,.853),(-.3,.862),(.2,.860),(.8,.849),(1.1,.838),(1.35,.822),(1.6,.802),(1.85,.782),(2.13,.747),(2.3,.712),(2.45,.670)],4); YB=calm([(-1.0,1.163),(-.95,1.166),(-.1,1.192),(.2,1.205),(.8,1.221),(1.35,1.238),(1.73,1.245),(2.45,1.246)],3)
def coons(a,b,c,d):
    """a: v=0 (u 0..1), b: v=1, c: u=0 (v 0..1), d: u=1, each a function of [0,1]"""
    P00,P10,P01,P11=a(np.zeros(1)),a(np.ones(1)),b(np.zeros(1)),b(np.ones(1))
    def f(u,v):
        U,V=u[:,None],v[:,None]; return (1-V)*a(u)+V*b(u)+(1-U)*c(v)+U*d(v)-((1-U)*(1-V)*P00+U*(1-V)*P10+(1-U)*V*P01+U*V*P11)
    return f
def fn(p):
    p=np.asarray(p,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; s/=s[-1]; q=PI(s,p); return lambda t:q(np.clip(t,0,1))
def outline(kind,v,where=None,side=1):
    c=cams[v]; p=traces.O[kind][v]; q=c.project(np.array([[.25*side,1.0,-1.6 if kind=='hood' else .9]]))[0][0]; return skim.planes(c,p,q,where=where)
def hood(W):
    u=np.linspace(0,1.12,60); a=W.edge(u); u2=np.linspace(1.12,1.99,50); d=W.edge(u2)
    wb=across('wb'); wb[0,0]=0; b=wb.copy(); b[:,2]-=.03; b[:,1]-=.012; e=d[-1]; w=np.linspace(0,1,40)[:,None]**3; b=b+(e-b[-1])*w; 
    c0=a[0]; c1=b[0]; t=np.linspace(0,1,30); cz=c0[2]+(c1[2]-c0[2])*t; cy=np.interp(t,[0,1],[c0[1],c1[1]])+.07*np.sin(np.pi*t**.62); c=np.c_[0*t,cy,cz]
    s=Sheet(np.linspace(0,1,9),np.linspace(0,1,9),coons(fn(a),fn(b),fn(c),fn(d)),nu=120,nv=140); s.sign=1; s.grid()
    if s.N[len(s.N)//2,1]<0: s.sign=-1; s.grid()
    E=np.vstack([fn(a)(np.linspace(0,1,60)),fn(b)(np.linspace(0,1,50)),fn(d)(np.linspace(0,1,50))])
    miss=skim.fit(s,E,weight=30,planes=[outline('hood','b2')],hold=3,stiff=.4,centre=('u0',),rounds=12); print('hood edge mm %.1f outline mm %.1f'%(1e3*np.sqrt((miss[0]**2).mean()),1e3*np.nanmax(np.abs(miss[1][0])))); s.wb=b; return s
CS=6
def nudge(s,X,w,stiff,centre=('v1',),rounds=5):
    """Move a sheet that was drawn from smooth curves towards points, square to itself. Only the movement has to be smooth, so that points
    which disagree by some millimetres lean the glass a little and do not ripple it. (skim.fit flattens the sheet's own shape as well.)"""
    import scipy.sparse as sp,scipy.sparse.linalg as sl
    n=s.nu*s.nv; net=np.arange(n).reshape(s.nu,s.nv); on,beside=dict(u0=net[:2],v1=net[:,:-3:-1].T)[centre[0]]; gu,gv=np.meshgrid(s.g(s.tu,s.nu),s.g(s.tv,s.nv),indexing='ij'); C,N=s.C.copy(),s.frame(gu.ravel(),gv.ravel())[2]; N[on,0]=0; N[beside]=N[on]; eye=sp.identity(n,format='csr'); held=1e4*len(s.U)*((eye[on]-eye[beside]).T@(eye[on]-eye[beside]))
    for _ in range(rounds):
        u,v,_d=s.foot(X); m=s.frame(u,v)[2]; R=s.row(u,v); T=sum(sp.diags(m[:,a])@R@sp.diags(N[:,a]) for a in range(3)); h=sl.spsolve((T.T@sp.diags(w)@T+held+stiff*len(X)/len(s.U)*s.fair).tocsc(),T.T@(w*((m*X).sum(1)-(m*(R@C)).sum(1)))); s.C=C+h[:,None]*N; s.grid()
    return s.foot(X)[2]
def canopy(W):
    # rows from the belt to the middle, as functions of z
    zb,yb=ZB,YB
    zd=calm([(-1.0,.735),(-.34,.738),(0,.746),(.5,.746),(1.0,.733),(1.35,.712),(1.66,.688),(1.85,.648),(2.06,.608),(2.45,.55)],4); yd=calm([(-1.0,1.56),(-.34,1.578),(.2,1.590),(.6,1.598),(.9,1.600),(1.2,1.594),(1.6,1.578),(1.85,1.566),(2.06,1.560),(2.3,1.550),(2.5,1.545)],4)
    yc=curve([(-1.0,1.56),(-.635,1.592),(-.3,1.630),(.3,1.658),(.9,1.669),(1.5,1.667),(2.06,1.654),(2.49,1.645)])
    pa=smoothline(L['pa'],40,3); wt=across('wt'); wt[0,0]=0; tg=L['tg']; tg=tg[tg[:,1]>1.24]; tg=tg[np.argsort(tg[:,1])]; se=smoothline(right('se'),40,5)
    # where each row starts and ends along the car
    def ends(v):
        z0=np.interp(v,[0,.18,.36,.5,.62,.8,1],[-.95,-.70,-.42,-.345,-.44,-.575,-.635]); z1=np.interp(v,[0,.18,.36,.5,.62,.8,1],[2.385,2.255,2.145,2.075,2.06,2.06,2.06]); return z0,z1
    def init(u,v):
        z0,z1=ends(v); z=z0+(z1-z0)*u; out=np.empty((len(u),3)); xb,y0,xd,y1,yt=zb(z),yb(z),zd(z),yd(z),yc(z)
        xs,ys=xd-np.interp(z,[-.4,1.2,2.06],[.080,.075,.045]),y1+np.interp(z,[-.4,0,.8,1.6,2.06],[.014,.034,.050,.058,.062])
        V=np.array([0,.18,.36,.5,.62,.8,1.0]); X=np.stack([xb,xb+(xd-xb)*.40,xb+(xd-xb)*.80,xd-.022,xs-.03,.36*np.ones_like(z),0*z]); Y=np.stack([y0,y0+(y1-y0)*.46,y0+(y1-y0)*.90,y1+(ys-y1)*.42,ys,ys+(yt-ys)*.72,yt])
        for i in np.unique(np.round(v,9)):
            k=np.abs(v-i)<1e-8; out[k,0]=PI(V,X[:,k])(i); out[k,1]=PI(V,Y[:,k])(i)
        out[:,2]=z; return out
    s=Sheet(np.linspace(0,1,16),np.array([0,.15,.3,.42,.5,.58,.7,.85,1]),init,nu=220,nv=110); 
    if s.N[len(s.N)//2,1]<0: s.sign=-1; s.grid()
    P=np.vstack([pa,L['dt'],L['qt'],L['qb'],L['bt'][L['bt'][:,1]>1.25],tg[tg[:,1]<1.58][::2],[M['ds'],M['dv']],wt[3:-2]]); w=np.r_[np.full(40,3),np.full(len(L['dt']),.03),np.full(len(L['qt']),.05),np.full(len(L['qb']),.05),np.full((L['bt'][:,1]>1.25).sum(),.03),np.full(len(tg[tg[:,1]<1.58][::2]),.3),[1,1],np.full(35,2)]
    e=W.edge(np.linspace(2.3,5.55,120)); P=np.vstack([P,e]); w=np.r_[w,np.full(120,3)]
    P[:,0]=np.abs(P[:,0]); pl=[outline('roof','h1',lambda p:p[:,1]>1.5),outline('roof','a2',lambda p:p[:,1]>1.5)]
    d=nudge(s,P,w,CS); miss=[d,[skim.touch(s,q)[0] for q in pl]]; print('canopy mm',np.percentile(d*1e3,[50,90,99]).round(1),'outlines',[np.round(1e3*np.nanpercentile(np.abs(q),[50,90]),1) for q in miss[1]]); return s
def loft2(a,b,bulge,n=(8,6),nu=120,nv=70):
    """Between two lines from the middle to the right, bowed outwards by `bulge` half way."""
    fa,fb=fn(a),fn(b)
    def init(u,v):
        p=fa(u)*(1-v)[:,None]+fb(u)*v[:,None]; t=fb(u)-fa(u); k=np.gradient(fa(np.linspace(0,1,50)),axis=0); return p+bulge*(4*v*(1-v))[:,None]*init.n
    m=np.cross(fa(np.array([.02]))-fa(np.zeros(1)),fb(np.zeros(1))-fa(np.zeros(1)))[0]; m/=np.linalg.norm(m); init.n=m*np.sign(m[1]); s=Sheet(np.linspace(0,1,n[0]),np.linspace(0,1,n[1]),init,nu=nu,nv=nv)
    if s.N[len(s.N)//2,1]<0: s.sign=-1; s.grid()
    return s
def screen():
    a=across('wb'); b=across('wt'); a[0,0]=b[0,0]=0; wa=smoothline(L['wa'],30,2); a=a+(wa[0]-a[-1])*np.linspace(0,1,40)[:,None]**2; b=b+(wa[-1]-b[-1])*np.linspace(0,1,40)[:,None]**2
    s=loft2(a,b,.012); s.a,s.b=a,b; return s
def back():
    a=across('gb',40,4); a[0,0]=0; tg=L['tg'][np.argsort(L['tg'][:,1])]; at=lambda y:np.array([np.interp(y,tg[:,1],tg[:,i]) for i in range(3)])
    a=a+(at(1.243)-a[-1])*np.linspace(0,1,40)[:,None]**6; top=at(1.56); b=a.copy(); t=np.linspace(0,1,40); b=np.c_[top[0]*t,top[1]+0*t,top[2]+(a[:,2]-a[-1,2])*1.0]; s=loft2(a,b,.012); s.a,s.b=a,b; return s
def spoiler(K):
    v=np.linspace(1,.44,60); a=K.eval(np.ones(60),v); a[0,0]=0; se=smoothline(right('se'),60,6); se[0,0]=0; b=np.vstack([se,[[.655,1.54,2.2]]]); e=a[-1]
    b=fn(b)(np.linspace(0,1,60)); w=np.linspace(0,1,60)[:,None]**5; b=b+(e+[0.004,-.002,.03]-b[-1])*w
    top=loft2(a,b,.004,n=(12,6),nu=110,nv=30); lip=b+[0,-.016,-.004]
    sw=across('sw',60); sw[0,0]=0; tg=L['tg'][np.argsort(L['tg'][:,1])]; e_=np.array([np.interp(1.488,tg[:,1],tg[:,i]) for i in range(3)])-[.012,0,-.004]; sw=sw[sw[:,1]<1.455]; sw[:,0]*=(e_[0]-.03)/sw[-1,0]; c=np.vstack([sw,[e_]]); c=fn(c)(np.linspace(0,1,60)); under=loft2(lip,c,-.006,n=(12,6),nu=110,nv=20); return top,under,b,lip,c
if __name__=='__main__':
    import see,sys
    W=wrap(); print(W.F.report()); H=hood(W); K=canopy(W); Q=screen(); B=back(); T1,T2,*_=spoiler(K)
    ms=[]
    for s,c in ((W,'paint'),(H,'paint'),(K,'paint'),(Q,'glass'),(B,'glass'),(T1,'paint'),(T2,'black')): ms+=see.two((*see.grid(s),c))
    see.sheet(ms,'crops/skins.jpg',('left','fr','rr','front','rear','top'),size=900,cols=2)
