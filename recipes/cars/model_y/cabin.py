# The cabin, built from lines measured in the photographs. Car metres, right half mirrored where the car is.
from geo import *
import json,sys
Z=dict(np.load('doorlines.npz')); D=dict(np.load('dashlines.npz')); G=np.load('p2.npz')
OUT={}
def put(name,*m): OUT[name]=join(*([OUT[name]] if name in OUT else []),*m)
def upto(C,x): i=np.searchsorted(C[:,0],x); return np.vstack([C[:i],[[np.interp(x,C[:,0],C[:,k]) for k in range(3)]]])
# ---------------------------------------------------------------- dashboard
strip=Z['strip'].copy()
# along the door the light is one easy curve; two photographs meet at z=-.3 and leave a step there, so ease through it
i_=(strip[:,2]>-.80)&(strip[:,0]>.6); q_=strip[i_]; w_=np.where(q_[:,2]<-.70,6.,1.)*np.where(np.abs(q_[:,2]+.30)<.09,.05,1.)
for k_ in(0,1):
    f_=np.polyval(np.polyfit(q_[:,2],q_[:,k_],4,w=w_),q_[:,2]); b_=ease(np.clip((q_[:,2]+.78)/.12,0,1)); q_[:,k_]=lerp(q_[:,k_],f_,b_)
strip[i_]=q_; Z['strip']=strip
cut=np.argmin(np.abs(strip[:,2]+.772)+(strip[:,0]<.5)*9); S0=strip[:cut+1]; TIP=D['fabtop'][-1]
nA,nB=70,14
def two(C,x,end=None,n=nB):   # a rail in two lengths: up to the fabric's tip, then round to the end of the dash
    a=even(upto(C,x),nA); return a
ks=np.argmin(np.abs(S0[:,0]-.60)); sA,sB=even(S0[:ks+1],nA),even(S0[ks:],nB)
tipx=.652; fT=even(D['fabtop'],nA); fB=even(D['fabbot'],nA); vB=even(D['ventbot'],nA); rd=even(D['ridge'],nA); sm=even(upto(D['seam'],.655),nA); smB=even(np.vstack([upto(D['seam'],.655)[-1:],D['seam'][D['seam'][:,0]>.66],[(.722,1.0125,-.612)]]),nB)
# the fabric closes to a point, the slot with it
w=np.clip((fT[:,0]-.56)/(tipx-.56),0,1)[:,None]; T=A([.654,1.0605,-.700]); fT=lerp(fT,T,w**6); fB=lerp(fB,T-[0,.003,-.003],w**6); vB=lerp(even(np.vstack([D['ventbot'],[T-[.002,.010,-.012]]]),nA),T-[.0,.0075,-.008],w**8); rd=np.stack([np.interp(np.linspace(0,.652,nA),rd[:,0],rd[:,k]) if k else np.linspace(0,.652,nA) for k in range(3)],1)
EDGE=even([(S0[-1]),(.690,1.056,-.735),(.707,1.036,-.69),(.722,1.0125,-.612)],40)
up=A([0,1.,0]); bk=A([0,0,1.])
def off(C,y,z,x=0.): return C+A([x,y,z])
# padded top: from under the glass to the lip above the light
rim=G['glass.ws0_v']; 
from collections import Counter,defaultdict
f_=G['glass.ws0_f']; e_=Counter(tuple(sorted((int(a),int(b)))) for t in f_ for a,b in((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); b_=rim[sorted({i for k,c in e_.items() if c==1 for i in k})]; b_=b_[(b_[:,2]<-1.02)&(b_[:,1]<1.14)&((np.abs(b_[:,0])>1e-3)|(b_[:,2]<-1.185))]; b_[:,0]=np.abs(b_[:,0]); b_=b_[np.argsort(b_[:,0])]
gx=np.linspace(0,.70,40); gz=np.interp(gx,b_[:,0],b_[:,2]); gy=np.interp(gx,b_[:,0],b_[:,1]); GL=np.c_[gx,gy-.010,gz-.03]
full=np.vstack([sA,sB[1:]]); GLs=np.stack([np.interp(np.linspace(0,1,len(full))**1.0*.70,gx,GL[:,k]) for k in range(3)],1)
lip=off(full,.0135,-.004); 
put('dash.top',both(face(skin([GLs,lerp(GLs,lip,.5)+[0,.004,0],lerp(GLs,lip,.88)+[0,.004,0],off(full,.0155,-.011),lip,off(full,.0090,-.0005),off(full,.0060,-.0015)],[5,4,3,2,2,1]),(0,3,0))))
# the light: a slim diffuser set into a dark channel
put('channel.dash',both(face(skin([off(full,.0060,-.0015),off(full,.0032,-.006),off(full,-.0032,-.006),off(full,-.0055,-.0008)],1),(0,1.1,0))))
put('strip.dash',both(face(skin([off(full,.0024,-.0062),off(full,.0016,-.0035),off(full,-.0016,-.0035),off(full,-.0024,-.0062)],1),(0,1.1,0))))
# face between light and fabric; it runs on past the fabric's tip to the end of the dash
pd=off(full,-.0055,-.0008); pA,pB=pd[:nA],pd[nA-1:]
bend=lambda a,b,t,h: lerp(a,b,t)+up*h
put('dash.face',both(face(skin([pA,bend(pA,fT,.12,-.0035),bend(pA,fT,.5,-.003),bend(pA,fT,.93,-.0012),off(fT,-.0012,0)],[2,4,4,1]),(0,3,0))))
# the end: light's end, the point of the fabric and the seam meet the door
tw=np.linspace(0,1,nB)[:,None]; mid=even([T-[0,.003,-.003],(.676,1.0525,-.699),(.7035,1.041,-.701)],nB); e1=np.stack([lerp(pB,mid,k) for k in(.12,.5)],1)
sB0=off(smB,.0035,-.004)
crossB=[pB,bend(pB,mid,.12,-.0035*1),bend(pB,mid,.5,-.002),mid]; Ae=[vB[-1],rd[-1],lerp(rd[-1],(sm[-1]+up*.0035-bk*.004),.35)+up*.0012,lerp(rd[-1],(sm[-1]+up*.0035-bk*.004),.75)+up*.001]
lowB=[mid]
for a_,k_ in zip(Ae,(.12,.35,.55,.8)): r_=lerp(mid,sB0,k_)+up*.004*np.sin(np.pi*k_); lowB.append(r_+(a_-r_[0])*(1-ease(tw)))
lowB.append(sB0)
put('dash.face',both(face(skin(crossB+lowB[1:],[2,4,4,2,3,3,3,2]),(0,3,1))))
# fabric roll
wv=(1-w**5); nose=fB+(up*.0085-bk*.0055)*wv; 
put('fabric.dash',both(face(skin([off(fT,-.0012,0),fT+up*.0012*wv+bk*.003*wv,lerp(fT,nose,.35)+up*.0045*wv,lerp(fT,nose,.8)+up*.0038*wv,lerp(nose,fB,.0)+up*.001,lerp(nose,fB,.55)+bk*.0022*wv,fB],[1,4,5,3,2,2]),(0,3,0))))
# the air slot, its two vanes and the shelf below
inn=lambda C,y,z: off(C,y,z)
put('slot.dash',both(face(skin([fB,inn(fB,-.002,-.010),inn(fB,-.006,-.055)],[2,2]),(0,0,2))),both(face(skin([inn(vB,0,0),inn(vB,-.0015,-.012),inn(vB,-.004,-.055)],[2,2]),(0,3,1))),both(face(skin([inn(fB,-.006,-.055),inn(vB,-.004,-.055)],1),(0,1.05,2))))
mv=lerp(fB,vB,.5); th=.0016*(1-w**6); put('vane.dash',both(face(skin([off(mv,0,-.05),mv*[1,1,1]+up*th+bk*-.014,off(mv,0,-.0125),mv-up*th+bk*-.014,off(mv,-.0005,-.05)],1),(0,1.05,3))))
rA=rd; s0=off(sm,.0035,-.004)
put('dash.shelf',both(face(skin([vB,off(vB,.0004,.004),lerp(vB,rA,.55)+up*.0012,off(rA,.0002,-.0014)],[1,3,2]),(0,3,0))),both(face(skin([off(rA,-.0006,.0012),lerp(rA,s0,.35)+up*.0012,lerp(rA,s0,.75)+up*.0010,s0],[4,4,2]),(0,3,2))))
ki=np.searchsorted(rA[:,0],.59); rs=even(rA[:ki],50); tp=np.clip((.59-rs[:,0])/.02,0,1)[:,None]; put('satin.ridge',both(face(skin([rs+(up*.0002-bk*.0014),rs+(up*.0010*tp-bk*.0004),rs+(up*.0005*tp+bk*.0008),rs+(-up*.0006+bk*.0012)],1),(0,3,2))))
put('dash.shelf',both(face(skin([off(rA,.0002,-.0014),off(rA,-.0006,.0012)],1),(0,3,2))))
# stitched seam and the dark lower half
SM=np.vstack([sm,smB[1:]]); put('dash.seam',both(face(skin([off(SM,.0035,-.004),off(SM,.0010,-.0008),off(SM,-.0004,-.0008),off(SM,-.0014,-.0016)],1),(0,1.1,3))))
LOW=[off(SM,-.0014,-.0016),off(SM,-.0035,.0004),off(SM,-.0085,.0012),off(SM,-.018,-.001)]
ex=np.clip((SM[:,0]-.62)/.1,0,1)[:,None]
for y,z in((.985,-.625),(.966,-.642),(.923,-.688),(.861,-.741),(.80,-.80),(.74,-.88)): 
    q=SM.copy(); q[:,1]=y; q[:,2]=z+ (SM[:,2]+.632)*.6*(y>.9); q[:,0]=SM[:,0]*lerp(1.,.707/.722,min(1,(1.0-y)/.04)); LOW.append(q)
put('dashlow.face',both(face(skin(LOW,[1,1,2,3,3,5,5,4,3]),(0,1.1,3))))
for dy,dz,nn in((.0036,-.0034,(0,.75,.66)),(-.0044,.0010,(0,.12,1))): 
    L=off(SM,dy,dz); put('thread.dash',both(stitches(even(L,400),np.tile(nrm(A(nn,float)),(400,1)))))

# ---------------------------------------------------------------- centre screen, 15.4 inch
J=json.load(open('cabin.json'))['pts']; g_=lambda n:A(J[n])
sc=(g_('scr_tl')+g_('scr_tr')+g_('scr_br')+g_('scr_bl'))/4; su=nrm(g_('scr_tr')-g_('scr_tl')+g_('scr_br')-g_('scr_bl')); sv=nrm(g_('scr_tl')-g_('scr_bl')+g_('scr_tr')-g_('scr_br')); sv=nrm(sv-su*(sv@su)); sn=np.cross(su,sv); SW,SH=.3452,.2256
su[1]*=0; su=nrm(su); sv=nrm(sv-su*(sv@su)); sn=np.cross(su,sv)
at=lambda p,h: sc+p[:,:1]*su+p[:,1:2]*sv+np.reshape(h,(-1,1))*sn
rr=lambda w,h,r: sg.box(-w/2+r,-h/2+r,w/2-r,h/2-r).buffer(r,quad_segs=8)
put('gloss.screen',plate(rr(SW-.003,SH-.003,.0095),at,.0025,.0012,3)); put('alu.screen',plate(rr(SW,SH,.011),lambda p,h:at(p,h-.0012),.0095,.0016,3)); 
bk_=rr(SW-.012,SH-.012,.012); bm=plate(bk_,lambda p,h:at(p*[-1,1],-.0105-h),.002,.004,3); put('bezel.back',bm)
put('bezel.arm',tube([sc-sn*.012-sv*.03,sc-sn*.035-sv*.035,A([0,.985,-.70]),A([0,.965,-.78])],oval(.055,.03,24,4)))
SCREEN=dict(center=(sc+sn*.0004).tolist(),right=su.tolist(),up=sv.tolist(),width=SW-.012,height=SH-.012)
# ---------------------------------------------------------------- phone pad below it
C_=dict(np.load('conslines.npz')); ch=C_['chrome'][::-1]; ps=C_['padseam'][::-1]   # from the foot upwards
foot,top_=ch[0]*[0,1,1],ch[-1]*[0,1,1]; pv=nrm(top_-foot); pn=nrm(np.cross([1,0,0],pv)); pn=pn*np.sign(pn[1]); PL=np.linalg.norm(top_-foot)+.03; wx=lambda t:np.interp(t,[0,PL-.03],[ch[0,0],ch[-1,0]],right=ch[-1,0]+.03*(ch[-1,0]-ch[0,0])/(PL-.03))
padp=lambda p,h: foot+p[:,:1]*A([1,0,0])+p[:,1:2]*pv+np.reshape(h,(-1,1))*pn
def trap(o,r,y0=0.):   # the frame's outline, drawn in or out by o
    q=sg.Polygon([(-wx(0)-o,y0-o),(wx(0)+o,y0-o),(wx(PL)+o,PL+.02),(-wx(PL)-o,PL+.02)]); return q.buffer(-r).buffer(r,quad_segs=8)
ring=trap(.0011,.0135).difference(trap(-.0014,.0115)); put('satin.pad',plate(ring,lambda p,h:padp(p,h+.0012),.003,.0006,2))
cor=lambda p,h: padp(p,h-.0035+.0016*np.exp(-((np.abs(p[:,0])-.030)/.004)**2)*np.clip((p[:,1]-.02)/.02,0,1)+.0045*np.exp(-(p[:,0]/.007)**2)*np.clip((p[:,1]-.03)/.03,0,1)); put('suede.pad',plate(trap(-.0014,.0115),cor,.001,.0,1,h=.0055))
# the leather surround and the console's side shell, one skin from the dash to the back of the armrest
cy=lambda z:.745+.107*(z+.511)
zs=np.r_[np.linspace(-.80,-.56,26),np.linspace(-.555,-.50,14)[1:],np.linspace(-.48,.42,24)]
def sect(z):
    k=ease(np.clip((z+.560)/.045,0,1)); t=(z+.556)/(ch[-1,2]-ch[0,2]); xi=ch[0,0]+t*(ch[-1,0]-ch[0,0]); yi=ch[0,1]+t*(ch[-1,1]-ch[0,1]); ts=(z-ps[0,2])/(ps[-1,2]-ps[0,2]); xsm=ps[0,0]+ts*(ps[-1,0]-ps[0,0]); ysm=ps[0,1]+ts*(ps[-1,1]-ps[0,1])
    a=A([(xi+.0012,yi+.001,z),(lerp(xi,xsm,.45),lerp(yi,ysm,.4)+.004,z),(xsm-.004,ysm+.0015,z),(xsm,ysm-.0012,z),(xsm+.004,ysm-.007,z),(xsm+.010,ysm-.045,z),(xsm+.006,lerp(ysm,.45,.55),z),(.168,.44,z),(.185,.27,z)])
    y=cy(z); wr=.0985; b=A([(wr,y-.004,z),(wr+.0012,y+.0008,z),(wr+.007,y+.0030,z),(wr+.0125,y+.0016,z),(wr+.0195,y-.0045,z),(wr+.026,y-.018,z),(wr+.032,y-.065,z),(.139,.52,z),(.158,.27,z)]); return lerp(a,b,k)
SX=np.stack([sect(z) for z in zs]); q=PchipInterpolator(np.r_[0,.6,1.4,1.8,2.3,3.3,5,7,9],SX,axis=1)(np.r_[np.linspace(0,1.4,7),np.linspace(1.4,3.3,10)[1:],np.linspace(3.3,9,9)[1:]]); put('leather.console',both(face(grid(q),(1.5,1.2,-.2))))
tl=even(ps,200); 
for d in(-.0034,.0034):
    L=np.stack([PchipInterpolator(np.r_[0,.6,1.4,1.8,2.3,3.3,5,7,9],sect(z))(1.8+d*(150 if d<0 else 75)) for z in np.linspace(-.575,-.76,60)]); put('thread.pad',both(stitches(L,np.tile(nrm(A([.55,.75,.3])),(60,1)))))
# the padded foot that closes the pad towards the driver
fx=np.linspace(-1,1,41); 
def footrow(y,z,x,r=.010): t=np.abs(fx)**8; return np.c_[fx*x,np.full(41,y),z-t*r*.6]
put('leather.foot',face(skin([footrow(.7628,-.5570,.0975,0),footrow(.7615,-.549,.1005),footrow(.758,-.5405,.1035),footrow(.7515,-.5345,.1055),footrow(.744,-.5335,.106),footrow(.738,-.537,.106)],2),(0,1.6,.6)))
# ---------------------------------------------------------------- console: sliding lid, cup holders, armrest
sl=lambda p,h: np.c_[p[:,0],cy(p[:,1])+np.reshape(h,-1),p[:,1]]
lid=sg.box(-.0962,-.545,.0962,-.3395); put('lid.front',face(plate(lid,lambda p,h:sl(p,h+.0010*(1-(p[:,0]/.0962)**2)),.004,.0008,2,h=.02),(0,3,0)))
hx=lambda x,y:(x/1000,-.3395+(-y)/1000)
hand=sg.Polygon([hx(-96,5),hx(-96,-1.5),hx(96,-1.5),hx(96,1),hx(80,4.5),hx(60,9.5),hx(8,10.5),hx(0,9),hx(-7,4.2)]).buffer(-.0008).buffer(.0008); put('satin.lid',face(plate(hand,lambda p,h:sl(p,h+.0016+.0022*np.clip((-.3425-p[:,1])/.006,0,1)),.0030,.0007,2),(0,3,0)))
put('satin.lidlip',face(skin([np.c_[np.linspace(-.096,.096,30),cy(-.338)*np.ones(30)+d,np.full(30,-.338+e)] for d,e in((.0010,0),(-.001,.0020),(-.006,.0026),(-.013,.0010))],1),(0,1.2,1)))
bx=lambda p,h: sl(p,h-.017)
cups=[sg.Point(s*.0475,-.2360).buffer(.0405,quad_segs=16) for s in(-1,1)]; tray=sg.box(-.0962,-.42,.0962,-.150); hole=shapely.unary_union(cups+[sg.box(-.02,-.246,.02,-.226)])
put('liner.tray',face(plate(tray.difference(hole),bx,.001,0,1),(0,3,0)))
well=A(hole.exterior.coords)[:-1]; well=well if sg.LinearRing(well).is_ccw else well[::-1]; cen=well.mean(0)
def wrow(d,k): return np.vstack([sl(well*[1,1]+(cen-well)*0+(-nrm(np.c_[np.roll(well,-1,0)-np.roll(well,1,0)]@A([[0,1],[-1,0]])))*k,np.full(len(well),-.017-d))]*1)
W_=[wrow(d,k) for d,k in((0,0),(.004,.0005),(.045,.003),(.072,.0045),(.076,.010))]; Q=np.stack(W_,1); Q=np.concatenate([Q,Q[:1]]); m=grid(Q); put('liner.cups',m if ((A([0,.72,-.236])-m[0])*m[1]).sum()>0 else (m[0],-m[1],m[2][:,::-1])); put('liner.cups',face(plate(hole.buffer(-.004),lambda p,h:sl(p,h-.092),.001,0,1),(0,3,0)))
rg=np.c_[well,np.zeros(len(well))]; put('satin.cups',tube(sl(well,np.full(len(well),-.0162)),oval(.0014,.0012,8),closed=True))
for s in(-1,1): put('liner.wall',face(skin([np.c_[np.full(20,s*.0965),cy(np.linspace(-.42,-.12,20))-d,np.linspace(-.42,-.12,20)] for d in(.0005,.019)],1),(0,.76,-.25)))
put('lid.rear',face(plate(sg.box(-.0962,-.1935,.0962,.02),lambda p,h:sl(p,h),.004,.0008,2),(0,3,0)))
# armrest: measured seam and base, a soft crown above
sm_,bs_=C_['armseam'],C_['armbase']; zr=np.r_[-.198+.034*(1-np.cos(np.linspace(0,np.pi/2,12))),np.linspace(-.158,.150,34)]
def arm(z):
    f=np.clip((z+.198)/.034,0,1); r=np.sqrt(np.clip(1-(1-f)**2.2,0,1)); b=np.clip((.150-z)/.03,0,1); r*=np.sqrt(np.clip(1-(1-b)**2.4,0,1))*.25+.75
    x=np.interp(z,sm_[:,2],sm_[:,0])*lerp(.80,1.,r); y=np.interp(z,sm_[:,2],sm_[:,1]); xb=np.interp(z,bs_[:,2],bs_[:,0])*lerp(.82,1,r)-.004; yb=np.interp(z,bs_[:,2],bs_[:,1]); dz=-.0
    return A([(0,y+.0105,z),(x*.55,y+.0098,z),(x*.84,y+.0072,z),(x*.955,y+.0032,z),(x-.0006,y-.0002,z),(x+.0002,y-.0020,z),(x-.0002,y-.0045,z),(xb+.002,lerp(yb,y,.45),z+dz),(xb,yb+.004,z+dz),(xb-.004,yb,z+dz)])
AR=np.stack([arm(z) for z in zr]); kn=np.r_[0,2,3.2,3.8,4.2,4.45,4.7,5.8,6.8,7.1]; q=PchipInterpolator(kn,AR,axis=1)(np.r_[np.linspace(0,3.2,9),np.linspace(3.2,4.7,9)[1:],np.linspace(4.7,7.1,7)[1:]]); 
# the front leans forward over the cups and rounds off
lean=np.exp(-((zr+.198)/.05)**2)[:,None]; hgt=(q[...,1]-q[...,1].min(1,keepdims=True))/.058; q[...,2]-=0.022*lean*hgt; q[...,1]-=.006*np.exp(-((zr+.198)/.006)**1.0)[:,None]*hgt**2
put('leather.arm',both(face(grid(q),(1.2,1.5,0)))); 
nose=q[0]; put('leather.arm',face(skin([mirror((nose,nose*0,np.zeros((0,3),int)))[0]*1,nose*[0,1,1]-[0,0,.003],nose],6),(0,1,-2)))
end=q[-1]; put('leather.arm',face(skin([end*[-1,1,1],end*[0,1,1]+[0,0,.006],end],6),(0,1,2)))
for d in(-1,1):
    k=9+(3 if d<0 else 7)-1; L=even(q[1:-1,k],160); put('thread.arm',both(stitches(L,np.tile(nrm(A([.55,.8,0]) if d<0 else A([1,.1,0])),(160,1)))))

# ---------------------------------------------------------------- steering wheel, in its own frame: x across, y up its face, height towards the driver
wc=(g_('tip_l')+g_('tip_r'))/2; wb=(g_('v_bl')+g_('v_br'))/2; wv_=wc-wb; wv_[0]=0; wv_=nrm(wv_); wn=np.cross([1.,0,0],wv_)
ww=lambda p,h: wc+p[:,:1]*A([1.,0,0])+p[:,1:2]*wv_+np.reshape(h,(-1,1))*wn
mm=lambda L:[(a/1000,b/1000) for a,b in L]; sym=lambda L: mm(L)+mm([(-a,b) for a,b in L[::-1] if a])
an=np.linspace(0,2*np.pi,180,endpoint=False); c_,s_=np.cos(an),np.sin(an); p_=np.where(s_>0,2.05,2.5); by=np.where(s_>0,.149,.151); rad=(np.abs(c_/.155)**p_+np.abs(s_/by)**p_)**(-1/p_); rim=np.c_[c_*rad,s_*rad]
RP=ww(rim,np.zeros(180)); sec=np.stack([oval(.0160+.0012*np.exp(-((np.abs(a-np.pi/2)-1.15)/.22)**2),.0142,28,2.25) for a in an]); put('rimhide.wheel',tube(RP,sec,up=wn,closed=True))
k0=np.argmin(np.abs(an-1.5*np.pi)); gv=np.linspace(0,2*np.pi,40); cc=RP[k0]; put('channel.wheelseam',tube(cc+np.c_[np.zeros(40),np.zeros(40),np.zeros(40)]+(.01625*np.cos(gv))[:,None]*wv_+(.01445*np.sin(gv))[:,None]*wn,oval(.0007,.0004,6),up=(1,0,0)))
# hub: a shallow dome with the airbag's outline let into it
hub=sg.Polygon(sym([(0,-79),(18,-78.5),(36,-74),(46,-63),(56,-32),(66,6),(71,28),(70,39),(62,43),(40,46.5),(20,48.3),(0,49)])).buffer(-.004).buffer(.004,quad_segs=8)
air=sg.Polygon(sym([(0,-52.5),(24,-51.5),(33,-49),(37,-38),(45,0),(49.5,20),(48,28),(40,30.5),(20,32.4),(0,33)])).buffer(-.006).buffer(.006,quad_segs=8)
dome=lambda p: -.0035-.0085*((p[:,0]/.071)**2)**1.3-.0075*(np.clip(np.abs(p[:,1]+.012)/.066,0,2))**3
hp=lambda p,h: ww(p,dome(p)+h)
put('hub.ring',plate(hub.difference(air.buffer(.0007)),hp,.020,.0016,3,h=.008)); put('hub.pad',plate(air.buffer(-.0004),hp,.005,.0011,3,h=.008)); put('channel.hub',plate(air.buffer(.002),lambda p,h:hp(p,h-.0032),.001,0,1,h=.012))
# button wings, their satin edge, the rollers and the small marks
wing=sg.Polygon(mm([(60,42.5),(80,39.5),(98,34.5),(112,27.5),(121,17),(129.5,3.5),(130,1),(127,-1),(118,-3.6),(100,-8),(78,-12.5),(58,-16)])).buffer(-.0008).buffer(.0008); fw=lambda p:-.0125-.004*np.clip((p[:,0]*0+np.abs(p[:,0])-.09)/.04,0,1)
flipx=lambda P: shapely.affinity.scale(P,-1,1,origin=(0,0))
import shapely.affinity
def wl(P,z=0.,b=0.): return lambda p,h: ww(p,fw(p)+h+z)
for W in(wing,flipx(wing)): put('gloss.wing',plate(W,wl(W),.012,.0010,2,h=.012))
edge=mm([(0,51.2),(30,49.8),(60,45.0),(80,41.7),(99,36.4),(113.6,29),(123,18.2),(131.6,4.2),(132.2,.6),(129,-2.2)]); E_=np.vstack([A(edge)[::-1]*[-1,1],A(edge)[1:]]); E_=even(E_,150)
put('satin.wheel',tube(ww(E_,fw(E_)+.0006+np.exp(-(E_[:,0]/.07)**6)*.0012),oval(.0021,.0042,10,3),up=wn))
# the arch above the hub, from rim to rim
def arch_(o,n=61): x=np.linspace(-.150,.150,n); y=np.interp(np.abs(x),A(edge)[:-1,0],A(edge)[:-1,1]); y=np.where(np.abs(x)>.112,np.interp(np.abs(x),[.112,.150],[.0296,.034]),y); return x,y
x_,y_=arch_(0); base=np.c_[x_,y_]; put('rimhide.arch',face(skin([ww(base+[0,d*1.],np.interp(np.abs(x_),[0,.1,.15],[a,a,b])) for d,a,b in((-.001,-.016,-.012),(.0022,-.0125,-.004),(.006,-.0145,-.0015),(.0095,-.022,-.004),(.0105,-.034,-.010),(.004,-.040,-.014))],3),wc+wv_*.4+wn*.5))
low=sg.Polygon(mm([(131,2),(129,-3),(118,-6),(100,-10.5),(78,-15),(58,-18.5),(58,10),(120,12)])); 
for W in(low,flipx(low)): put('rimhide.under',plate(W,lambda p,h:ww(p,fw(p)-.0035+h),.024,.001,2))
for s in(-1,1): put('rimhide.spoke',plate(sg.box(min(s*.112,s*.150),-.004,max(s*.112,s*.150),.034).buffer(.003),lambda p,h:ww(p,-.018+h),.012,.003,3))
for s in(-1,1):
    c=A([s*.0945,.0115]); q=np.linspace(-.0062,.0062,9); rr_=.0062-.0014*(q/.0062)**4; body_=tube(ww(np.c_[c[0]+q,np.full(9,c[1])],fw(np.full((9,2),c))+.0008),np.stack([np.c_[np.cos(t:=np.linspace(0,2*np.pi,36,endpoint=False)),np.sin(t)]*(r+.00025*np.cos(18*t))[:,None] for r in rr_]),up=wv_); put('bezel.roller',body_); put('channel.roller',plate(sg.box(c[0]-.0076,c[1]-.0088,c[0]+.0076,c[1]+.0088).buffer(.001),lambda p,h:ww(p,fw(p)+.00015+h),.001,0,1))
    for a,b,w_,h_ in((-22,19,2.6,1.2),(-17,-1.2,2.4,2.4),(15,.5,2.4,2.4),(17.5,11.5,7.5,.5)): put('icon.wheel',plate(sg.box(-w_/2000,-h_/2000,w_/2000,h_/2000).buffer(.0003),lambda p,h:ww(p+c+A([s*a,b-6])/1000*A([-1,1])*A([1,1]),fw(p+c)+.00022+h),.0001,0,1))
# lower spoke: an open V with satin edges, a softer grey between
Vo=sg.Polygon(sym([(0,-146),(13,-146),(20.5,-142),(26,-128),(52,-60),(40,-56),(0,-56)])); Vi=sg.Polygon(sym([(0,-122),(6.5,-122),(11,-118.5),(33,-62),(33,-50),(0,-50)])).buffer(-.003).buffer(.003)
fv=lambda p:PchipInterpolator([-.150,-.138,-.122,-.10,-.056],[.0128,.0118,.0045,-.0045,-.0180])(p[:,1]); V_=Vo.difference(Vi)
put('grey.vee',plate(V_.buffer(-.0010),lambda p,h:ww(p,fv(p)-.0009+h),.014,.0014,3,h=.009))
ed=even(A(mm([(-51.5,-61),(-26.4,-127),(-21,-141.2),(-13,-145.6),(0,-146.2),(13,-145.6),(21,-141.2),(26.4,-127),(51.5,-61)])),90); put('satin.vee',tube(ww(ed,fv(ed)-.0008),oval(.0014,.0050,10,3),up=wn))
# column shroud and the indicator stalk behind the wheel
cl=np.linspace(0,1,9); col=wc[None]-wn*(.030+cl[:,None]*.27)-A([0,1,0])*cl[:,None]*.012; put('dashlow.column',tube(col,np.stack([oval(lerp(.040,.075,ease(t)),lerp(.040,.058,ease(t)),32,2.8) for t in cl]),up=(0,1,0)))
sk=even(A([(-.052,.006,-.066),(-.085,.012,-.064),(-.115,.018,-.060),(-.150,.026,-.054),(-.178,.031,-.050)]),24); r_=np.interp(np.linspace(0,1,24),[0,.3,.75,.97,1],[1,.85,1.,.92,.5]); put('grey.stalk',tube(ww(sk[:,:2],sk[:,2]),np.stack([oval(.0098*k*(1.15 if j>9 else .9),.0052*k,20,2.6) for j,k in enumerate(r_)]),up=wn))
WHEEL=dict(center=wc.tolist(),up=wv_.tolist(),normal=wn.tolist(),radius=.155)

# ---------------------------------------------------------------- front door, right side; the left is its mirror
from scipy.interpolate import RBFInterpolator
def near(z0,z1,y,x,n=6): return np.c_[np.full(n,x),np.full(n,y),np.linspace(z0,z1,n)]
st=Z['strip']; dst=st[(st[:,2]>-.752)&(st[:,0]>.6)&(st[:,2]<-.33)]; dst=np.vstack([dst,[(.7490,1.0320,-.25),(.7500,1.0285,-.05),(.7500,1.0270,.15),(.7500,1.0265,.300)]]); dst=even(dst,120)
fb_=Z['fabric']; fb_=fb_[fb_[:,2]<-.42]; fb_=np.vstack([fb_,[(.756,.972,-.35),(.759,.980,-.20),(.760,.987,.0),(.760,.993,.300)]])
ba_=Z['base']; ba_=ba_[ba_[:,2]<-.55]; ba_=np.vstack([ba_,[(.766,.784,-.50),(.766,.787,-.42)]])
pk=Z['pocket']; KN=np.vstack([dst[::12]+[.004,-.010,0],fb_[::16],Z['front'][::12],ba_[::14],Z['mesh'][::20],pk[::22],near(-.60,.33,.62,.752),near(-.60,.33,.50,.765),near(-.74,.33,.38,.80),near(-.3,.33,.86,.764),near(-.3,.33,.72,.752)])
fX=RBFInterpolator(KN[:,[2,1]],KN[:,0],smoothing=2e-4,kernel='thin_plate_spline',degree=1)
dp=lambda p,h: np.c_[fX(p)-np.reshape(h,-1),p[:,1],p[:,0]]
zy=lambda L: A(L)[:,[2,1]]
ZR=.300; stl=zy(dst)-[0,.0105]; fl=zy(fb_); fr=zy(Z['front']); bl=zy(ba_); ml=zy(Z['mesh']); ml=ml[ml[:,0]<-.500]; ml=np.vstack([ml,[np.r_[-.485,np.interp(-.485,fl[:,0],fl[:,1])]]])
below=lambda L,lo=-1.: sg.Polygon(np.vstack([L,[(L[-1,0],lo),(L[0,0],lo)]])).buffer(0)
fl_=np.vstack([[(-.80,fl[0,1]-.012)],fl,[(ZR,fl[-1,1])]]); st__=np.vstack([[(-.80,stl[0,1]+.002)],stl]); up_=below(st__).difference(below(fl_)); ml_=np.vstack([[(-.80,ml[0,1]+.004)],ml])
meshp=up_.intersection(below(np.vstack([ml_,[(ml[-1,0]+.0005,.5)]]))); fabp=up_.difference(meshp).intersection(sg.box(-.80,.5,ZR,2))
white=sg.Polygon(np.vstack([fr[::-1],[p for p in fl if p[0]>fr[0,0]+.004],[(ZR,fl[-1,1]),(ZR,.80),(-.20,.795)],bl[::-1]])).buffer(0)
G2=.0008
def panelize(n,poly,r=.0018,h=.022,lift=0.,thick=.010):
    for q in (poly.geoms if hasattr(poly,'geoms') else [poly]):
        q=q.buffer(-G2-.0004).buffer(.0004)
        for t in (q.geoms if hasattr(q,'geoms') else [q]):
            if t.area>2e-4: put(n,both(face(plate(t,lambda p,k:dp(p,k+lift),thick,r,2,h=h),(0,.9,-.2))))
panelize('fabric.door',fabp,.0022); panelize('mesh.door',meshp,.001,lift=-.0015); panelize('white.door',white,.0022)
# lower card with its bin
pko=np.vstack([zy(pk),[(-.45,.575),(-.30,.565),(.02,.565),(.06,.60),(.07,.68),(.05,.745),(.0,.757),(-.35,.757)]]); pko=sg.Polygon(pko).buffer(-.006).buffer(.006); lowc=sg.Polygon([(-.80,.95),(-.80,.40),(ZR,.40),(ZR,.80),(-.2,.795),(-.2,1.0),(-.70,1.0)]).buffer(0).difference(white.buffer(.0002)).difference(up_).difference(sg.box(-1,.9,-.70,2)); 
pr=A(pko.exterior.coords)[:-1]; panelize('dashlow.door',lowc.difference(pko),.0022,h=.03)
lp=A(pko.exterior.interpolate(0).coords) if False else np.stack([A(pko.exterior.interpolate(t,normalized=True).coords[0]) for t in np.linspace(0,1,96,endpoint=False)])
cz=A(pko.centroid.coords[0]); Q=np.stack([dp(lerp(lp,cz,k),np.full(96,d)) for k,d in((0,.0),(.004,-.0035),(.012,-.012),(.03,-.045))],1); Q=np.concatenate([Q,Q[:1]]); m=grid(Q); m=m if ((A([.70,cz[1],cz[0]])-m[0])*m[1]).sum()>0 else (m[0],-m[1],m[2][:,::-1]); put('liner.bin',both(m)); put('liner.bin',both(face(plate(pko.buffer(-.003),lambda p,h:dp(p,h-.045),.001,0,1,h=.03),(0,.7,-.2))))
# light and soft cap above it
o_=lambda x,y: dst+A([x,y,0]); 
put('channel.door',both(face(skin([o_(.004,-.0100),o_(.0035,-.0040),o_(.006,-.0032),o_(.006,.0032),o_(.0020,.0040),o_(-.001,.0060)],1),(0,1.1,-.2)))); put('strip.door',both(face(skin([o_(.0062,-.0024),o_(.0032,-.0016),o_(.0032,.0016),o_(.0062,.0024)],1),(0,1.1,-.2))))
bz=[-.80,-.64,-.426,-.244,-.028,.19,.30]; gy_=np.interp(dst[:,2],bz,[1.055,1.055,1.063,1.078,1.095,1.107,1.110]); gx_=np.interp(dst[:,2],bz,[.812,.812,.815,.820,.821,.817,.814]); cap=[o_(-.001,.0060),o_(-.0035,.0110),o_(-.002,.0165),o_(.006,.0215),np.c_[lerp(dst[:,0],gx_,.45),lerp(dst[:,1]+.0215,gy_+.007,.62),dst[:,2]],np.c_[gx_-.004,gy_+.006,dst[:,2]],np.c_[gx_+.002,gy_-.010,dst[:,2]]]
put('dash.doorcap',both(face(skin(cap,[2,2,3,5,5,2]),(0,3,-.2))))
for i,g in((0,-1),(-1,1)):
    e=np.stack([c[i] for c in cap]); put('dash.doorcap',both(face(skin([e,lerp(e,A([.80,1.02,e[0,2]]),.9)],1),(.5,1.05,g*9))))

# ---------------------------------------------------------------- pull handle flowing into the armrest
sq=Z['seam']; sq=sq[(sq[:,2]<-.30)]; hp_=np.vstack([[(.752,.9535,-.531)],[(.728,.947,-.524)],sq[sq[:,0]<.722][::16],[(.6885,.816,-.27),(.689,.8155,-.22)]]); hp_=even(hp_,70); tq=np.linspace(0,1,70)
wd=np.interp(tq,[0,.1,.3,.7,1],[.022,.026,.0275,.029,.024]); dpth=np.interp(tq,[0,.12,.5,1],[.011,.0150,.0175,.016]); HP=hp_+A([1,0,0])*(dpth*.92)[:,None]
put('leather.handle',both(tube(HP,np.stack([oval(a,b,26,2.5) for a,b in zip(wd,dpth)]),up=(1,0,0))))
t_,s__,u__=frames(HP,(1,0,0))
for d in(-.0032,.0032): L=HP+s__*d-u__*(dpth*.985)[:,None]*np.sign((u__@A([1,0,0])).mean()); put('thread.handle',both(stitches(L[6:-12],np.tile([-1.,0,0],(len(L)-18,1)))))
under=lambda z:np.interp(z,[-.42,-.385,-.35,-.31,-.27,-.1,.3],[.806,.782,.762,.748,.742,.742,.745]); stp=lambda z:np.interp(z,[-.42,-.40,-.336,-.27,.3],[.866,.856,.822,.8160,.8175]); sx=lambda z:np.interp(z,[-.42,-.27,0,.3],[.6895,.6885,.692,.700])
zz=np.linspace(-.395,.300,60); 
def rest(z):
    y,x,u=stp(z),sx(z),under(z); k=np.clip((z+.395)/.05,0,1); return A([(.772,y+.0085*k,z),(.745,y+.0085*k,z),(x+.022,y+.0070*k,z),(x+.008,y+.0040*k,z),(x+.0012,y+.0003,z),(x+.0006,y-.0020,z),(x,y-.0042,z),(x-.0015,lerp(u,y,.62),z),(x+.003,lerp(u,y,.28),z),(x+.017,u+.006,z),(x+.034,u,z),(.772,u-.002,z)])
RS=np.stack([rest(z) for z in zz]); kn=np.r_[0,1,2,2.6,3.0,3.2,3.4,4.4,5.4,6.2,6.8,7.6]; q=PchipInterpolator(kn,RS,axis=1)(np.r_[0,1,np.linspace(1,3.4,11)[1:],np.linspace(3.4,6.8,10)[1:],7.6]); put('leather.rest',both(face(grid(q),(.3,1.2,0))))
for k,d in((2.93,A([-.4,.9,0])),(3.50,A([-1,.05,0]))): L=np.stack([PchipInterpolator(kn,rest(z))(k) for z in np.linspace(-.27,.295,120)]); put('thread.rest',both(stitches(L,np.tile(nrm(d),(120,1)))))
# window switches: four on the driver's door, one on the other
tp=lambda p,h: np.c_[.7435+p[:,0]*0+p[:,1],stp(p[:,0])+.0085+np.reshape(h,-1),p[:,0]]
pod=rr(.215,.052,.012); pod=shapely.affinity.translate(pod,-.205,0); pm=face(plate(pod,lambda p,h:tp(p,h+.0022),.004,.0015,3),(.74,3,-.2)); put('gloss.pod',both(pm))
def key(z,x): return face(plate(shapely.affinity.translate(rr(.030,.0185,.004),z,x),lambda p,h:tp(p,h+.0062+.0035*np.clip((z-p[:,0])/.014,-1,1)**2*np.sign(z-p[:,0])),.004,.0014,3,h=.006),(.74,3,-.2))
for z,x in((-.262,-.0115),(-.262,.0115),(-.222,-.0115),(-.222,.0115)): put('bezel.keys',mirror(key(z,x)))
put('bezel.keys',key(-.262,0)); put('bezel.keys',mirror(face(plate(shapely.affinity.translate(rr(.024,.014,.004),-.160,0),lambda p,h:tp(p,h+.0045),.003,.001,2),(-.74,3,-.2)) if False else face(plate(shapely.affinity.translate(rr(.024,.014,.004),-.160,0),lambda p,h:tp(p,h+.0045),.003,.001,2),(.74,3,-.2))))
# the button that opens the door, on the inner face of the handle's top
b0=HP[9]; bt,bs,bu=t_[9],s__[9],u__[9]; bs=bs*np.sign(bs[2]) ; bn=nrm(A([-1.,0,0])*.75+bs*.65); bt=nrm(bt-bn*(bt@bn)); bw=np.cross(bn,bt); put('gloss.opener',both(face(plate(rr(.040,.020,.006),lambda p,h:b0+bn*(.0202)+p[:,:1]*bt+p[:,1:2]*bw+np.reshape(h,(-1,1))*bn,.006,.0015,3),b0+bn))) ; put('icon.opener',both(face(plate(rr(.010,.006,.001).difference(rr(.0085,.0045,.0005)),lambda p,h:b0+bn*(.0204)+p[:,:1]*bt+p[:,1:2]*bw+np.reshape(h,(-1,1))*bn,.0001,0,1),b0+bn)))
# sail inside the mirror
sa=sg.Polygon([(-.820,1.045),(-.634,1.047),(-.634,1.090),(-.662,1.112),(-.738,1.146)]).buffer(-.004).buffer(.004); put('mesh.sail',both(face(plate(sa,lambda p,h:np.c_[.775-(p[:,1]-1.05)*.12+np.reshape(h,-1),p[:,1],p[:,0]],.012,.003,3),(0,1.1,-.4))))
# ---------------------------------------------------------------- pillars, headliner, header
loop=C_ if False else None
def edgeof(k):
    v,f=G[k+'_v'],G[k+'_f']; e=Counter(tuple(sorted((int(a),int(b)))) for t in f for a,b in((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); i=sorted({j for q,c in e.items() if c==1 for j in q}); v=v[i]; return np.abs(v)*[1,1,0]+v*[0,0,1]
RV=edgeof('glass.ws0');  side=RV[(RV[:,0]>.60)&(RV[:,1]>1.105)&(RV[:,1]<1.4895)]; side=side[np.argsort(side[:,1])]; side=even(np.vstack([side[::10],side[-1:]]),60)
GV=edgeof('glass.gfront0'); gtop=GV[(GV[:,1]>1.06)&((GV[:,2]<-.638)|((GV[:,2]<-.55)&(GV[:,1]>1.12))|(GV[:,1]>1.2+.3*np.clip((GV[:,2]+.45)/.4,0,1)))&(GV[:,2]<.36)]; gtop=gtop[~((gtop[:,2]>.27)&(gtop[:,1]<1.495))]; gtop=gtop[np.argsort(gtop[:,2])]; gtop=gtop[(gtop[:,1]>1.0+.0)]; gtop=even(np.vstack([gtop[::12],gtop[-1:]]),90)
def pick(C,y): i=np.argsort(C[:,1]); return np.stack([np.interp(y,C[i,1],C[i,k]) for k in range(3)],1)
gp=gtop[gtop[:,2]<-.10]; yy=np.linspace(0,1,40); Wp=pick(side,lerp(1.108,1.4885,yy)); Gp=pick(gp,lerp(1.066,1.437,yy)); d_=nrm(Gp-Wp); inn_=nrm(np.cross(np.gradient(Wp,axis=0),d_)); inn_*=np.sign((inn_@A([-1,0,1.])).mean())
hb=lambda t,h: lerp(Wp,Gp,t)+inn_*h
put('cloth.apillar',both(face(skin([Wp+inn_*.002,hb(.04,.012),hb(.25,.030),hb(.5,.037),hb(.78,.030),hb(.97,.013),Gp+inn_*.004+d_*.0025],[2,4,5,5,4,2]),(0,1.25,0))))
RG=np.vstack([G['glass.roof0_v'],G['glass.roof1_v']]); roofy=RBFInterpolator(RG[::9][:,[0,2]],RG[::9][:,1],neighbors=24,smoothing=1e-5)
gt2=gtop[gtop[:,2]>=-.12]; hdr=RV[(RV[:,1]>1.488)&(RV[:,2]>-.285)]; hdr=hdr[np.argsort(hdr[:,0])]; hdr=np.vstack([hdr[::8],hdr[-1:]])
RR=edgeof('tint.grear0'); rtop=RR[(RR[:,1]>1.42)&(RR[:,2]>.52)&(RR[:,0]<.682)]; rtop=rtop[np.argsort(rtop[:,2])][::10]; QV=edgeof('tint.gquart0'); qtop=QV[(QV[:,0]<.6465)&(QV[:,2]>1.24)&(QV[:,2]<1.40)]; qtop=qtop[np.argsort(qtop[:,2])][::8]
O_=even(np.vstack([[(0,1.5275,-.261)],hdr[1:],[(.645,1.482,-.262),(.690,1.462,-.19)],gt2[::6]+[-.004,-.002,0],rtop+[-.004,0,0],qtop+[-.004,0,0],[(.60,1.425,1.36),(.49,1.459,1.383),(.36,1.472,1.383),(.2,1.481,1.38),(0,1.484,1.378)]]),150)
I_=A([(0,-.055),(.30,-.052),(.43,-.045),(.490,.0),(.500,.12),(.500,.45),(.494,.80),(.482,1.08),(.455,1.165),(.38,1.20),(.2,1.208),(0,1.21)]); 
# pair the opening with the outer line by direction from the roof's middle
Id=even(np.c_[I_,np.zeros(len(I_))],400)[:,:2]; an_=lambda P,x,z:np.arctan2(P[:,x],-(P[:,z]-.5)); ao=an_(O_,0,2); ai=an_(np.c_[Id[:,0],Id[:,0],Id[:,1]],0,2); Ii=np.stack([np.interp(ao,ai,Id[:,k]) for k in(0,1)],1); IY=roofy(Ii)-.010; I3=np.c_[Ii[:,0],IY,Ii[:,1]]
lowy=lambda t,d: np.c_[lerp(O_,I3,t)[:,0],np.minimum(lerp(O_[:,1],I3[:,1],t)-d,9),lerp(O_,I3,t)[:,2]]
put('cloth.liner',both(face(skin([O_,lowy(.05,.011),lowy(.22,.024),lowy(.5,.030),lowy(.80,.030),lowy(.95,.026),lowy(1.0,.016),I3],[2,4,5,5,4,3,3]),(0,1.0,.4))))
# a dark lining from the headliner's edge out under the windscreen's black band, so no light shows past the corner
fw_=np.clip((-.12-O_[:,2])/.10,0,1)[:,None]; on_=nrm(np.c_[O_[:,0]*.9,0*ao,(O_[:,2]-.5)]); fl=lambda q,d:O_+on_*q*(.25+.75*fw_)*[1,0,1]-[0,d,0]-np.c_[0*ao,q*.42*fw_[:,0],0*ao]
# it starts above the headliner, so the two cross in one clean line, and hangs clear of the gap walls behind it
hang=lambda q,d:fl(q,0)-np.outer(d*(.35+.65*fw_[:,0]),[0,1,0]); put('channel.header',both(face(skin([lowy(.05,.004),lowy(.03,.011),hang(.0,.0165),hang(.022,.0195),hang(.05,.0195),hang(.088,.028)],2),(0,1.0,.4))))
# visors, the lamp panel between them and grab handles
hl=lambda x,z,d=.0: np.stack([x,1.4955+.030*(1-(np.abs(x)/.62)**2.2)-.055*np.clip(np.abs(x)-.45,0,1)+np.clip(z+.262,0,1)*.075-d,z],1)
vis=sg.Polygon([(.118,-.248),(.40,-.250),(.525,-.240),(.560,-.205),(.555,-.125),(.52,-.095),(.150,-.092),(.118,-.115)]).buffer(-.014).buffer(.014,quad_segs=8)
put('cloth.visor',both(face(plate(vis,lambda p,h:hl(p[:,0],p[:,1],.021+np.reshape(h,-1)),.014,.006,4,h=.03),(0,.9,-.1)))); 
clip=sg.box(.222,-.262,.262,-.246).buffer(.002); put('cloth.clip',both(face(plate(clip,lambda p,h:hl(p[:,0],p[:,1],.020+np.reshape(h,-1)),.012,.003,3),(0,.9,-.1))))
pnl=rr(.205,.040,.018); put('hub.lamp',face(plate(shapely.affinity.translate(pnl,0,-.170),lambda p,h:hl(p[:,0],p[:,1],.024+np.reshape(h,-1)),.012,.004,3,h=.02),(0,.9,-.1)))
for s in(-1,1): put('lens.lamp',face(plate(sg.Point(s*.074,-.170).buffer(.0125,quad_segs=8),lambda p,h:hl(p[:,0],p[:,1],.0258+np.reshape(h,-1)),.003,.002,3),(0,.9,-.1)))
tri=sg.Polygon([(-.0085,-.176),(.0085,-.176),(0,-.1615)]); put('red.hazard',face(plate(tri.difference(tri.buffer(-.0022,join_style=2)),lambda p,h:hl(p[:,0],p[:,1],.0246+np.reshape(h,-1)),.001,0,1),(0,.9,-.1)))
# mirror with its camera housing
mc=A([-.002,1.358,-.392]); mt=.10; mf=nrm(A([-.10,-.035,1.])); mu=nrm(A([1.,0,0])-mf*mf[0]); mv_=np.cross(mf,mu); mpoly=sg.Polygon([(-.098,-.026),(.098,-.026),(.107,.030),(-.107,.030)]).buffer(-.012).buffer(.012,quad_segs=8); mp=lambda p,h: mc+p[:,:1]*mu+p[:,1:2]*mv_+np.reshape(h,(-1,1))*mf
put('mirror.centre',plate(mpoly.buffer(-.0022),lambda p,h:mp(p,h),.002,.0004,1)); put('bezel.mirror',plate(mpoly,lambda p,h:mp(p,h-.0006),.004,.0015,3)); put('bezel.mirror',tube(np.stack([mc-mf*d for d in(.0042,.012,.022,.030,.034)]),np.stack([A([(x*k,y*k) for x,y in [mpoly.exterior.interpolate(t,normalized=True).coords[0] for t in np.linspace(0,1,48,endpoint=False)]]) for k in(1.,.985,.90,.72,.45)]),up=mv_))
MIRROR=dict(center=(mc+mf*.0005).tolist(),span=[.209,.0535],right=mu.tolist(),up=mv_.tolist(),face=mf.tolist())
hs=[]
for y,z,w0,w1,d in((1.512,-.300,.103,.1,.004),(1.496,-.348,.100,.092,.006),(1.480,-.352,.098,.090,.052),(1.452,-.376,.086,.080,.070),(1.424,-.392,.076,.070,.074),(1.404,-.404,.072,.060,.060)): hs.append((y,z,w0,d))
def ring_(y,z,w,d): a=oval(w,d/2,40,4); return np.c_[a[:,0],y-a[:,1]*1.15*(1),z-d/2-.0+a[:,1]]
Q=np.stack([ring_(*h) for h in hs]); put('hub.housing',face(grid(Q,closed=True),(0,1.44,-.40)) if False else (lambda m:(m if ((m[0]-A([0,1.44,-.41]))*m[1]).sum()>0 else (m[0],-m[1],m[2][:,::-1])))(grid(Q,closed=True)))
if __name__=='__main__':
    np.savez_compressed('cab.npz',doorstrip=Z['strip'],**{f'{n}_{k}':a for n,m in OUT.items() for k,a in zip('vnf',m)}); print(sum(len(m[2]) for m in OUT.values()),'triangles',{n:len(m[2]) for n,m in OUT.items()})
    json.dump(dict(screen=SCREEN,wheel=WHEEL,mirror=MIRROR),open('cabspec.json','w'))
