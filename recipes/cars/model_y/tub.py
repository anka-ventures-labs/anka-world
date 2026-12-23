"""Everything round the seats: rear doors, pillars, floor, pedals, belts, boot. Right half mirrored."""
from geo import *
OUT={}
def put(name,*m): OUT[name]=join(*([OUT[name]] if name in OUT else []),*m)
C=np.load('cab.npz'); G=np.load('p2.npz')
from collections import Counter
def edgeof(k):
    v,f=G[k+'_v'],G[k+'_f']; e=Counter(tuple(sorted((int(a),int(b)))) for t in f for a,b in((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); return v[sorted({i for q,c in e.items() if c==1 for i in q})]
rr=lambda w,h,r: sg.box(-w/2+r,-h/2+r,w/2-r,h/2-r).buffer(r,quad_segs=8)
# ---------------------------------------------------------------- rear doors: the front card drawn to the rear opening
sm_=lambda z,a,b:np.polyval(np.polyfit(a,b,3),z)
zk=PchipInterpolator([-.80,-.64,-.55,-.22,.302],[.402,.455,.505,.800,1.215]); bf=lambda z:sm_(z,[-.80,-.64,-.426,-.244,-.028,.19,.30],[1.055,1.055,1.063,1.078,1.095,1.107,1.110]); br=lambda z:sm_(z,[.40,.45,.62,.79,.97,1.14,1.215],[1.118,1.122,1.134,1.142,1.153,1.170,1.180]); xr=lambda z:sm_(z,[.40,.45,.62,.79,.97,1.14,1.215],[.811,.809,.797,.776,.756,.743,.728])
SL=C['doorstrip']; SL=SL[np.argsort(SL[:,2])]; SL=SL[SL[:,2]>-.78]; qz=zk(SL[:,2]); res=[SL[:,k]-np.polyval(np.polyfit(qz[SL[:,2]>-.35],SL[SL[:,2]>-.35,k],1),qz) for k in(0,1)]; res=[r*(1-0*r) for r in res]
def rear(p):
    z=zk(p[:,2]); k=ease(np.clip((p[:,1]-.80)/.24,0,1)); w=ease(np.clip((p[:,1]-.93)/.09,0,1)); p=p-np.c_[np.interp(p[:,2],SL[:,2],res[0])*w,np.interp(p[:,2],SL[:,2],res[1])*w,0*w]; return np.c_[p[:,0]+(xr(z)-.817)*(.45+.55*k),p[:,1]+(br(z)-bf(p[:,2]))*k,z]
for k in('fabric.door','mesh.door','white.door','dashlow.door','liner.bin','channel.door','strip.door','dash.doorcap','leather.handle','thread.handle','leather.rest','thread.rest','gloss.opener','icon.opener'):
    v,n,f=C[k+'_v'],C[k+'_n'],C[k+'_f']; r=v[:,0]>0; ix=np.cumsum(r)-1; f=ix[f[r[f].all(1)]]; v,n=v[r],n[r]; e=1e-3; w=rear(v); J=np.stack([(rear(v+d)-rear(v-d))/(2*e) for d in np.eye(3)*e],2); n=nrm(np.einsum('nij,nj->ni',np.linalg.inv(J).transpose(0,2,1),n)); put(k.split('.')[0]+'.rear',both((w,n,f)))
# one window switch at the rear
P0=rear(A([[.7435,.8270,-.205]]))[0]; tp=lambda p,h:P0+np.c_[p[:,1],np.reshape(h,-1),p[:,0]]
put('gloss.rear',both(face(plate(rr(.075,.036,.009),lambda p,h:tp(p,h+.0022),.006,.0015,3),P0+[0,1,0]))); put('bezel.rear',both(face(plate(rr(.030,.018,.004),lambda p,h:tp(p,h+.0062+.0035*np.clip(-p[:,0]/.014,-1,1)),.005,.0014,3,h=.006),P0+[0,1,0])))
# speaker rosette ahead of the grip
S0=A([.7375,.905,.505]); a=np.linspace(0,2*np.pi,49)
# ---------------------------------------------------------------- pillar between the doors
yy=np.r_[np.linspace(.40,1.03,14),np.linspace(1.055,1.475,20)]; fz=lambda y:np.interp(y,[.4,1.107,1.18,1.34,1.475],[.285,.292,.300,.350,.375]); rz=lambda y:np.interp(y,[.4,1.12,1.16,1.33,1.475],[.415,.415,.415,.462,.485]); px=lambda y:np.interp(y,[.40,.60,.86,1.08,1.16,1.33,1.475],[.735,.740,.735,.785,.772,.728,.676])
def rail(t,o,y): return np.c_[px(y)-o,y,lerp(fz(y),rz(y),t)]
for nm,y in(('dashlow.pillar',yy[yy<1.04]),('cloth.pillar',yy[yy>1.04])):
    put(nm,both(face(skin([rail(-.02,-.035,y),rail(.0,-.012,y),rail(.06,.006,y),rail(.22,.014,y),rail(.5,.017,y),rail(.78,.014,y),rail(.94,.006,y),rail(1.0,-.012,y),rail(1.02,-.035,y)],[1,2,2,3,3,2,2,1]),(0,1,.38))))
# ---------------------------------------------------------------- front belts, hanging by the pillar
exec(open('seats.py').read().split("def buckle(")[1].join(["def buckle(",""]).split("for x,g in((.175,1)")[0].replace("name='bench'","name='belt'").replace("'webbing.bench'","'webbing.belt'"))
strap([(.7045,1.232,.390),(.7045,1.20,.388),(.704,1.05,.384),(.703,.80,.384),(.702,.55,.386),(.704,.42,.390)],[(-1,0,-.1),(-1,0,-.1),(-1,0,-.1),(-1,0,-.1),(-1,0,-.1),(-1,0,-.1)]); OUT['webbing.belt']=both(OUT['webbing.belt'])
q=A([.7025,.86,.384]); fr_=lambda p,h,o:q+np.c_[-np.reshape(h,-1)-o,p[:,1],p[:,0]]
put('dashlow.belt',both(face(plate(rr(.050,.062,.006),lambda p,h:fr_(p,h,.005),.009,.003,3),(0,.86,.38)))); put('satin.belt',both(face(plate(sg.box(-.014,-.066,.014,-.030).buffer(.002).difference(sg.box(-.008,-.058,.008,-.048)),lambda p,h:fr_(p,h,.004),.003,.0008,2),(0,.8,.38))))
put('dashlow.belt',both(face(plate(rr(.075,.050,.012),lambda p,h:A([.703,1.240,.392])+np.c_[-np.reshape(h,-1)-.004,p[:,1],p[:,0]],.014,.004,3),(0,1.2,.38))))
# ---------------------------------------------------------------- floor, sills, toe board and tunnel in carpet
xs=A([.0,.10,.150,.158,.170,.30,.45,.60,.70,.725,.740,.752]); hx=A([.235,.235,.225,.10,.012,0,0,0,.010,.045,.085,.095])
zs=np.r_[-1.13,-1.10,-1.04,-.98,-.93,-.88,-.82,np.linspace(-.70,.50,13),.56,.70,.80,.86]
fy=PchipInterpolator([-1.13,-1.04,-.96,-.88,-.80,-.6,.3,.5,.9],[.80,.62,.47,.365,.332,.325,.325,.335,.340]); tun=lambda z:np.interp(z,[-1.1,-.7,.45,.62],[1,1,1,.12])
X,Zg=np.meshgrid(xs,zs); H=np.where(X<.171,hx[None]*tun(Zg),hx[None]); put('carpet.floor',both(face(grid(np.stack([X,fy(Zg)+H,Zg],-1)),(0,3,-.2))))
put('satin.sill',both(join(face(plate(sg.box(-.36,-.013,.36,.013).buffer(.003),lambda p,h:np.c_[.782+p[:,1],np.full(len(p),.424)+np.reshape(h,-1),-.25+p[:,0]],.003,.0012,2),(.78,3,0)),face(plate(sg.box(-.25,-.013,.25,.013).buffer(.003),lambda p,h:np.c_[.782+p[:,1],np.full(len(p),.424)+np.reshape(h,-1),.76+p[:,0]],.003,.0012,2),(.78,3,.7)))));
put('dashlow.sill',both(face(skin([np.c_[np.full(12,x),np.full(12,y),np.linspace(-.80,1.0,12)] for x,y in((.745,.419),(.760,.424),(.80,.4235),(.822,.415),(.832,.395))],2),(.75,3,.1))))
# kick panel ahead of the door
put('dashlow.kick',both(face(skin([A([(.80,.42,-.74),(.80,.65,-.74),(.80,.90,-.74)]),A([(.757,.42,-.795),(.757,.65,-.795),(.757,.90,-.795)]),A([(.735,.44,-.90),(.735,.66,-.90),(.735,.86,-.90)]),A([(.70,.64,-1.06),(.70,.74,-1.06),(.70,.86,-1.06)])],4),(0,.7,-.8))))
# mats with a bound edge
def mat(poly,sx=1):
    up=lambda p,h:np.c_[p[:,0],fy(p[:,1])+.012+np.reshape(h,-1),p[:,1]]; m=face(plate(poly,up,.008,.002,2,h=.05),(poly.centroid.x,3,poly.centroid.y)); put('mat.floor',m); R=even(A(poly.buffer(-.006).exterior.coords),260); put('mesh.floor',tube(up(R,np.full(len(R),.0005))[:-1],oval(.0065,.0022,8),closed=True)); 
fm=sg.Polygon([(.20,-.93),(.36,-.965),(.60,-.955),(.675,-.88),(.690,-.60),(.690,-.30),(.665,-.26),(.21,-.26),(.185,-.30),(.185,-.88)]).buffer(-.03).buffer(.03); rm=sg.Polygon([(.03,.47),(.69,.47),(.69,.72),(.03,.72)]).buffer(-.03).buffer(.03)
for p in(fm,rm):
    for s in(-1,1): mat(shapely.affinity.scale(p,s,1,origin=(0,0)))
# under the bench
put('dashlow.riser',both(face(skin([np.c_[np.linspace(0,.70,8),np.full(8,y),np.full(8,z)] for y,z in((.33,.80),(.36,.755),(.40,.742),(.52,.735))],3),(0,.4,-1))))
# ---------------------------------------------------------------- pedals
def slab(c,x,y,poly,name,t=.012,r=.004): c=A(c,float); x=nrm(A(x,float)); y=nrm(A(y,float)-x*(A(y,float)@x)); n=np.cross(x,y); put(name,face(plate(poly,lambda p,h:c+p[:,:1]*x+p[:,1:2]*y+np.reshape(h,(-1,1))*n,t,r,3),c+n))
bx,by=(1,0,0),(0,.93,-.36)
slab((-.366,.538,-.918),bx,by,sg.Polygon([(-.047,.030),(.047,.030),(.043,-.034),(-.043,-.034)]).buffer(-.008).buffer(.012),'rubber.pedal',.014)
for i in range(6): slab(A([-.366-.035+.014*i,.538,-.918])+A([0,.36,.93])*.0022,bx,by,rr(.0062,.052,.0025),'rubber.pedal',.0022,.0012)
slab((-.219,.525,-.915),bx,(0,.86,-.51),sg.Polygon([(-.023,.075),(.021,.075),(.027,-.075),(-.027,-.075)]).buffer(-.008).buffer(.010),'rubber.pedal',.014)
for i in range(9): slab(A([-.219,.525,-.915])+A([0,.86,-.51])*(-.060+.015*i)+A([0,.51,.86])*.002,bx,(0,.86,-.51),rr(.038,.0055,.0024),'rubber.pedal',.0022,.0012)
put('hub.pedal',tube([(-.362,.545,-.930),(-.345,.62,-.960),(-.325,.74,-.985),(-.32,.86,-1.0)],oval(.011,.006,14,3),up=(0,0,1))); put('hub.pedal',tube([(-.219,.56,-.940),(-.219,.64,-.985),(-.222,.76,-1.0)],oval(.012,.008,14,3),up=(0,0,1)))
slab((-.585,.44,-.930),bx,(0,.80,-.60),rr(.095,.235,.02),'rubber.pedal',.02); 
# ---------------------------------------------------------------- the back: pillars round the quarter glass, boot sides, tailgate lining
qe=edgeof('tint.gquart1'); he=edgeof('glass.hatch1'); by_=lambda E,m,k:(lambda q:q[np.argsort(q[:,k])])(E[m])
qt=by_(qe,(qe[:,1]>1.322)&(qe[:,2]>1.24),2); qt=qt[::max(1,len(qt)//14)]; ht=by_(he,(he[:,0]>.475)&(he[:,2]>1.42)&(he[:,2]<2.0),2); ht=ht[::max(1,len(ht)//14)]
ql=by_(qe,(qe[:,2]>1.225)&(qe[:,0]>.644)&(np.interp(qe[:,2],[1.22,1.411,1.575],[1.19,1.232,1.325])>qe[:,1]),2); ql=ql[::max(1,len(ql)//14)]
cub=lambda P,a,b,n,d=3:(lambda z:np.stack([np.polyval(np.polyfit(P[:,2],P[:,0],d),z),np.polyval(np.polyfit(P[:,2],P[:,1],d),z),z],1))(np.linspace(a,b,n))
qi=A([-.006,0,0]); QT=cub(np.vstack([qt,[(.638,1.302,1.62)]*3]),1.24,1.62,30)+qi; HT=cub(ht,1.42,1.94,30)+[.004,-.004,0]
put('cloth.dpillar',both(face(skin([QT,lerp(QT,HT,.12)+[-.012,-.008,0],lerp(QT,HT,.5)+[-.020,-.018,0],lerp(QT,HT,.88)+[-.006,-.012,0],HT],[2,3,3,2]),(0,1.1,1.5))))
rg=edgeof('tint.grear1'); y=np.linspace(1.185,1.425,16); E=rg[(rg[:,2]>1.17)&(rg[:,1]>1.17)]; E=E[np.argsort(E[:,1])]; F=qe[(qe[:,2]<1.262)]; F=F[np.argsort(F[:,1])]
pf=lambda E,k:np.polyval(np.polyfit(E[:,1],E[:,k],2),y); RE=np.c_[pf(E,0),y,pf(E,2)]; FE=np.c_[pf(F,0),y,pf(F,2)]; mz=(RE[:,2]+FE[:,2])/2; wz=np.maximum(np.abs(FE[:,2]-RE[:,2])/2,.012)
sh=lambda o,k:np.c_[(RE[:,0]+FE[:,0])/2-o,y,mz+wz*k]; put('cloth.cpillar',both(face(skin([sh(.004,-1.35),sh(.014,-.9),sh(.020,0),sh(.014,.9),sh(.004,1.35)],2),(0,1.3,1.2))))
QL=even(np.vstack([cub(ql,1.225,1.56,12),[(.640,1.292,1.66),(.560,1.272,1.86),(.485,1.254,2.055)]]),46)+qi*1.2; k=lambda x,y,t:np.c_[lerp(QL[:,0],np.full(46,x),t),np.full(46,y),lerp(QL[:,2],np.linspace(1.235,2.10,46),t)]
put('dashlow.boot',both(face(skin([QL,QL+[-.018,-.010,0],k(.565,1.05,.75),k(.545,.95,1)],[2,4,3]),(0,1,1.7)))); put('carpet.boot',both(face(skin([k(.545,.95,1),k(.535,.80,1),k(.525,.640,1),k(.505,.625,1)],3),(0,1,1.7))))
put('carpet.boot',face(grid(np.stack([np.stack([np.linspace(-.52,.52,9),np.full(9,.625),np.full(9,z)],1) for z in np.linspace(1.22,2.12,8)])),(0,3,1.7)))
HB=by_(he,(he[:,2]>2.03)&(he[:,1]<1.27),0); HB=even(HB,24)+[0,-.004,-.004]
put('dashlow.gate',both(face(skin([HB,HB+[0,-.016,-.024],np.c_[HB[:,0],np.full(24,1.10),HB[:,2]-.020],np.c_[HB[:,0]*1.02,np.full(24,.90),HB[:,2]-.02],np.c_[HB[:,0]*1.04,np.full(24,.66),np.full(24,2.115)]],[2,4,4,3]),(0,1,1.5))))
# wheel arch and side bolster beside the bench
W=[A([(.735,1.170,1.205),(.700,.95,1.20),(.690,.75,1.16),(.690,.60,1.10)]),A([(.690,1.175,1.225),(.668,.95,1.195),(.665,.75,1.135),(.668,.60,1.07)]),A([(.655,1.150,1.30),(.625,.95,1.24),(.625,.75,1.17),(.63,.60,1.12)]),A([(.60,1.150,1.36),(.585,.95,1.33),(.59,.75,1.26),(.60,.60,1.20)])]
put('dashlow.side',both(face(skin([np.c_[np.full(6,x),yy_,np.full(6,z)] for yy_ in[np.linspace(.40,1.13,6)] for x,z in((.70,1.24),(.79,1.20),(.80,1.05),(.80,.90))],3),(0,.8,1.0))))
put('white.side',both(face(skin([even(w,16) for w in W],4),(0,1,.6))))
put('channel.under',face(grid(np.stack([np.stack([np.linspace(-.80,.80,9),np.full(9,.405),np.full(9,z)],1) for z in np.linspace(.70,1.26,5)])),(0,3,1.0)))
np.savez_compressed('tub.npz',**{k+s:v[i] for k,v in OUT.items() for i,s in enumerate(('_v','_n','_f'))}); print({k:len(v[2]) for k,v in OUT.items()})
