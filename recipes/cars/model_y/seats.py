"""The seats. Front: own frame (x across, y up from the ground, z=0 on the old seat's origin). Rear bench: car frame."""
from upholster import *
import sys
OUT={}
def put(name,*M):
    for m in M:
        if m is None: continue
        m=m if len(m)==4 else (*m,np.zeros((len(m[0]),2)))
        if name in OUT: a=OUT[name]; m=(np.vstack([a[0],m[0]]),np.vstack([a[1],m[1]]),np.vstack([a[2],m[2]+len(a[0])]),np.vstack([a[3],m[3]]))
        OUT[name]=m
def table(rows,cub=False):
    R=A(rows,float)
    if cub:
        from scipy.interpolate import Akima1DInterpolator as K; return K(R[:,0],R[:,1:],method='makima',extrapolate=True)
    return lambda q: PchipInterpolator(R[:,0],R[:,1:],axis=0,extrapolate=True)(q)
def section(q,keys,vals):   # value along the pattern from a few keys, for every point its own row: vals[n,k,2]
    out=np.empty((len(q),vals.shape[2])); i=np.argsort(q)
    K=np.asarray(keys); a=np.abs(q); 
    # monotone cubic through the keys, one per point
    h=np.diff(K); D=np.diff(vals,axis=1)/h[None,:,None]; m=np.zeros_like(vals); 
    s0,s1=D[:,:-1],D[:,1:]; w1=(2*h[1:]+h[:-1])[None,:,None]; w2=(h[1:]+2*h[:-1])[None,:,None]; good=(s0*s1)>0; m[:,1:-1]=np.where(good,(w1+w2)/np.where(good,w1/np.where(s0==0,1,s0)+w2/np.where(s1==0,1,s1),1),0); m[:,0]=D[:,0]*[1,0]; m[:,-1]=D[:,-1]
    j=np.clip(np.searchsorted(K,a)-1,0,len(K)-2); t=((a-K[j])/h[j])[:,None]; r=np.arange(len(q)); p0,p1,m0,m1=vals[r,j],vals[r,j+1],m[r,j]*h[j][:,None],m[r,j+1]*h[j][:,None]
    return (2*t**3-3*t**2+1)*p0+(t**3-2*t**2+t)*m0+(-2*t**3+3*t**2)*p1+(t**3-t**2)*m1
# ---------------------------------------------------------------- front cushion
# t runs forward along the middle: [t, forward, height]; b is how proud the side bolsters stand
prof=A([(.085,.560),(.165,.578),(.27,.581),(.38,.594),(.48,.616),(.56,.632),(.605,.632),(.635,.616),(.648,.585),(.645,.545),(.630,.500),(.600,.470)]); tp=arc(prof); PF=PchipInterpolator(tp,prof); TE=tp[-1]
bol=table([(0,.060),(.10,.058),(.25,.050),(.38,.034),(.47,.014),(.53,.002),(.60,0),(TE,0)]); hw=table([(0,.255),(.2,.263),(.45,.262),(.60,.250),(TE,.238)])
def cush(p):
    s,t=p[:,0],np.clip(p[:,1],0,TE); c=PF(t); b=bol(t)[:,0]; w=hw(t)[:,0]
    x=np.stack([0*w,w*.36,w*.62,w*.76,w*.88,w*.965,w*1.0,w*.995,w*.955],1); fr=ease(np.clip((t-.50)/.13,0,1)); 
    y=np.stack([-.004-0*b,-.002+0*b,.004+.10*b,.55*b+.003,b*.98,b*.66-.004,-.030+.25*b,-.085+0*b,-.120+0*b],1); y[:,5]-=.006*fr; y[:,4]-=.002*fr
    q=section(s,[0,.095,.163,.203,.238,.266,.298,.350,.390],np.stack([x,y],2)); X=q[:,0]*np.sign(s); dy=q[:,1]*(1-fr*.55*np.clip((np.abs(s)-.25)/.1,0,1))
    back=.075*np.clip(np.abs(X)/.262,0,1)**4*ease(np.clip((t-.36)/.28,0,1)); 
    return np.c_[X,np.maximum(c[:,1]+dy,.462),-(c[:,0]-back)]
bs=lambda sg_: [(sg_*.166,-.01),(sg_*.168,.15),(sg_*.176,.32),(sg_*.190,.46),(sg_*.197,.56),(sg_*.197,.66),(sg_*.194,TE+.01)]
deco=lambda sg_: [(sg_*.193,.505),(sg_*.206,.497),(sg_*.226,.470),(sg_*.243,.42),(sg_*.250,.34),(sg_*.250,.18),(sg_*.247,-.01)]
thigh=curve([(-.1905,.470),(-.176,.430),(-.150,.390),(-.11,.369),(-.05,.361),(0,.360),(.05,.361),(.11,.369),(.150,.390),(.176,.430),(.1905,.470)],240)
S=[dict(line=curve(bs(1)),twin=0),dict(line=curve(bs(-1)),twin=0),dict(line=curve(deco(1)),twin=.0045),dict(line=curve(deco(-1)),twin=.0045),dict(line=thigh,twin=0,soft=1.3)]
def dress(outl,place,S,toward,mid,perf,puff=.0055,name='seat',h=.0085,width=.02):
    c=Cover(outl,place,S,puff,width,.0028,h).face(A([mid],float),toward)
    for q in c.panels():
        r=q.representative_point(); put(('perf.' if perf(r.x,r.y) else 'white.')+name,c.mesh(q))
    put('sew.'+name,c.thread()); return c
C1=dress(sg.box(-.388,0,.388,TE-.001),cush,S,(0,3,-.3),(0,.3),lambda x,y:abs(x)<.185)
# ---------------------------------------------------------------- front backrest: t runs up, s across
bk=A([(.545,.150),(.60,.164),(.69,.152),(.79,.130),(.90,.102),(1.0,.086),(1.07,.077),(1.12,.063),(1.16,.044),(1.185,.020),(1.195,-.010),(1.190,-.045)]); tb=arc(bk); PB=PchipInterpolator(tb,bk); TB=tb[-1]; yt=lambda y:np.interp(y,bk[:9,0],tb[:9])
bb=table([(0,.040),(yt(.65),.052),(yt(.8),.054),(yt(.95),.046),(yt(1.05),.028),(yt(1.12),.008),(yt(1.16),0),(TB,0)]); bw=table([(0,.215),(yt(.65),.243),(yt(.8),.262),(yt(.95),.269),(yt(1.02),.262),(yt(1.07),.249),(yt(1.11),.229),(yt(1.145),.200),(tb[9]-.004,.166),(tb[10],.140),(TB,.120)],True)
def back(p):
    s,t=p[:,0],np.clip(p[:,1],0,TB); c=PB(t); b=bb(t)[:,0]; w=bw(t)[:,0]
    x=np.stack([0*w,w*.36,w*.60,w*.74,w*.86,w*.955,w*1.0,w*1.0,w*.985],1); k=np.clip((t-yt(1.05))/(TB-yt(1.05)),0,1); dp=lerp(.150,.075,ease(k))
    y=np.stack([-.004+0*b,0*b,.004+.08*b,.50*b,b*.97,b*.80-.004,b*.18-.024,-.45*dp,-.95*dp],1)
    q=section(s,[0,.095,.158,.198,.235,.268,.300,.345,.400],np.stack([x,y],2)); 
    # the shoulders round over: outer parts sit lower as the top is reached
    drop=.050*np.clip(np.abs(q[:,0])/.26,0,1)**2.4*ease(np.clip((t-yt(1.02))/.16,0,1))
    return np.c_[q[:,0]*np.sign(s),c[:,0]-drop,-(c[:,1]+q[:,1])]
y_=yt
ins=lambda g:[(g*.158,-.01),(g*.157,y_(.68)),(g*.160,y_(.80)),(g*.166,y_(.92)),(g*.168,y_(.985)),(g*.160,y_(1.025)),(g*.136,y_(1.066)),(g*.118,y_(1.084)),(g*.09,y_(1.092)),(0,y_(1.095))]
edge=lambda g:[(g*.262,-.01),(g*.262,y_(.75)),(g*.262,y_(.95)),(g*.258,y_(1.06)),(g*.246,y_(1.13)),(g*.225,tb[9]),(g*.21,TB+.01)]
line=curve(ins(-1)+ins(1)[::-1][1:],420); low=curve([(-.1590,y_(.745)),(-.10,y_(.733)),(0,y_(.729)),(.10,y_(.733)),(.1590,y_(.745))])
SB=[dict(line=line,twin=0),dict(line=low,twin=0,soft=.8),dict(line=curve(edge(1)),twin=.0045),dict(line=curve(edge(-1)),twin=.0045)]
C2=dress(sg.box(-.398,0,.398,TB-.001),back,SB,(0,.95,-3),(0,.3),lambda x,y:sg.Polygon(line).contains(sg.Point(x,y)))
# ---------------------------------------------------------------- head restraint: a shield, closed all round
hd=table([(1.176,.082,-.012,.036),(1.186,.098,.022,.060),(1.215,.121,.050,.078),(1.27,.138,.066,.086),(1.33,.141,.070,.085),(1.385,.136,.064,.080),(1.425,.122,.046,.068),(1.450,.094,.022,.050),(1.460,.058,.000,.030)])   # y, half width, front, back (behind)
hy=A([1.176,1.186,1.215,1.27,1.33,1.385,1.425,1.450,1.460])
def head(p):
    a=p[:,0]/.115; y=np.clip(1.176+p[:,1],1.1761,1.4599); h=hd(y); c,s=np.cos(a),np.sin(a); e=2/2.7; m=(h[:,1]-h[:,2])/2; d=(h[:,1]+h[:,2])/2
    return np.c_[h[:,0]*np.sign(s)*np.abs(s)**e,y,-(m+d*np.sign(c)*np.abs(c)**e-.012*np.abs(s)**3*np.clip(c,0,1))]
HA=.115*np.pi; H=1.4598-1.176
sv=lambda g:[(g*.098,-.01),(g*.104,.05),(g*.112,.11),(g*.112,.18),(g*.100,.235),(g*.088,H+.01)]
SH=[dict(line=curve(sv(1)),twin=.0042),dict(line=curve(sv(-1)),twin=.0042)]
C3=dress(sg.box(-HA+1e-6,.0002,HA-1e-6,H-.0002),head,SH,(0,1.3,-3),(0,.14),lambda x,y:False,puff=.004,h=.0095)
yc=1.4598; r=A([head(A([[a,H-.0003]]))[0] for a in np.linspace(-HA,HA,60)[:-1]]); v=np.vstack([r.mean(0)+[0,.0035,0],r]); f=A([(0,1+i,1+(i+1)%59) for i in range(59)]); n=smoothn(v,f); put('white.seat',(v,n*np.sign(n[0,1]),f if n[0,1]>0 else f[:,::-1]))
# ---------------------------------------------------------------- the shell behind, its pocket, the base and rails
def shell(p):
    s,t=p[:,0],p[:,1]; w=bw(t)[:,0]*.985; c=PB(t); k=np.clip((t-yt(1.05))/(TB-yt(1.05)),0,1); dp=lerp(.150,.075,ease(k))*.95; drop=.050*np.clip(np.abs(s)*w/.26,0,1)**2.4*ease(np.clip((t-yt(1.02))/.16,0,1))
    bulge=.030*(1-np.abs(s)**3)*np.clip(1-k*1.1,0,1)+.012*(1-np.abs(s)**2)
    st=lambda q,e:ease(np.clip(q/e+.5,0,1)); pk=.012*st(.66-np.abs(s),.10)*st(t-yt(.625),.02)*st(yt(.89)-t-.02*np.abs(s)**3,.007)   # the map pocket
    return np.c_[s*w,c[:,0]-drop,-(c[:,1]-dp-bulge-pk)]
g=np.stack(np.meshgrid(np.linspace(-1,1,49),np.unique(np.r_[np.linspace(0,TB,44),yt(.89)+np.linspace(-.008,.006,7)])),-1); m=grid(shell(g.reshape(-1,2)).reshape(*g.shape[:2],3)); m=face(m,(0,.9,5)); put('shellback.seat',m)
tt=np.linspace(-1,1,33); e0=shell(np.c_[tt,np.full(33,TB)]); e2=np.c_[tt*.112,np.full(33,1.205),np.full(33,.012)]; put('shellback.seat',face(skin([e0,lerp(e0,e2,.25)+[0,.010,0],e2],3),(0,3,0)))
low=[(.262,.500,.0),(.258,.455,.0),(.236,.405,.03),(.226,.330,.05)]
def base(y,w,f0,f1,n=60):
    a=np.linspace(0,2*np.pi,n,endpoint=False); c,s=np.cos(a),np.sin(a); e=.32; return np.c_[w*np.sign(c)*np.abs(c)**e,np.full(n,y),-((f0+f1)/2+(f1-f0)/2*np.sign(s)*np.abs(s)**e)]
Q=np.stack([base(.535,.240,.04,.622),base(.478,.253,.03,.636),base(.435,.249,.03,.615),base(.385,.226,.05,.56),base(.372,.20,.07,.53)]); m=grid(Q,closed=True); m=m if ((m[0]-A([0,.44,-.3]))*m[1]).sum()>0 else (m[0],-m[1],m[2][:,::-1]); put('dashlow.seat',m)
for s in(-1,1):
    put('satin.seat',face(plate(rr_:=sg.box(-.30,-.019,.30,.019).buffer(.004),lambda p,h:np.c_[s*.205+p[:,1],.322+np.reshape(h,-1),-(.30+p[:,0])],.03,.002,2),(0,3,-.3))); put('dashlow.seat',face(plate(sg.box(-.05,-.25,.05,.25),lambda p,h:np.c_[s*.200+p[:,0]*.4,.385+np.reshape(h,-1),-(.30+p[:,1])],.09,.004,2),(0,3,-.3)))
# hinge cover and the seat switches on the outside: +x is the door side of the passenger seat
hc=sg.Polygon([(.03,.435),(.10,.405),(.45,.40),(.56,.425),(.56,.475),(.40,.49),(.22,.50),(.18,.585),(.12,.625),(.055,.60),(.02,.50)])
hc=hc.buffer(-.012).buffer(.030,quad_segs=6).buffer(-.018)
for s in(-1,1): put('dashlow.seat',face(plate(hc,lambda p,h:np.c_[s*(.268+np.reshape(h,-1)),p[:,1],-p[:,0]],.03,.008,4,h=.03),(s*3,.5,-.3)))
np.savez_compressed('seat.npz',**{k+s:v[i] for k,v in OUT.items() for i,s in enumerate(('_v','_n','_f','_t'))}); print('front',{k:len(v[2]) for k,v in OUT.items()})

# ================================================================ rear bench, in the car's frame: [height, back] profiles, reclined
FR=OUT; OUT={}; ZC=1.150
rp=A([(-.03,.600),(.05,.619),(.16,.628),(.28,.634),(.38,.648),(.445,.653),(.490,.641),(.512,.610),(.512,.560),(.495,.500),(.478,.420),(.470,.360)]); tr=arc(rp); PR=PchipInterpolator(tr,rp); TR=tr[-1]
def bump(s,t):   # two seats with a flat middle between them, side bolsters at the doors
    a=np.abs(s); fr=1-ease(np.clip((t-.42)/.12,0,1)); dish=-.022*np.exp(-((a-.385)/.12)**4)*ease(np.clip((.40-t)/.25,0,1)); mid=.006*np.exp(-(a/.17)**6); sd=.030*ease(np.clip((a-.555)/.05,0,1)); end=-.10*np.clip((a-.625)/.055,0,1)**2
    return (dish+mid+sd)*fr+end
def rcush(p):
    s,t=p[:,0],np.clip(p[:,1],0,TR); c=PR(t); x=np.sign(s)*np.minimum(np.abs(s),.625+(np.abs(s)-.625)*.45); f=c[:,0]-.10*np.clip((np.abs(x)-.50)/.15,0,1)**2*ease(np.clip((t-.30)/.25,0,1)); n=np.gradient(tr)[0]
    return np.c_[x,c[:,1]+bump(s,t),ZC-f]
R=[]
for g in(-1,1):
    X=lambda P:[(g*x,t) for x,t in P]
    R+=[dict(line=curve(X([(.232,-.01),(.231,.10),(.229,.22),(.224,.32),(.205,.385),(.165,.42),(.140,.45),(.128,.52),(.126,TR+.01)])),twin=.0045),
        dict(line=curve(X([(.545,-.01),(.547,.10),(.548,.25),(.546,.36),(.536,.42),(.520,.47),(.515,.56),(.515,TR+.01)])),twin=.0045),
        dict(line=curve(X([(.2262,.236),(.30,.222),(.385,.218),(.47,.222),(.5500,.236)])),twin=0,soft=1.2),
        dict(line=curve(X([(.385,-.01),(.385,.12),(.385,.219)])),twin=0,soft=.7)]
D1=dress(sg.box(-.70,0,.70,TR-.001),rcush,R,(0,3,.8),(0,.2),lambda x,y:.23<abs(x)<.546 and y<.50,name='bench',h=.0105)
bp=A([(.575,1.095),(.64,1.118),(.72,1.140),(.82,1.167),(.92,1.197),(1.02,1.231),(1.10,1.262),(1.155,1.288),(1.190,1.318),(1.202,1.352),(1.198,1.392),(1.180,1.420)]); tk=arc(bp); PK=PchipInterpolator(tk,bp); TK=tk[-1]; zt=lambda y:np.interp(y,bp[:9,0],tk[:9])
bn=nrm(A([.31,-1.]));   # outward of the reclined face in (height, back)
def rback(p):
    s,t=p[:,0],np.clip(p[:,1],0,TK); a=np.abs(s); c=PK(t); up=ease(np.clip((zt(1.10)-t)/.12,0,1)); dish=-.026*np.exp(-((a-.385)/.125)**4)*up; mid=.004*np.exp(-(a/.10)**6); sd=.022*ease(np.clip((a-.545)/.05,0,1))*up
    wt=np.interp(t,[0,zt(.7),zt(.95),zt(1.10),TK],[.640,.655,.640,.620,.600]); end=np.clip((a-(wt-.055))/.075,0,1); h=dish+mid+sd-.085*end**2.2; x=np.sign(s)*np.minimum(a,wt-.055+(a-wt+.055)*np.where(a>wt-.055,.62,1)); d=-.020*np.exp(-(((a-.385)/.09)**4))*np.exp(-((t-zt(1.17))/.05)**2)
    return np.c_[x,c[:,0]+bn[0]*(h+d),c[:,1]+bn[1]*(h+d)]
B=[]
for g in(-1,1):
    X=lambda P:[(g*x,t) for x,t in P]
    B+=[dict(line=curve(X([(.112,-.01),(.112,zt(.8)),(.112,zt(1.1)),(.112,TK+.01)])),twin=0,soft=2.2),
        dict(line=curve(X([(.236,-.01),(.233,zt(.70)),(.226,zt(.82)),(.224,zt(.92)),(.235,zt(1.00)),(.262,zt(1.045)),(.305,zt(1.075)),(.385,zt(1.082)),(.465,zt(1.075)),(.508,zt(1.045)),(.534,zt(1.00)),(.545,zt(.92)),(.543,zt(.82)),(.537,zt(.70)),(.534,-.01)]),420),twin=0),
        dict(line=curve(X([(.2262,zt(.765)),(.30,zt(.757)),(.385,zt(.754)),(.47,zt(.757)),(.5432,zt(.765))])),twin=0,soft=.8),
        dict(line=curve(X([(.590,-.01),(.596,zt(.8)),(.590,zt(1.0)),(.565,zt(1.12)),(.55,TK+.01)])),twin=.0045)]
D2=dress(sg.box(-.695,0,.695,TK-.001),rback,B,(0,1.5,-1),(0,.3),lambda x,y:any(sg.Polygon(q['line']).contains(sg.Point(x,y)) for q in(B[1],B[5])),name='bench',h=.0105)
rh=table([(1.120,.060,.004,.004),(1.128,.084,.022,.016),(1.155,.112,.036,.030),(1.21,.130,.046,.042),(1.27,.134,.050,.046),(1.32,.130,.046,.044),(1.355,.116,.032,.034),(1.375,.090,.016,.020),(1.382,.060,.004,.008)])
def hrest(cx,k,y0,dz):
    def f(p):
        a=p[:,0]/.10; y=np.clip(1.12+p[:,1],1.1201,1.3819); h=rh(y); c,s=np.cos(a),np.sin(a); e=2/2.6; m=(h[:,1]-h[:,2])/2; d=(h[:,1]+h[:,2])/2; yy=y0+(y-1.12)*k; zc=1.275+(yy-1.15)*.36+dz
        return np.c_[cx+h[:,0]*k*np.sign(s)*np.abs(s)**e,yy,zc-(m+d*np.sign(c)*np.abs(c)**e-.010*np.abs(s)**3*np.clip(c,0,1))]
    return f
HB=.10*np.pi
for cx,k,y0,dz in((-.385,1,1.105,0),(.385,1,1.105,0),(0,.78,1.150,.022)):
    q=lambda g:[(g*.075,-.01),(g*.083,.05),(g*.088,.11),(g*.086,.18),(g*.075,.235),(g*.068,.28)]
    ff=hrest(cx,k,y0,dz); dress(sg.box(-HB+1e-6,.0002,HB-1e-6,.2615),ff,[dict(line=curve(q(1)),twin=.004),dict(line=curve(q(-1)),twin=.004)],(cx,1.25,-3),(0,.13),lambda x,y:False,puff=.004,name='bench',h=.0105)
    for t_,sg_ in((.2614,1),): 
        r=ff(np.c_[np.linspace(-HB,HB,50)[:-1],np.full(49,t_)]); v=np.vstack([r.mean(0)+[0,.003,0],r]); f=A([(0,1+i,1+(i+1)%49) for i in range(49)]); n=smoothn(v,f); put('white.bench',(v,n*np.sign(n[0,1]),f if n[0,1]>0 else f[:,::-1]))
# back of the bench, folding panel in carpet
g=np.stack(np.meshgrid(np.linspace(-.60,.60,13),np.linspace(0,1,9)),-1).reshape(-1,2); m=grid(np.c_[g[:,0],lerp(.60,1.185,g[:,1]),lerp(1.24,1.432,g[:,1])].reshape(9,13,3)); put('carpet.bench',face(m,(0,.9,5)))
# buckles and belts of the bench
def buckle(o,ax,face_,name='bench',L=.075):
    ax=nrm(A(ax,float)); fc=nrm(A(face_,float)-ax*(A(face_,float)@ax)); sd=np.cross(ax,fc); bx=sg.box(-.0195,0,.0195,L).buffer(.0035)
    P=lambda k:(lambda p,h:A(o)+p[:,:1]*sd+p[:,1:2]*ax+(np.reshape(h,(-1,1))+k)*fc); put('dashlow.'+name,face(plate(bx,P(.009),.018,.004,3),A(o)+fc)); put('dashlow.'+name,face(plate(bx,lambda p,h:A(o)+p[:,:1]*sd+p[:,1:2]*ax-(np.reshape(h,(-1,1))+.009)*fc,.002,.004,3),A(o)-fc))
    put('red.'+name,face(plate(sg.box(-.015,L-.022,.015,L-.002).buffer(.002),P(.0115),.004,.0015,3),A(o)+fc)); put('slot.'+name,face(plate(sg.box(-.012,L+.0036,.012,L+.0040),P(.003),.004,0,1),A(o)+fc))
def strap(P,N,w=.047,th=.0012,name='webbing.bench'):
    P=even(P,max(30,int(arc(A(P,float))[-1]/.012))); N=nrm(np.stack([np.interp(np.linspace(0,1,len(P)),np.linspace(0,1,len(N)),A(N,float)[:,i]) for i in range(3)],1)); t=nrm(np.gradient(P,axis=0)); s=nrm(np.cross(t,N)); u=np.cross(s,t)
    sec=A([(-w/2,0),(-w/2+.001,th),(-w/6,th*.75),(w/6,th*.75),(w/2-.001,th),(w/2,0),(w/2-.001,-th),(-w/2+.001,-th)]); Q=P[:,None]+sec[None,:,:1]*s[:,None]+sec[None,:,1:]*u[:,None]; m=grid(Q,True,True); put(name,m if ((Q[:,2]-P)*m[1].reshape(Q.shape)[:,2]).sum()>0 else (m[0],-m[1],m[2][:,::-1]))
for x,g in((.175,1),(-.175,-1),(-.10,-1)): buckle((x,.618,1.085),(0,.45,-.9),(0,.9,.45),L=.062)
for g in(-1,1):
    strap([(g*.600,1.215,1.405),(g*.605,1.208,1.330),(g*.610,1.165,1.268),(g*.622,1.02,1.214),(g*.632,.86,1.165),(g*.640,.72,1.118),(g*.645,.60,1.085)],[(0,1,-.2),(0,.9,-.6),(-g*.1,.35,-1),(-g*.2,.2,-1),(-g*.3,.2,-1),(-g*.4,.2,-1)])
    q=A([g*.6255,.945,1.186]); put('dashlow.bench',face(plate(sg.box(-.022,-.030,.022,.030).buffer(.004),lambda p,h:q+np.c_[p[:,0],p[:,1]*.96,p[:,1]*.29-np.reshape(h,-1)-.004],.007,.003,3),(0,1,-3))); put('satin.bench',face(plate(sg.box(-.013,-.062,.013,-.030).buffer(.002),lambda p,h:q+np.c_[p[:,0],p[:,1]*.96,p[:,1]*.29-np.reshape(h,-1)-.0045],.0025,.0008,2),(0,1,-3)))
strap([(.150,1.206,1.40),(.150,1.200,1.325),(.150,1.158,1.272),(.150,1.02,1.214),(.150,.86,1.162),(.150,.72,1.122),(.150,.625,1.098)],[(0,1,-.2),(0,.9,-.6),(0,.35,-1),(0,.3,-1),(0,.3,-1)])
np.savez_compressed('bench.npz',**{k+s:v[i] for k,v in OUT.items() for i,s in enumerate(('_v','_n','_f','_t'))}); print('bench',{k:len(v[2]) for k,v in OUT.items()})
