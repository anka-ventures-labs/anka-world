"""The outside: panels cut from the measured sheets along measured lines, glass, lamps, trim, wheels. Writes WORK/body.pkl and body.json."""
from kit import *
import pickle
import shapely, shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from shapely.ops import unary_union
from shapely import affinity
from flatmap import *
from vehicles import wheels
from vehicles.shapes import ease,even,face,grid,join,lerp,nrm,oval,skin,arc
H=Heap(); folds()
B,HD,WS,RF,SG=[Skin(SK[n]) for n in('band','bonnet','screen','roof','side')]
UB,VB=B.F.pu[-1],B.F.pv[-1]
def cut(s,part,fin,poly,mirror=True,dark='black',**k):
    w=[]
    for p in getattr(poly,'geoms',[poly]):
        if p.area>3e-5:
            v,n,f=panels.cut(s.S,s.F,p,walls=w,**k); mid=np.abs(v[:,0])<1e-3; n=n.copy(); n[mid,0]=0; H.put(part,fin,(v,nrm(n),f),mirror=mirror)
    for m in w: H.put(part,dark,m,mirror=mirror)
def back(s,part,poly,inset=.02,grow=.004,fin='black'):
    for p in getattr(poly,'geoms',[poly]):
        if p.area>3e-4: H.put(part,fin,panels.cut(s.S,s.F,p.buffer(grow).intersection(sg.box(0,0,s.F.pu[-1],s.F.pv[-1])),gap=0,inset=inset,cell=.022,step=.02,radius=.001,depth=.002))
f3=lambda s,p:s.on(A([p,A(p,float)+[1e-4,0,0]]))[0]
clean=lambda q,lo=.004:q[q[:,0]>lo]
poly=lambda q:panels.big(sg.Polygon(q).buffer(0))
loop=lambda q,sh=30:poly(panels.curve(q,sh,closed=True))
line=lambda q,sh=40:panels.curve(q,sh)
CAP=dict(gap=.0040,cell=.010); SIDE=dict(CAP,along=(FOLD['shoulder'],FOLD['handle line']))  # finer than the folds: a fold narrower than the triangles on it comes out ragged
# ------------------------------------------------------------------ lines on the wall
tip=f3(B,X3['sl_l']*[-1,1,1]); tail=f3(B,X3['tl_l']*[-1,1,1])
sb=clean(B.tr('stripB','far',40)); sb=np.vstack([[0,sb[0,1]-.001],sb,tip])
st=B.on(L3['stripT'][L3['stripT'][:,0]>.12]); st=st[np.argsort(st[:,0])]; st[:,1]=np.polyval(np.polyfit(st[:,0],st[:,1],4),st[:,0]); st=np.vstack([[0,st[0,1]-.004],[.06,st[0,1]-.004],st])
seamF=np.vstack([tip,B.tr('seamF','g5',10)[1:]])
bon=B.on(L3['bonnet']); bon=bon[np.argsort(bon[:,0])]
archF=B.tr('archF','g7',50); archR=B.tr('archR','g7',50)
chin=B.tr('chinT','far',12); intake=clean(B.tr('intake','far',40)); intake=np.vstack([[0,intake[0,1]],intake])
doorF,doorB,doorR=[B.tr(n,'g7',30) for n in('doorF','doorB','doorR')]
clad=B.tr('clad','g7',40)
belt=B.on(np.vstack([[(.826,1.087,-.905),(.832,1.100,-.70),(.834,1.117,-.45)],L3['belt'][np.argsort(L3['belt'][:,2])]]))
quarter=B.on(L3['quarter'][np.argsort(L3['quarter'][:,2])]); hatchS=B.tr('hatchS','g8',30)
V9=lambda q,s=.7,o=(900,780):[(o[0]+x/s,o[1]+y/s) for x,y in q]
rglass=B.tr('rglass','g9',40); rglass=rglass[:int(np.argmax(rglass[:,0]>UB-.006)) or len(rglass)]; rglass=np.vstack([rglass,[UB,rglass[-1,1]]])
j=hatchS[-1]
sRT=np.vstack([tail,B.tr('stripRT','g8',14)[2:]]); 
sRU=B.lay('g9',V9([(252,430),(420,433),(600,435),(776,436)])); sRU=np.vstack([sRU,[UB,sRU[-1,1]]])
sRB=np.vstack([tail,B.tr('stripRB','g8',14)]); sRC=clean(B.tr('stripRC','g9',40)); sRC=sRC[sRC[:,0]<UB-.004]; sRC=np.vstack([sRC,[UB,sRC[-1,1]]])
seamR=np.vstack([tail,B.tr('seamR','g7',10)[1:]]); hatchL=B.tr('hatchL','g9',16)
panelT=B.tr('panelT','g9',40); panelT=panelT[panelT[:,0]<UB-.004]; panelT=np.vstack([panelT,[UB,panelT[-1,1]]]); tri=B.tr('tri','g9',12)
corner=B.lay('g8',V9([(446,927),(470,950),(500,962),(540,968),(610,966)],.8,(880,850)))
clampO=B.lay('g9',V9([(108,478),(118,475),(150,485),(170,510),(178,545),(172,590),(155,650),(125,720),(95,775),(85,787),(87,740),(94,650),(102,560),(107,500)]))
flap=B.tr('flap','g7',44)[2:-2]; lampO=B.tr('lampO','far',60)
box=[A([(0,0),(UB,0)]),A([(UB,0),(UB,VB)]),A([(UB,VB),(0,VB)]),A([(0,VB),(0,0)])]
E3=.02
LN=[*box,line(sb),line(st),seamF,ext(archF,.02,.012),ext(archR,.02,.02),ext(np.vstack([intake[-1],chin]),.02,.03),line(intake),ext(bon,.0,.05),ext(doorF,.05,.03),ext(doorB,.05,.03),ext(doorR,.0,.02),ext(clad,.03,.03),ext(belt,.03,.0),np.vstack([belt[-1:],quarter]),ext(np.vstack([quarter[-1:],hatchS]),0,.03),ext(rglass,.03,0),sRT,np.vstack([sRT[-1:],sRU]),sRB,np.vstack([sRB[-1:],sRC]),ext(seamR,.0,.02),ext(hatchL,.02,.0),np.vstack([hatchL[-1:],panelT]),np.vstack([hatchL[-1:],tri[::-1]]),np.vstack([archR[-1:],corner,tri[:1]]),np.vstack([tip,bon[:1]]),np.vstack([st[-1:],bon[:1]]),A([bon[-1],bon[-1]+[.2,.0]])]
FACES=panels.faces(LN)
def pick(*p): return panels.face(FACES,*[f3(B,q) if len(q)==3 else q for q in p])
USED=[]
def between(x,lo,hi,t=.5):
    "the face that lies between two lines at one place along the car, wherever the sheet put them"
    y=lambda l:l if np.isscalar(l) else float(np.interp(x,l[np.argsort(l[:,0]),0],l[np.argsort(l[:,0]),1])); f=panels.face(FACES,(x,y(lo)*(1-t)+y(hi)*t)); assert not any(f.equals(u) for u in USED),'one face cut twice'; USED.append(f); return f
def draw(path='c/faces.png'):
    import cv2
    s=600; im=np.full((int(VB*s)+40,int(UB*s)+40,3),255,np.uint8); r=np.random.default_rng(3); z=lambda q:np.int32(np.c_[A(q)[:,0]*s+20,im.shape[0]-20-A(q)[:,1]*s])
    for f in FACES: cv2.fillPoly(im,[z(f.exterior.coords)],r.integers(130,250,3).tolist())
    for l in LN: cv2.polylines(im,[z(l)],False,(0,0,0),1)
    for l in (lampO,clampO,flap): cv2.polylines(im,[z(l)],True,(0,0,255),1)
    cv2.imwrite(path,im)
if 'faces' in sys.argv: draw(); sys.exit()

# ------------------------------------------------------------------ painted wall
R=lambda x,y,z:(x,y,z)
Pf=pick(R(.45,.68,-2.17)); Pf2=[f for f in FACES if f.contains(sg.Point(.9*tip))] 
opening=loop(lampO,28)
cut(B,'body','paint',Pf.difference(opening),**SIDE); back(B,'body',Pf.difference(opening.buffer(-.004)))
fl=loop(flap,60)
fend=pick(R(.905,.80,-.98)); cut(B,'body','paint',fend.difference(fl),**SIDE); cut(B,'body','paint',fl,gap=.0030); back(B,'body',fend.intersection(sg.box(0,0,UB,VB-.022)),grow=0)
xf=float(bon[len(bon)//2,0]); flank=between(xf,bon,VB,.6); print('flank',round(flank.area,4)); cut(B,'body','paint',flank,**SIDE); back(B,'body',flank.buffer(-.004),grow=0)
def handle(v,o,q): return loop(B.lay(v,[(o[0]+x,o[1]+y) for x,y in q]),25).buffer(.0005)
hF=handle('g7',(1600,980),[(222,545),(235,522),(345,517),(375,502),(396,502),(410,522),(400,539),(300,542)])
hR=handle('g7',(2500,980),[(180,512),(192,490),(305,485),(335,468),(355,470),(375,490),(362,508),(270,511)])
dF=pick(R(.905,.8,-.3)); dR=pick(R(.905,.8,.7))
for part,d,h in(('door-fr',dF,hF),('body',dR,hR)):
    cut(B,part,'paint',d.difference(h),**SIDE); cut(B,part,'paint',h,gap=.0030,inset=.0005); back(B,part,d)
quart=pick(R(.80,1.12,1.70)); cut(B,'body','paint',quart,**SIDE); back(B,'body',quart)
corn=pick(R(.70,.95,2.09)); lampC=loop(clampO,50); cut(B,'body','paint',corn.difference(lampC),**SIDE); back(B,'body',corn.difference(lampC.buffer(-.004)))
gate=between(UB-.35,panelT,sRC); cut(B,'body','paint',gate,**SIDE); back(B,'body',gate)
deck=between(UB-.35,sRU,VB,.45); cut(B,'body','paint',deck,**SIDE); back(B,'body',deck)
# ------------------------------------------------------------------ light bars
nose=between(.25,sb,st); 
cut(B,'body','black',nose,gap=.002,inset=.004,depth=.02)
Vf=lambda q:[(1000+x/1.1,1450+y/1.1) for x,y in q]
drl=B.lay("far'",resamp(A(Vf([(110,412),(300,450),(600,502),(900,540),(1050,553),(1110,575),(1160,620),(1225,735)])),12)); drb=B.lay("far'",resamp(A(Vf([(1204,734),(1130,655),(1090,615),(1040,592),(900,574),(600,527),(300,466),(118,424)])),12))
band_=poly(np.vstack([drl,drb])); cut(B,'body','drl',band_,gap=0,inset=.0015,radius=.002,depth=.004)
cut(B,'body','black',between(UB-.35,sRC,sRU),gap=.002,inset=.003,depth=.015)
bar=B.lay('g9',V9([(262,449),(420,455),(600,460),(640,463),(680,480),(705,510),(738,555),(735,562),(725,560),(690,520),(660,490),(630,476),(590,472),(420,469),(262,463)]))
cut(B,'body','tail',poly(bar),gap=0,inset=.0,radius=.002,depth=.004)
seg=B.lay('g9',V9([(97,437),(150,443),(232,449),(232,459),(150,456),(97,448)])); cut(B,'body','tail',poly(seg),gap=0,inset=.0,radius=.002,depth=.004)
# side of the rear bar, seen in g8
s8=B.lay('g8',[(1400+x/.85,850+y/.85) for x,y in[(70,503),(120,520),(170,530),(170,541),(120,535),(75,517)]]); cut(B,'body','tail',poly(s8),gap=0,inset=.0,radius=.002,depth=.004)
# ------------------------------------------------------------------ front lamps
bowl=lambda deep,edge=.02:(lambda q,g=opening:deep*ease(np.clip(shapely.distance(shapely.points(q),g.boundary)/edge,0,1))+.004)
low=B.lay('far',[(900+x/.6,850+y/.6) for x,y in[(1235,834),(1430,777),(1440,777),(1440,990),(1200,990),(1200,834)]]); lowP=poly(low)
upP=opening.difference(lowP); loP=opening.intersection(lowP)
cut(B,'body','black',upP,gap=.001,inset=lambda q:.045*ease(np.clip(shapely.distance(shapely.points(q),upP.boundary)/.03,0,1))+.006,cell=.005,step=.004)
cut(B,'body','black',loP,gap=.001,inset=lambda q:.030*ease(np.clip(shapely.distance(shapely.points(q),loP.boundary)/.035,0,1))+.004,cell=.005,step=.004)
cut(B,'body','lens',upP,gap=.002,inset=.002,radius=.002,depth=.004)
G=lambda q:B.lay("far'",resamp(A(Vf(q)),10))
guide=poly(np.vstack([G([(112,536),(200,578),(300,622),(400,662),(440,686),(466,713),(468,745),(452,782),(418,842)]),G([(400,835),(434,775),(449,745),(446,722),(428,703),(390,683),(300,644),(200,600),(118,560)])]))
cut(B,'body','drl',guide,gap=0,inset=.010,radius=.003,depth=.012)
pc=np.array(poly(G([(190,640),(320,635),(330,700),(312,748),(196,744),(182,690)])).centroid.coords)[0]
pq=B.at(pc,-.030)[0]; n_=nrm(A([.18,.02,-1.])); xa=nrm(np.cross([0,1,0],-n_)); ya=np.cross(-n_,xa)
def lampbox(q,h): return pq+q[:,:1]*(-xa)+q[:,1:2]*ya*1.+np.reshape(h,(-1,1))*n_
rr=lambda a,b,r:sg.box(-a+r,-b+r,a-r,b-r).buffer(r,quad_segs=8)
H.put('body','chrome',plate(rr(.053,.038,.026).difference(rr(.044,.030,.022)),lambda p,h:lampbox(p,h+.012),.030,.002,2))
H.put('body','beam',plate(rr(.044,.030,.022),lambda p,h:lampbox(p,h+.004-1.2*(p**2).sum(1)),.004,.001,1,h=.008))
# clear lamps of the tail: two bent light guides and two reversing fields behind one smoked cover
cut(B,'body','black',lampC,gap=.001,inset=lambda q:.004+.026*ease(np.clip(shapely.distance(shapely.points(q),lampC.boundary)/.02,0,1)),cell=.008)
cut(B,'body','smoke',lampC,gap=.002,inset=.002,radius=.002,depth=.004)
L9=lambda q:B.lay('g9',resamp(A([(1000+x/2.2,1440+y/2.2) for x,y in q]),6))
pathA=[(186,75),(215,85),(255,120),(285,160),(303,205),(308,265),(298,330),(270,410),(230,510),(180,620),(135,720),(105,850)]; pathB=[(190,130),(215,150),(238,185),(250,230),(252,280),(240,340),(215,420),(180,520),(150,590),(125,655)]
for pt in(pathA,pathB): cut(B,'body','turn-rr',sg.LineString(L9(pt)).buffer(.0048,quad_segs=6),gap=0,inset=.012,radius=.003,depth=.010)
for q in([(170,212),(210,212),(222,255),(218,303),(150,303)],[(152,318),(215,318),(188,410),(138,410)]): cut(B,'body','reverse',poly(L9(q)).buffer(-.002).buffer(.002),gap=0,inset=.014,radius=.002,depth=.006)
# ------------------------------------------------------------------ mouth
below=intake[:,0]; chn=np.vstack([intake,[intake[-1]]]); base=f3(B,(.3,.29,-2.17))[1]
mouth=poly(np.vstack([intake,[intake[-1,0]-.005,intake[-1,1]-.030],[0,base-.030]]))
gl=f3(B,(.3,.427,-2.2))[1]
up_=mouth.intersection(sg.box(0,gl,3,VB)); dn=mouth.intersection(sg.box(0,0,3,gl))
cut(B,'body','black',up_,gap=.0015,inset=lambda q:.012*ease(np.clip(shapely.distance(shapely.points(q),up_.boundary)/.02,0,1))+.003,cell=.012)
cut(B,'body','aero',dn.buffer(.004),gap=0,inset=.075,radius=.002,depth=.004)
H.put('body','aero',panels.cut(B.S,B.F,dn,gap=0,inset=.004,radius=.001,depth=.085)[:2]+(np.zeros((0,3),int),)) if 0 else None
# honeycomb: stretched hexagons, as wide as three are high
cw,ch,tw=.062,.034,.0042
hx=lambda x,y:sg.Polygon([(x-cw*.5,y),(x-cw*.28,y+ch*.5),(x+cw*.28,y+ch*.5),(x+cw*.5,y),(x+cw*.28,y-ch*.5),(x-cw*.28,y-ch*.5)])
net=dn.buffer(.002)
holes=[hx(i*cw*.78,gl-.012-j*ch-(i%2)*ch*.5).buffer(-tw/2,join_style=2) for i in range(-1,18) for j in range(-1,8)]
net=net.difference(shapely.unary_union(holes)).difference(sg.box(0,0,.105,VB))
for p in getattr(net,'geoms',[net]):
    if p.area>2e-5: H.put('body','aero',panels.cut(B.S,B.F,p,gap=0,inset=.030,cell=.02,step=.012,radius=.0012,depth=.016))
# hooks, radar, plate and its plinth
hk=L3['hook'][np.argsort(L3['hook'][:,0])]; hk=resamp(hk,.008)+[0,0,-.012]
hs=np.stack([oval(.0050,.0042+.0010*np.clip((x-.12)/.10,0,1),16,3) for x in hk[:,0]]); H.put('body','chrome',tube(hk,hs,up=(0,1,0)))
flatz=lambda z:(lambda p,h:np.c_[p[:,0],p[:,1],z-np.reshape(h,-1)])
H.put('body','aero',plate(sg.Polygon([(-.098,.412),(.098,.412),(.074,.285),(-.074,.285)]).buffer(-.008).buffer(.008),lambda p,h:np.c_[p[:,0],p[:,1],-2.212-(p[:,1]-.35)*.05-h],.09,.004,3),mirror=False)
H.put('body','trim',plate(rr(.272,.066,.012),lambda p,h:np.c_[p[:,0],.494+p[:,1],-2.236-.05*p[:,1]-h],.05,.004,3),mirror=False)
# ------------------------------------------------------------------ chin
xs=np.linspace(0,1,40)
C_=lambda q:even(A(q,float),40)
top_=C_([(0,.290,-2.185),(.27,.290,-2.155),(.51,.300,-2.085),(.66,.318,-2.05)]); t2=C_([(.66,.318,-2.125),(.745,.316,-2.075),(.82,.313,-2.005),(.885,.325,-1.935),(.925,.335,-1.875),(.940,.336,-1.80)])
def rails(a,b): return np.vstack([a[:-1],b])
r0=np.vstack([C_([(0,.292,-2.180),(.30,.290,-2.150),(.55,.304,-2.075),(.66,.317,-2.132)])[:-1],t2]); r0=even(np.vstack([[(0,.291,-2.215),(.30,.290,-2.188),(.55,.302,-2.128),(.665,.316,-2.122)],[(.745,.316,-2.075),(.82,.313,-2.000),(.872,.325,-1.935),(.898,.335,-1.875),(.915,.336,-1.80)]]),70)
r1=even(A([(0,.268,-2.262),(.30,.268,-2.238),(.55,.278,-2.172),(.68,.288,-2.118),(.76,.292,-2.062),(.838,.292,-1.985),(.884,.300,-1.920),(.908,.305,-1.860),(.922,.300,-1.80)]),70)
r2=even(A([(0,.243,-2.252),(.30,.246,-2.228),(.55,.254,-2.158),(.68,.262,-2.10),(.76,.262,-2.045),(.832,.258,-1.965),(.878,.256,-1.905),(.902,.252,-1.85),(.915,.250,-1.80)]),70)
r3=even(A([(0,.228,-2.20),(.30,.230,-2.18),(.55,.235,-2.11),(.66,.238,-2.05),(.73,.238,-2.00),(.80,.236,-1.93),(.85,.234,-1.88),(.88,.232,-1.835),(.89,.232,-1.80)]),70)
rb=even(A([(0,.292,-2.12),(.30,.291,-2.10),(.55,.302,-2.04),(.655,.316,-2.04),(.73,.316,-2.0),(.80,.313,-1.95),(.85,.325,-1.89),(.88,.335,-1.85),(.89,.336,-1.80)]),70)
H.put('body','trim',face(skin([rb,r0,r1,r2,r3],[3,6,5,4]),(0,.3,-60)))
# ------------------------------------------------------------------ black arches and the door's lower band
def archlip(flat,zc,n=70):
    P3=B.at(even(flat,n)); a=np.arctan2(P3[:,1]-.357,P3[:,2]-zc); top=np.clip(P3[:,0]+.012,.90,.945)
    pol=lambda rad,x:np.stack([np.broadcast_to(x,n),.357+rad*np.sin(a),zc+rad*np.cos(a)],1)
    N=B.S.frame(*B.F.back(even(flat,n)))[2]
    s0=P3+N*(-.0015); ri=np.full(n,.440)
    m1=lerp(P3,pol(ri,top),.10)+N*.008; m2=lerp(P3,pol(ri,top),.45); m2[:,0]=np.maximum(m2[:,0]+.004,.6*P3[:,0]+.4*top+.004)
    e1=pol(ri+.012,top); e2=pol(ri,top-.006); e3=pol(ri+.002,top-.055)
    return [P3-N*.012,s0,m1,m2,e1,e2,e3]
AF=np.vstack([archF,doorF[-1:]]) if archF[-1,1]>doorF[-1,1] else archF
for fl_,zc in((archF,-1.42),(archR,1.42)):
    RL=archlip(ext(fl_,.0,.0),zc); H.put('body','black',face(skin(RL,[1,2,7,7,2,3]),(60,.9,zc)))
dl=lambda q:B.at(q)
cl=dl(ext(clad,.012,.01)); cl=resamp(cl,.005); cl=cl[np.linspace(0,len(cl)-1,120).astype(int)]
st3=np.stack([np.full(120,.884),np.interp(cl[:,2],[-.9,.98],[.297,.330]),cl[:,2]],1); mid=lerp(cl,st3,.5); mid[:,0]=np.maximum(mid[:,0],.884-.25*np.maximum(cl[:,1]-.42,0)); lowr=st3+[-.004,-.006,0]; inn=st3+[-.03,-.008,0]
zb=.200
for part,ok in(('door-fr',cl[:,2]<zb),('body',cl[:,2]>=zb-.016)):
    k=ok; q=[cl[k]+[-.012,.002,0],cl[k]+[.001,-.002,0],lerp(cl[k],mid[k],.18)+[.006,0,0],mid[k],st3[k],lowr[k],inn[k]]
    if part=='door-fr': q=[a-[0,0,0] for a in q]
    H.put(part,'black',face(skin(q,[1,2,5,5,2,1]),(60,.4,0)))
t_=np.linspace(-1.005,1.000,60); sb_=np.interp(t_,[-1,-.6,.2,.6,1],[.222,.226,.231,.225,.206])
sr=[np.stack([np.full(60,x),y,t_],1) for x,y in((.845,.300+.016*(t_+1)),(.872,.297+.016*(t_+1)),(.880,.285+.016*(t_+1)),(.872,sb_+.012),(.860,sb_),(.78,sb_+.004))]
H.put('body','trim',face(skin(sr,[1,3,5,3,2]),(60,.25,0)))
cl2=cl[(cl[:,2]>-.88)&(cl[:,2]<-.35)]+[.0035,-.001,0]; H.put('door-fr','chrome',tube(cl2,np.stack([oval(.0022,.0045*np.interp(z,[-.88,-.8,-.45,-.35],[.8,1,1,.15]),8) for z in cl2[:,2]]),up=(0,1,0)))
cl3=cl[(cl[:,2]>.45)&(cl[:,2]<.93)]+[.0035,-.001,0]; H.put('body','chrome',tube(cl3,np.stack([oval(.0022,.0045*np.interp(z,[.45,.6,.93],[.15,1,1]),8) for z in cl3[:,2]]),up=(0,1,0)))
# ------------------------------------------------------------------ tail: recess for the plate, black corners, bumper
crn=np.vstack([corner,tri[:1]])
c3=lambda q:B.at(q)
chT=A([(.776,.583,2.101),(.62,.588,2.168),(.43,.592,2.230),(.25,.596,2.262),(.112,.600,2.274)])
blk=poly(np.vstack([tri,hatchL[-1:],panelT,[UB,f3(B,(.3,.585,2.25))[1]],B.on(chT[::-1])]))
pB=B.tr('panelB','g9',30); pB=pB[pB[:,0]<UB-.004]; pB[:,1]=np.polyval(np.polyfit(pB[:,0],pB[:,1],5),pB[:,0]); dish=poly(np.vstack([panelT+[0,-.004],[UB,pB[-1,1]],pB[::-1]])); dish=dish.buffer(1e-4).union(affinity.scale(dish.buffer(1e-4),-1,1,origin=(UB,0))).buffer(-.02).buffer(.02); DB=dish.boundary; dish=dish.intersection(sg.box(0,0,UB,VB))
# one piece, so that the recess has no seam of its own
cut(B,'body','piano',blk,gap=.0015,inset=lambda q:.002+.022*ease(np.clip(np.where(shapely.contains_xy(dish.buffer(1e-4),q[:,0],q[:,1]),1,-1)*shapely.distance(shapely.points(q),DB)/.032,0,1)),radius=.002,cell=.0065,step=.006)
n=60
side3=np.vstack([c3(corner),chT]); 
b0=even(np.vstack([[(.922,.590,1.845)],side3[2:]]),n)
def ring_(side,y,z):
    "one row round the lower bumper: the two places beside the wheel, then heights and places along the car at 0.80, 0.70, 0.55, 0.30 and 0 m from the middle"
    return even(np.vstack([[(side[0],side[1],1.83),(side[0]-.004,side[1],1.90)],np.c_[(.80,.70,.55,.30,0),y,z]]),n)
b0=even(np.vstack([[(.930,.588,1.83),(.925,.588,1.90)],[(.872,.584,2.0),(.80,.583,2.075)],chT[1:],[(0,.602,2.278)]]),n)
# Rows from the chrome strip down. The seam between black and grey (b2) and the lip (b8) are where g8, g9 and `rear` meet, once their cameras also stand on the tyres' feet: within 6 mm of each
# other, some 2 cm over the road. b5 goes through the reflectors. The rest is drawn between them. The black band keeps the car's published length: the photographs would have it 1 to 2 cm further back.
b1=ring_((.940,.540),(.545,.550,.557,.566,.573),(2.083,2.145,2.216,2.275,2.287)); b2=ring_((.940,.480),(.483,.492,.502,.511,.516),(2.058,2.130,2.212,2.264,2.285))
b3=ring_((.936,.473),(.476,.485,.495,.504,.509),(2.053,2.122,2.203,2.256,2.278)); b4=ring_((.930,.440),(.443,.453,.462,.467,.470),(2.050,2.104,2.166,2.222,2.248))
b5=ring_((.920,.392),(.402,.418,.436,.425,.418),(2.042,2.080,2.137,2.188,2.212)); b6=ring_((.903,.330),(.325,.335,.345,.345,.345),(2.000,2.045,2.102,2.153,2.180))
b8=ring_((.882,.272),(.262,.264,.268,.277,.286),(1.945,2.000,2.070,2.130,2.160)); b7=ring_((.845,.262),(.258,.260,.266,.273,.280),(1.890,1.935,2.000,2.060,2.090))
H.put('body','black',face(skin([b0+[-.01,.0,-.02],b0,b1,b2],[1,3,4]),(6,.5,60)))
G9=lambda q:[(1150+2*x,1600+2*(y-600)) for x,y in q]          # read from the straight rear view
def onb_(pts):
    c=Mir(K['g9']); R0=np.stack([b3,b4,b5,b6,b8]); fine=np.concatenate([lerp(R0[i],R0[i+1],t) for i in range(4) for t in np.linspace(0,1,16)]); fine=np.vstack([fine,fine*[-1,1,1]]); out=[]
    for d in c.sight(G9(pts)):
        w=fine-c.place; t=w@d; e=np.linalg.norm(w-t[:,None]*d,axis=1); k=np.argsort(e)[:8]; out.append(c.place+d*np.average(t[k],weights=1/(e[k]+1e-4)))
    return A(out)
sy=lambda q:np.c_[np.abs(q[:,0]),q[:,1]]
chan=sg.Polygon(sy(onb_([(505,863),(600,866),(700,866),(752,874),(772,884),(748,904),(690,914),(600,918),(488,919)]))).buffer(-.012).buffer(.024).buffer(-.012)
box_=sg.Polygon(np.vstack([sy(onb_([(462,863),(455,900),(447,914)])),[[0,float(onb_([(410,915)])[0,1])]],[[0,float(onb_([(410,863)])[0,1])]]])); box_=box_.union(affinity.scale(box_,-1,1,origin=(0,0))).buffer(-.006).buffer(.012).buffer(-.006)
print('diffuser',[round(v,3) for v in chan.bounds],[round(v,3) for v in box_.bounds])
bm=skin([even(b,220) for b in(b2,b3,b4,b5,b6,b8,b7)],[3,16,16,16,8,4]); v,n_,f=face(bm,(6,.4,60)); q=np.c_[np.abs(v[:,0]),v[:,1]]
def press(P,deep,slope):
    "how far inwards: a steep wall above, a floor that rises to the lip below"
    d=np.where(shapely.contains_xy(P,q[:,0],q[:,1]),shapely.distance(shapely.points(q),P.boundary),0); y0,y1=P.bounds[1],P.bounds[3]; up=np.clip((q[:,1]-y0)/(y1-y0),0,1); return deep*ease(np.clip(d/.014,0,1))*(slope+(1-slope)*up)
v=v.copy(); v[:,2]-=press(chan,.030,.25)+press(box_,.040,.35); g=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); m_=np.zeros_like(v); [np.add.at(m_,f[:,k],g) for k in range(3)]; m_=nrm(m_); m_*=np.sign((m_*n_).sum(1))[:,None]; H.put('body','trim',(v,m_,f))
ch3=even(A([(.776,.578,2.100),(.70,.581,2.136),(.55,.584,2.195),(.40,.588,2.240),(.25,.592,2.270),(.122,.596,2.282),(.104,.606,2.283),(.090,.624,2.282),(.082,.634,2.280)]),70)
H.put('body','chrome',tube(ch3+[0,0,.004],np.stack([oval(.0055,.0105*np.interp(i,[0,8,52,60,69],[.7,1,1,.7,.35]),14,3) for i in range(70)]),up=(0,1,0)))
H.put('body','black',tube(even(A([(-.088,.622,2.274),(-.075,.634,2.274),(0,.636,2.274),(.075,.634,2.274),(.088,.622,2.274)]),24),oval(.010,.010,14,3),up=(0,1,0)),mirror=False)
def onbump(y0,pts,h=.002):
    "a small outline seen in g9, set on the lower bumper"
    k=np.vstack([b3,b4,b5,b6]); from_=[]
    c=Mir(K['g9'])
    from scipy.spatial import cKDTree
    fine=np.vstack([lerp(a,b,t) for a,b in((b3,b4),(b4,b5),(b5,b6),(b6,b8)) for t in np.linspace(0,1,12)]); 
    for d in c.sight(pts): 
        w=fine-c.place; t=w@d; e=np.linalg.norm(w-t[:,None]*d,axis=1); i=np.argsort(e)[:6]; from_.append((c.place+d*np.average(t[i],weights=1/(e[i]+1e-4))))
    return A(from_)
rf=onbump(0,resamp(A(TR['refl']['tr']['g9']),6)); nr=nrm(A([.35,.05,1])); ce=rf.mean(0); a1=nrm(np.cross([0,1,0],nr)); a2=np.cross(nr,a1); q2=np.c_[(rf-ce)@a1,(rf-ce)@a2]; 
q2=resamp(np.vstack([q2,q2[:1]]),.003); rp=poly(q2).convex_hull.buffer(-.006,quad_segs=8).buffer(.006,quad_segs=8)
M2=lambda p:np.c_[np.ones(len(p)),p,p[:,0]**2,p[:,0]*p[:,1],p[:,1]**2]; co=np.linalg.lstsq(M2(np.c_[(rf-ce)@a1,(rf-ce)@a2]),(rf-ce)@nr,rcond=None)[0]
curved=lambda p,h:ce+p[:,:1]*a1+p[:,1:2]*a2+nr*np.reshape(M2(p)@co+h+.009,(-1,1))
H.put('body','reflector',plate(rp,curved,.012,.002,2,h=.012))
from scipy.interpolate import RBFInterpolator
RG_=np.vstack([q[::4] for q in(b3,b4,b5,b6,b8)]); zb_=RBFInterpolator(np.vstack([RG_[:,:2],RG_[:,:2]*[-1,1]]),np.r_[RG_[:,2],RG_[:,2]],smoothing=1e-5)
onb=lambda lift:(lambda p,h:np.c_[p[:,0],p[:,1],zb_(p)+lift+np.reshape(h,-1)])
RU=np.vstack([lerp(b1,b2,t)[::3] for t in(0,.5,1)]); zu=RBFInterpolator(RU[:,:2],RU[:,2],smoothing=1e-5)
SENSOR=.0035   # the band bulges a little past the smooth sheet that they are set on
for q in(X3['qo_l'],X3['qi_l']): H.put('body','trim',plate(sg.Point(-q[0],q[1]).buffer(.0088,quad_segs=10),lambda p,h:np.c_[p[:,0],p[:,1],zu(p)+SENSOR+np.reshape(h,-1)],.008,.0006,2))
# ------------------------------------------------------------------ bonnet, roof, glass
full=lambda s,e=0:sg.box(s.F.pu[0],s.F.pv[0],s.F.pu[-1],s.F.pv[-1])
hl=HD.on(A([(.700,1.09,-1.110),(.735,1.092,-1.105),(.775,1.091,-1.122),(.803,1.088,-1.16),(.812,1.085,-1.21)])); hl=np.vstack([[hl[0,0],HD.F.pv[-1]+.05],hl,[HD.F.pu[-1]+.05,hl[-1,1]-.02]])
HP=sorted(panels.faces([A(full(HD).exterior.coords),hl]),key=lambda f:-f.area); ze=HD.at(np.c_[np.full(200,HD.F.pu[-1]),np.linspace(0,1,200)*HD.F.pv[-1]])[:,2]; vs=float(np.interp(-1.63,ze,np.linspace(0,1,200)*HD.F.pv[-1]))
shoulder=lambda p:(p[:,0]>HD.F.pu[-1]-.012)&(p[:,1]>vs)   # the panel goes on round the shoulder: no gap there
cut(HD,'body','paint',HP[0],open=shoulder,**CAP); uc=np.interp(.812,HD.at(np.c_[np.linspace(.8,1,60)*HD.F.pu[-1],np.full(60,.93*HD.F.pv[-1])])[:,0],np.linspace(.8,1,60)*HD.F.pu[-1]); [cut(HD,'body','paint',f.intersection(sg.box(0,0,uc,9)),gap=.0015,open=lambda p:p[:,0]>uc-.008) for f in HP[1:] if f.area>1e-3]; back(HD,'body',full(HD).buffer(-.02),inset=.012); print('bonnet',[round(f.area,4) for f in HP])
def close(u,z0,z1,n=40):
    "bonnet and wall were fitted apart and differ by some millimetres along the shoulder: a narrow painted strip from edge to edge"
    z=np.linspace(z0,z1,n); by=lambda q:(lambda o:np.stack([np.interp(z,o[:,2],o[:,k]) for k in range(3)],1))(q[np.argsort(q[:,2])])
    a=by(HD.at(np.c_[np.full(200,u),np.linspace(.3,1,200)*HD.F.pv[-1]])); q=B.S.P.reshape(*B.S.shape,3)[:,-1]; b=by(q[(q[:,0]>.6)&(q[:,2]<-.6)])
    H.put('body','paint',face(skin([a-[.004,.0015,0],a-[0,.0012,0],lerp(a,b,.5)+[.0008,.0002,0],b-[0,.0035,0],b-[.001,.010,0]],[1,2,2,1]),(30,6,-1.4)))
zc=float(bon3[np.argmax(bon3[:,2]),2]) if (bon3:=L3['bonnet']) is not None else 0; close(HD.F.pu[-1]-.001,-1.62,zc-.012); close(uc-.001,zc-.002,-1.000,24)
# screen: dark border, clear middle
ws=full(WS); U_,V_=WS.F.pu[-1],WS.F.pv[-1]
cut(WS,'body','windscreen',ws,gap=0,radius=.001,depth=.004)
bd=ws.difference(sg.box(-1,.10,U_-.055,V_-.055).buffer(-.03).buffer(.03)); cut(WS,'body','black',bd,gap=0,inset=.0045,radius=.0005,depth=.001)
# roof: painted front rail and sides, glass between the ditch strips, tailgate top behind the seam
ur=lambda x,y,z:f3(RF,(x,y,z))
ditch=RF.on(resamp(A([(.600,1.489,-.338),(.592,1.512,-.12),(.575,1.525,.2),(.552,1.531,.6),(.524,1.524,1.0),(.496,1.512,1.35),(.476,1.503,1.57)]),.05))
seam=RF.on(np.vstack([[(0,1.517,1.535),(.25,1.513,1.545),(.45,1.505,1.568)],L3['hatchT'][np.argsort(-L3['hatchT'][:,1])]]))
rfull=full(RF); UR,VR=RF.F.pu[-1],RF.F.pv[-1]
RFc=panels.faces([A(rfull.exterior.coords),ext(ditch,.05,.0),ext(np.vstack([[0,seam[0,1]],seam]),0,.05)])
from shapely.ops import unary_union
spl=lambda *p:panels.face(RFc,ur(*p))
lid=spl(.2,1.48,1.75); outer=spl(.62,1.50,.4); mid_=spl(.2,1.56,.4)
gz0,gz1=ur(.2,1.55,-.24)[1],ur(.2,1.52,1.42)[1]
pano=mid_.intersection(sg.box(-1,gz0,UR+1,gz1)).buffer(-.02).intersection(sg.box(-1,0,UR,VR)); pano=pano.union(affinity.scale(pano,-1,1,origin=(0,0))).buffer(0).buffer(-.03).buffer(.03).intersection(sg.box(0,0,UR,VR)); pano=panels.big(pano.union(sg.box(0,pano.bounds[1]+.0,.05,pano.bounds[3])))
SP=clean(RF.tr('spoil','g9',30)); SP=SP[np.argsort(SP[:,0])]; lid=panels.big(lid.intersection(sg.Polygon(np.vstack([[0,0],[0,SP[0,1]],SP,[SP[-1,0]+.3,SP[-1,1]-.02],[3,0]])).buffer(0))); cut(RF,'body','paint',lid,**CAP); cut(RF,'body','paint',outer,gap=.004); cut(RF,'body','paint',mid_.difference(pano),gap=.004)
cut(RF,'body','roof',pano,gap=.004,inset=.001,radius=.002,depth=.006)
back(RF,'body',mid_.difference(pano.buffer(-.02)),inset=.014); back(RF,'body',lid.buffer(-.01),inset=.012); back(RF,'body',outer,inset=.016)
dc=RF.at(ext(ditch,.0,-.0),-.001); dc=resamp(dc,.02); H.put('body','trim',tube(dc,oval(.0085,.0035,10,3),up=(0,1,0)))
fr=RF.at(np.c_[np.full(20,0),np.linspace(0,1,20)])

APL=[(.787,1.225,-.710),(.745,1.295,-.579),(.722,1.340,-.500),(.682,1.415,-.365),(.650,1.493,-.222)]
# ------------------------------------------------------------------ side glass on one black sheet
g7b=lambda q:SG.lay('g7',[(1600+x,980+y) for x,y in q])
wF=loop(g7b([(175,106),(300,103),(478,98),(462,215),(446,323),(300,332),(150,341),(0,347),(-120,351),(-190,345),(-205,325),(-90,257),(5,203),(90,152)]),35)
wR=loop(g7b(A(TR['winR']['tr']['g7'])-[1600,980]),35)
wQ=loop(g7b([(1202,137),(1240,190),(1303,286),(1204,297),(1203,220)]),35)
sB=ext(g7b([(547,70),(540,150),(530,230),(518,325),(515,345)]),.05,.05); sR=ext(g7b([(1222,120),(1250,170),(1285,230),(1332,302)]),.05,.05)
apl=ext(SG.on(np.vstack([[(.855,1.114,-.897)],APL])),.08,0)
rlt=L3['rail'][np.argsort(L3['rail'][:,2])]; rlt=rlt[rlt[:,2]>.0]
top_=np.vstack([apl[-1:],ext(SG.on(rlt),0,0)]); ht3=(.638,1.342,1.695)
bot_=np.vstack([SG.on(A([(.853,1.108,-.93),(.838,1.112,-.55)])),SG.on(L3['belt'][np.argsort(L3['belt'][:,2])]),SG.on(L3['quarter'][np.argsort(L3['quarter'][:,2])]),f3(SG,ht3)])
SGc=panels.faces([A(full(SG).exterior.coords),apl,top_,ext(bot_,.05,0),np.vstack([top_[-1:],f3(SG,ht3)+[.0,.0],f3(SG,ht3)+[.02,-.03]]),sB,sR])
fF,fR,fQ=[panels.face(SGc,f3(SG,q)) for q in((.72,1.40,-.05),(.72,1.35,.7),(.70,1.30,1.40))]
print('side pieces',[round(f.area,3) for f in(fF,fR,fQ)])
for part,q,holes in(('door-fr',fF,[wF]),('body',fR,[wR,wQ]),('body',fQ,[wR,wQ])):
    for h in holes: q=q.difference(h)
    cut(SG,part,'black',q,gap=.0045,radius=.002,depth=.012)
cut(SG,'door-fr','pane-r',wF.buffer(.004),gap=0,inset=.007,radius=.001,depth=.0035)
for w in(wR,wQ): cut(SG,'body','tint',w.buffer(.002),gap=0,inset=.005,radius=.001,depth=.0035)
belt3=np.vstack([[(.838,1.114,-.86),(.836,1.121,-.60)],L3['belt'][np.argsort(L3['belt'][:,2])]]); belt3=resamp(belt3,.02)
trimc=SG.at(SG.on(belt3)+[0,.012],.0025)
for part,k in(('door-fr',trimc[:,2]<.236),('body',(trimc[:,2]>.24)&(trimc[:,2]<1.235))): H.put(part,'chrome',tube(resamp(trimc[k],.02),oval(.0022,.0048,10,3),up=(0,1,0)))
qt=L3['quarter'][np.argsort(L3['quarter'][:,2])]; qt=qt[qt[:,2]<1.34]; H.put('body','chrome',tube(resamp(qt+[.002,.008,0],.02),oval(.0022,.0045,10,3),up=(0,1,0)))
# pillar beside the screen, over to the side sheet's front edge
e=np.linspace(0,1,40); a_=WS.at(np.c_[np.full(40,U_),e*V_]); b_=SG.at(np.c_[np.zeros(40)+.0,np.zeros(40)]) 
ap=resamp(np.vstack([[(.857,1.112,-.90)],[(.845,1.140,-.855)],APL]),.01); ap=ap[np.linspace(0,len(ap)-1,40).astype(int)]
m_=lerp(a_,ap,.5)+A([.014,.010,-.014])*np.sin(np.pi*np.clip(np.linspace(.12,1.0,40),0,1))[:,None]; H.put('body','black',face(skin([a_+[.002,-.004,.004],a_+[.001,.003,-.003],m_,ap+[.001,0,0],ap+[.0,-.008,.02]],[1,6,6,1]),(60,10,-60)))
# header between screen and roof
hd=np.stack([WS.at(np.c_[np.linspace(0,U_,30),np.full(30,V_)]),RF.at(np.c_[np.linspace(0,RF.F.pu[-1]*.86,30),np.zeros(30)])],1); H.put('body','black',face(skin([hd[:,0],lerp(hd[:,0],hd[:,1],.5)-[0,.003,0],hd[:,1]-[0,.002,0]],[2,2]),(0,30,-30)))
# ------------------------------------------------------------------ tail glass, its black blades, the spoiler's underside
hs3=np.vstack([[(.640,1.352,1.690)],L3['hatchS'][np.argsort(L3['hatchS'][:,2])]]); hs3=hs3[hs3[:,2]<1.985]; hs3=resamp(hs3,.005); hs3=hs3[np.linspace(0,len(hs3)-1,40).astype(int)]
x_=np.linspace(0,1,30); lo=np.stack([x_*.618,1.150+.050*x_**3,2.108-.128*x_**2.6],1); hi_=np.stack([x_*.560,1.436-.008*x_**2,1.862-.062*x_**2],1)
gl_=[lerp(lo,hi_,t)+A([0,.018,.024])*4*t*(1-t) for t in np.linspace(0,1,6)]
edge_=np.stack([g[-1] for g in gl_])[::-1]; rg3=resamp(edge_,.005); rg3=rg3[np.linspace(0,len(rg3)-1,40).astype(int)]
SPE=RF.at(SP); SPE=SPE[np.argsort(SPE[:,0])]; under=lambda q:np.c_[q[:,0],np.minimum(q[:,1],np.interp(q[:,0],SPE[:,0],SPE[:,1])-.004),np.where(q[:,1]>np.interp(q[:,0],SPE[:,0],SPE[:,1])-.03,np.minimum(q[:,2],np.interp(q[:,0],SPE[:,0],SPE[:,2])-.004),q[:,2])]
H.put('body','black',face(skin([under(q) for q in(hs3-[.012,.004,.004],hs3+[-.002,0,.001],lerp(hs3,rg3,.5)+[.004,.0,.004],rg3+[.003,0,.003],rg3-[.004,.003,.004],rg3-[.045,.004,.006])],[1,6,6,1,2]),(40,10,30)))
gm=skin(gl_,3); H.put('body','rearscreen',face(gm,(0,30,60)))
k=lambda a,b:[lerp(lo,hi_,t)*[1,1,1]+A([0,.018,.024])*4*t*(1-t)-[0,.003,.004] for t in(a,b)]
sd=[np.stack([lerp(g[-6],g[-1],t) for g in gl_])-[0,.003,.004] for t in(0,.5,1)]; H.put('body','black',face(skin(sd,2),(0,30,60)))
H.put('body','black',face(skin([gl_[0]-[0,.003,.004],lerp(gl_[0],gl_[1],.35)-[0,.003,.004]],2),(0,30,60)))
sp3=RF.at(SP); sp3=sp3[np.argsort(sp3[:,0])]; sp3=sp3[sp3[:,0]<.625]; sp3=resamp(sp3,.005); sp3=sp3[np.linspace(0,len(sp3)-1,30).astype(int)]
tpg=np.stack([np.linspace(0,.575,30),hi_[:,1]-.012,hi_[:,2]-.02],1)
H.put('body','black',face(skin([sp3+[0,-.002,-.004],sp3+[0,-.016,-.006],lerp(sp3,tpg,.5)+[0,-.016,0],tpg],[2,4,4]),(0,-10,30)))
H.put('body','brake',plate(rr(.215,.0065,.004),lambda p,h:np.c_[p[:,0],p[:,1]+np.interp(np.abs(p[:,0]),sp3[:,0],sp3[:,1])-.0105,np.interp(np.abs(p[:,0]),sp3[:,0],sp3[:,2])+.001+h],.012,.002,2,h=.02),mirror=False)
# ------------------------------------------------------------------ aerial, wipers, badges
s_=np.linspace(0,1,26); zf=1.335+.25*s_; yf=np.interp(zf,[1.2,1.55,1.95],[1.545,1.508,1.452]); yf=RF.at(np.c_[np.zeros(26),np.interp(zf,RF.at(np.c_[np.zeros(60),np.linspace(0,VR,60)])[:,2],np.linspace(0,VR,60))])[:,1]
top_f=np.interp(s_,[0,.25,.5,.75,.93,1],[1.538,1.549,1.564,1.580,1.591,1.590]); wid=.034*np.sqrt(np.clip(1-((s_-.45)/.56)**2,.02,1))
sec=[]
for w,y0,y1 in zip(wid,yf-.006,top_f):
    t=np.linspace(0,1,9); hw=w*(1-t)**1.6+.003*(1-t**6); sec.append(np.r_[np.c_[hw,lerp(y0,max(y1,y0+.002),t)],np.c_[-hw,lerp(y0,max(y1,y0+.002),t)][::-1]])
sec=A(sec); g_=np.stack([np.concatenate([sec[i],np.full((18,1),zf[i])],1) for i in range(26)]); fm=face(grid(g_,closed=True),(0,1.5,1.46)); H.put('body','paint',(fm[0],-fm[1],fm[2][:,::-1]),mirror=False)
H.put('body','paint',face(skin([np.c_[wid*0+q*wid*.35,lerp(yf,top_f,.0),zf*0+zf[-1]] for q in(-1,1)],1),(0,1.5,9)),mirror=False) if 0 else None
def vee(q,place,part='body',fin='chrome',t=.006): H.put(part,fin,plate(poly(q),place,t,.0018,3),mirror=False)
V_front=A([(-.0635,0),(-.052,.000),(-.006,-.071),(0,-.080),(.006,-.071),(.052,0),(.0635,0),(.055,-.018),(.012,-.093),(0,-.107),(-.012,-.093),(-.055,-.018)])
yv=X3['vt_l'][1]+.002; kv=(X3['vt_l'][1]-X3['vf'][1]+.004)/.107; 
VQ=np.c_[V_front[:,0]*(abs(X3['vt_l'][0])+.003)/.0585,V_front[:,1]*kv]
vee(VQ,lambda p,h:np.c_[p[:,0],yv+p[:,1],-2.222-.10*(p[:,1]+.05)*0-(-(p[:,1]))*.16-h],t=.012)
vR=A([(-.058,0),(-.047,.0),(-.005,-.066),(0,-.074),(.005,-.066),(.047,0),(.058,0),(.050,-.016),(.011,-.086),(0,-.098),(-.011,-.086),(-.050,-.016)])
yr=X3['vb'][1]+.098; vee(vR,lambda p,h:np.c_[p[:,0],yr+p[:,1],2.268+(p[:,1]+.098)*.13+h],t=.012)
# the two letters and the figure on the tail, as plain strokes
def stroke(q,w): return sg.LineString(q).buffer(w,cap_style=2,join_style=2)
L_=unary_union([stroke([(0,.026),(.012,0),(.030,.026)],.0024),stroke([(.036,0),(.040,.024),(.066,.024)],.0024),stroke([(.040,.012),(.058,.012)],.0024),stroke([(.070,.024),(.096,.024),(.080,0)],.0026)])
from scipy.interpolate import RBFInterpolator as _R
q_=np.vstack([B.at(np.c_[np.linspace(UB-.55,UB-.30,24),np.full(24,y_)],-.024) for y_ in np.linspace(f3(B,(.4,.69,2.2))[1],f3(B,(.4,.80,2.2))[1],8)]); zl=_R(q_[:,:2],q_[:,2],smoothing=1e-6)
for p in getattr(L_,'geoms',[L_]): H.put('body','chrome',plate(p.buffer(.0008),lambda p,h:(lambda x,y:np.c_[x,y,zl(np.c_[x,y])+.0045+h])(.365+p[:,0],.725+p[:,1]),.010,.0010,3),mirror=False)
def wiper(x0,z0,x1,part='body'):
    f=lambda x,lift:(lambda i:WS.at(np.c_[np.interp(np.abs(x),np.linspace(0,.79,40),np.linspace(0,U_,40)),i])*np.c_[np.sign(x)+(x==0),np.ones_like(x),np.ones_like(x)])
    xs_=np.linspace(x0,x1,24); vv=np.linspace(.035,.085,24); Q=f(xs_,0)(vv); N=np.tile(nrm(A([0,.8,-.6])),(24,1)); 
    H.put('body','trim',tube(Q+N*.012,oval(.007,.006,10,3),up=(0,1,0)),mirror=False); H.put('body','trim',tube(Q[:14]+N[:14]*.024-[0,.008,.012],oval(.008,.004,10,3),up=(0,1,0)),mirror=False)
# the game draws the wipers, from cabin.rain in the sheet
cw_=np.linspace(0,1,40); ca=HD.at(np.c_[cw_*HD.F.pu[-1],np.full(40,HD.F.pv[-1])]); cb=WS.at(np.c_[cw_*U_,np.full(40,.03)]); H.put('body','trim',face(skin([ca-[0,.012,.02],lerp(ca,cb,.5)-[0,.022,0],cb-[0,.004,0]],[4,4]),(0,60,0)))
# ------------------------------------------------------------------ door mirror
xm=lambda q:1.053+(q-1483)/683; ym=lambda q:1.164-(q-295)/683
XM=xm(A([1322,1330,1345,1380,1420,1455,1476,1484.])); TM=ym(A([280,262,247,240,247,265,284,294.])); BM=ym(A([352,348,340,328,318,310,303,297.]))
ZF=A([-.672,-.704,-.720,-.716,-.686,-.632,-.566,-.500]); ZB=A([-.480,-.462,-.452,-.444,-.438,-.432,-.430,-.455])
u=np.linspace(0,1,48); u=.5-.5*np.cos(np.pi*u); xx=XM[0]+(XM[-1]-XM[0])*u; pc_=lambda v:PchipInterpolator(XM,v)(xx)
t,b,zf_,zb_=map(pc_,(TM+A([.004,.010,.016,.016,.014,.010,.004,0]),BM,ZF,ZB)); an=np.linspace(0,2*np.pi,56,endpoint=False); ex=3.1
ring=np.stack([np.stack([np.full(56,x),(tt+bb)/2+(tt-bb)/2*np.sign(np.sin(an))*np.abs(np.sin(an))**(2/ex),(f+k_)/2+(k_-f)/2*np.sign(np.cos(an))*np.abs(np.cos(an))**(2/ex)],1) for x,tt,bb,f,k_ in zip(xx,t,b,zf_,zb_)])
from scipy.interpolate import PchipInterpolator
mm=outward(face(grid(ring,closed=True),(60,1.2,-.56))); v,nn,f=mm; ce_=v[f].mean(1); split=np.interp(ce_[:,0],[.80,.95,1.055],[1.165,1.160,1.163])
H.put('door-fr','black',(v,nn,f))
ends=[np.vstack([ring[i].mean(0),ring[i]]) for i in(0,)]; q=ends[0]; ff=np.c_[np.zeros(56,int),1+np.arange(56),1+(np.arange(56)+1)%56]; H.put('door-fr','black',face((q,np.tile([-1.,0,0],(57,1)),ff),(-60,1.2,-.6)))
tl=A([(.985,1.166,-.668),(1.02,1.163,-.617),(1.043,1.160,-.561),(1.056,1.158,-.503),(1.052,1.157,-.470)]); H.put('door-fr','turn-fr',tube(even(tl,20),oval(.0035,.0055,10,3),up=(0,1,0)))
wg=nrm(A([-.20,-.03,1.])); xg=nrm(np.cross([0,1.,0],wg)); yg=np.cross(wg,xg); cg=A([.945,1.190,-.456]); MG=lambda p,h:cg+p[:,:1]*xg+p[:,1:2]*yg+np.reshape(h,(-1,1))*wg
gp=poly(even(np.vstack([A([(-.092,-.030),(-.088,.036),(-.050,.050),(.030,.046),(.080,.020),(.094,-.012),(.080,-.028),(.0,-.044),(-.070,-.046),(-.092,-.030)])]),60,False)).buffer(-.012).buffer(.012)
H.put('door-fr','black',plate(gp.buffer(.006),lambda p,h:MG(p,h-.001),.03,.003,3)); H.put('door-fr','mirror',plate(gp,lambda p,h:MG(p,h+.0005),.002,.0004,1))
leg=even(A([(.915,1.135,-.625),(.900,1.110,-.655),(.872,1.075,-.705),(.848,1.045,-.742),(.836,1.030,-.758)]),24); H.put('door-fr','trim',tube(leg,np.stack([oval(.036+.010*k_,.017+.004*k_,28,3.4) for k_ in np.linspace(0,1,24)]),up=(1,.6,0)))
MIR=[dict(part='door-f'+s,center=[k*.945,1.190,-.456],span=[.172,.086],yaw=k*11.3,tilt=-1.7,fov=26,toe=round(-k*.197,4)) for s,k in(('l',-1),('r',1))]
# ------------------------------------------------------------------ wheels: traced from the rectified face of the left rear one; one casting for both sides
Rr=.254+.0075; kp=Rr/.2662/1900; px=lambda q:A([((x-532.5)*kp,(532-y)*kp) for x,y in q])
rot=lambda p,i:affinity.rotate(p,72*i,origin=(0,0))
annul=sg.Point(0,0).buffer(Rr-.0015,160).difference(sg.Point(0,0).buffer(Rr-.0135,160))
barp=sg.Polygon(px([(463,620),(450,655),(466,780),(478,880),(490,985),(486,1015),(470,1030),(430,1040),(440,1062),(513,1066),(503,950),(492,850),(480,750),(470,650)])).buffer(0)
up=sg.Polygon(px([(530,695),(540,712),(545,800),(555,900),(571,1030),(560,1030),(545,900),(535,800),(528,738),(513,747),(520,850),(532,950),(545,1040),(560,1062),(533,1066),(527,1000),(517,900),(505,800),(500,725)])).buffer(0)
slot=sg.Polygon(px([(511,985),(530,985),(535,1090),(513,1090)]))
bright=unary_union([annul.difference(unary_union([rot(slot,i) for i in range(5)]))]+[rot(q,i) for q in(barp,up) for i in range(5)]).intersection(sg.Point(0,0).buffer(Rr-.0015,160)).buffer(.0008).buffer(-.0008)
spk=sg.Polygon(px([(425,560),(432,640),(440,720),(455,870),(462,1050),(520,1075),(596,1050),(585,930),(572,800),(560,700),(585,640),(640,600)])).buffer(0)
body_=unary_union([rot(spk,i) for i in range(5)]+[sg.Point(0,0).buffer(.050,64),sg.Point(0,0).buffer(Rr-.001,160).difference(sg.Point(0,0).buffer(Rr-.016,160))]).buffer(.004).buffer(-.004).intersection(sg.Point(0,0).buffer(Rr-.001,160))
lug=[sg.Point(.0585*np.cos(np.radians(a)),.0585*np.sin(np.radians(a))).buffer(.0135,24) for a in[114+72*i for i in range(5)]]
body_=body_.difference(unary_union(lug)); sdb=wheels.inside_by(body_)
dish=lambda r:-np.interp(r,[0,.05,.10,.17,.22,.262],[.010,.012,.013,.009,.004,.0])
web=sg.Point(0,0).buffer(Rr-.010,120).difference(sg.Point(0,0).buffer(.045,48)); sl=sg.Polygon(px([(566,130),(621,130),(592,236),(537,300),(530,266)])).buffer(-.002).buffer(.002)
web=web.difference(unary_union([rot(sl,i) for i in range(5)]))
FACEX=TRACK/2+.2032/2+.0085; YW=.358
def wheel(part,s,z):
    turn=(lambda V:V*[1,1,-1]) if s>0 else (lambda V:V*[-1,1,1])     # outboard, up, to the right as seen from outside
    def put(fin,m,raw=False,p=part):
        v,n_,f=m[:3]
        if not raw: v,n_=v[:,[0,2,1]],n_[:,[0,2,1]]; f=f[:,::-1]
        v,n_=turn(v),turn(n_); f=f[:,::-1]
        H.put(p,fin,outw((v+[s*FACEX,YW,z],n_,f)),mirror=False)
    put('black',wheels.relief(body_,lambda q:dish(np.hypot(*q.T))+.003*(1-np.exp(-np.maximum(sdb(q),-.001)/.003)),wall=.030,cell=.006))
    for g in getattr(bright,'geoms',[bright]): put('alloy',wheels.relief(g,lambda q:dish(np.hypot(*q.T))+.0042,wall=.0035,cell=.006,step=.005))
    put('aero',wheels.relief(web,lambda q:dish(np.hypot(*q.T))-.020-.006*np.sin(np.arctan2(q[:,1],q[:,0])*5+.6),wall=.012,cell=.008,step=.006))
    put('black',wheels.relief(sg.Point(0,0).buffer(.0305,40),lambda q:np.full(len(q),-.0055),wall=.010))
    vq=affinity.rotate(sg.Polygon(vR+[0,.049]),0,origin=(0,0)); vq=affinity.scale(vq,.42,.42,origin=(0,0)); put('chrome',wheels.relief(poly(A(vq.exterior.coords)),lambda q:np.full(len(q),-.004),wall=.002,cell=.004,step=.003))
    ax=lambda m:(m[0][:,[0,1,2]],m[1],m[2])
    put('rim',wheels.barrel(Rr,.2032+.017),True); put('rubber',wheels.tyre(245,45,20,.2032,-(.2032/2+.0085)),True)
    put('metal',wheels.disc(.170),True)
def outw(m):
    v,n,f=m; g=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); return (v,n,f) if np.einsum('ij,ij->',g,n[f[:,0]])>0 else (v,n,f[:,::-1])
PIV={}
for n_,z in(('f',-AXLE),('r',AXLE)):
    for sd_,s in(('r',1),('l',-1)): wheel(f'wheel-{n_}{sd_}',s,z)
    PIV[n_]=(TRACK/2,YW,z)
H.put('hub-fr','caliper',(lambda m:(m[0]+[FACEX-.0,YW,-AXLE],m[1],m[2]))(wheels.caliper(mid=0.0)))
# ------------------------------------------------------------------ wells and floor, plain and dark: invented
for z in(-AXLE,AXLE):
    t=np.linspace(-.16,np.pi+.16,48); G_=np.stack([np.c_[np.full(48,x),.357+r*np.sin(t),z+r*np.cos(t)] for r,x in((.442,.895),(.452,.88),(.455,.58),(.43,.55),(.10,.545))]); H.put('body','trim',face(grid(G_),(.75,.36,z)))
FL=[(.845,-.99),(.845,1.0),(.55,1.01),(.55,1.80),(0,1.80),(0,-2.19),(.50,-2.10),(.66,-1.98),(.55,-1.88),(.55,-1.0)]
H.put('body','trim',face(plate(sg.Polygon(FL),lambda p,h:np.c_[p[:,0],.215-np.reshape(h,-1),p[:,1]],.002,0,1),(0,-300,0)))
H.put('body','trim',face(plate(sg.Polygon([(0,1.78),(.60,1.78),(.79,1.88),(.70,1.965),(.45,2.065),(0,2.125)]),lambda p,h:np.c_[p[:,0],.225+.055*np.clip((p[:,1]-1.78)/.35,0,1)-np.reshape(h,-1),p[:,1]],.002,0,1,h=.05),(0,-300,0)))
# ------------------------------------------------------------------ what the game asks for
def f_at(z,h=.35): q=SG.at(np.c_[np.linspace(0,SG.F.pu[-1],80),np.full(80,h)]); return np.interp(z,q[:,2],np.linspace(0,SG.F.pu[-1],80))
def sinking():
    u=f_at(-.15); p=SG.at(np.c_[np.full(3,u),np.linspace(.12,.9,3)*SG.F.pv[-1]]); p[:,0]*=-1
    M_=np.c_[2*(p[1:,0]-p[0,0]),2*(p[1:,1]-p[0,1])]; c=np.linalg.solve(M_,(p[1:,:2]**2).sum(1)-(p[0,:2]**2).sum()); r=np.hypot(*(p[0,:2]-c)); b=L3['belt'][L3['belt'][:,2]<.3]; k=np.polyfit(b[:,2],b[:,1],1)
    return dict(axis=c.tolist(),travel=float((p[2,1]-p[0,1]+.03)/r),belt=[float(k[1]),float(k[0])])
def screen_grid(across=33,up=13):
    P_=[]
    for v in np.linspace(.03,.97,up):
        q=WS.at(np.c_[np.linspace(0,U_,80),np.full(80,v*V_)]); w=q[-1,0]
        for x in np.linspace(-w,w,across): P_+=[round(float(x),4)]+[round(float(np.interp(abs(x),q[:,0],q[:,k])),4) for k in(1,2)]
    return dict(across=across,up=up,points=P_)
V=np.vstack([m[0] for m in sum(H.values(),[])]); print('size',np.ptp(V,axis=0).round(4),V.min(0).round(3),V.max(0).round(3))
INFO=dict(mirror=MIR,windscreen=screen_grid(),handle=[-.915,.905,.03],pivots=PIV,pane=sinking(),hinge=[.90,.60,-.895],plates=[dict(center=[0,.496,-2.240],size=[.52,.11],tilt=2.9,face=-1),dict(center=[0,.762,2.200],size=[.52,.11],tilt=-10.,face=1)],
 ends=[float(V[:,2].min()),float(V[:,2].max())])
json.dump(INFO,open(WORK/'body.json','w')); pickle.dump(dict(H),open(WORK/'body.pkl','wb')); print({f'{a}_{b}':sum(len(m[2]) for m in q) for (a,b),q in H.items()})

