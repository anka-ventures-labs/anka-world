"""Every panel, gap, lamp, pane and trim of the outside. mesh() gives {(part, finish): [(v, n, f), ...]} for the whole car."""
import json,sys,numpy as np,tools_path,plan,skins,traces as TR,wheel
import shapely,shapely.geometry as sg,shapely.ops as so
from shapely import affinity
from tools.vehicles import panels as p, shapes as sh
from tools.vehicles.photos import Camera,dense
from skins import L,M,cams,END
G={}
def put(part,finish,*ms,both=True):
    for m in ms:
        if m is None: continue
        v,n,f=m[:3]; v,n=np.array(v,float),np.array(n,float); n[(np.abs(v[:,0])<.0014)&(np.abs(n[:,0])<.4),0]=0      # square to the middle: its mirror image goes on
        v[np.abs(v[:,0])<.0014,0]=0; G.setdefault((part,finish),[]).append((v,n,f))
        if both: G[part,finish].append(sh.mirror((v,n,f)))
W=skins.wrap(); H=skins.hood(W); K=skins.canopy(W); Q=skins.screen(); B=skins.back(); T1,T2,sedge,slip,slow=skins.spoiler(K)
FW,FH,FK,FQ,FB,F1=[p.Flat(s) for s in (W,H,K,Q,B,T1)]
import leans; W,FW,CREASES,SHELF=leans.pressed(W)      # bonnet and canopy were made from the smooth sheet, whose edges the creases leave alone
def ray(view,k,*q,sheet=W,flat=FW,closed=False,h=.006,ang=32,smooth=True):
    """Pixels of one photograph, read from crop k, on a sheet; a photograph of the left side is seen in the mirror."""
    c=cams[view]; px=np.array(TR.c(k,*q),float); o,d=c.place.copy(),c.sight(px)
    if view in LEFT: o=o*[-1,1,1]; d=d*[-1,1,1]
    a=p.lay(o,d,sheet,flat); 
    return p.curve(a,ang=ang,h=h,closed=closed) if smooth else a
LEFT={'b2','a3','h3','b3','t2'}
def on(k,ext=0.,sheet=W,flat=FW,keep=None,smooth=.05,line=None):
    q=(L[k] if line is None else np.asarray(line)).copy(); q[:,0]=np.abs(q[:,0]); q=q if keep is None else q[keep(q)]
    a=p.on(sheet,flat,q,ext=0); a=p.smooth(a,smooth) if smooth else a
    if ext:
        for e in (0,-1):
            t=a[e]-a[(12 if e==0 else -13)]; t/=np.linalg.norm(t); a=np.vstack([a[0]+t*ext,a]) if e==0 else np.vstack([a,a[-1]+t*ext])
    return a
mid=lambda k:(lambda q:q)   # keeps names short below
def half(k): return skins.smoothline(skins.right(k),40,6)
def flatten(P): u,v,_=W.foot(P); return FW.to(u,v)
pan=lambda poly,gap=.004,**k:p.cut(W,FW,poly,gap=gap,**{'along':CREASES,**k})
# --- lines on the wrap
top=FW.pv[-1]; right_=FW.pu[-1]
ln={}
ln['fd']=np.vstack([on('fd',.03)]); ln['sp']=on('sp',.03); ln['rd']=on('rd',.02); ln['dl']=on('dl',.0)
for k in('fd','sp','rd'):           # carry a seam on to the edge of the sheet
    a=ln[k]; i=int(np.argmax(a[:,1])); a=a if i>len(a)/2 else a[::-1]; ln[k]=np.vstack([a,[a[-1][0],top+.02]])
ln['ra']=on('ra',.0,smooth=.04); ln['fa']=on('fa',.0,smooth=.04); ln['fl']=on('fl',.01); ln['rl']=on('rl',.01)
E_=lambda a,b:np.array([a,b],float)
fa,ra=ln['fa'],ln['ra']; dl=ln['dl']; dl=dl if dl[0,0]<dl[-1,0] else dl[::-1]; fa=fa if fa[0,0]>fa[-1,0] else fa[::-1]; ra=ra if ra[0,0]<ra[-1,0] else ra[::-1]
fa[0]=dl[0]; ra[0]=dl[-1]
bot=-.02
# wheel openings: an ellipse through the traced edge, drawn down to the bottom
def opening(k):
    a=on(k,.0,smooth=.05); a=a if a[0,0]<a[-1,0] else a[::-1]; return np.vstack([[a[0,0]-.004,bot],a,[a[-1,0]+.004,bot]])
fo,ro=opening('fo'),opening('ro')
tu=on('tu',.0,line=np.vstack([half('tu')]) if False else None,smooth=.03); tl=on('tl',.0,smooth=.03)
F5,F4,HR,A2=TR.T5F,TR.A4F,TR.H3R,TR.A2L
X=right_; ext=lambda a,e0=0,e1=0:np.vstack([a[:1]-(a[6]-a[0])/np.linalg.norm(a[6]-a[0])*e0,a,a[-1:]+(a[-1]-a[-7])/np.linalg.norm(a[-1]-a[-7])*e1])
asc=lambda a:a if a[0,0]<a[-1,0] else a[::-1]
# front: the seam under the lamp, the nose panel, the seam above the lip
ll=asc(on('ll',0,smooth=.04)); ph=asc(on('ph',0,keep=lambda q:q[:,0]>.004,smooth=.03,line=np.c_[np.abs(L['ph'][:,0]),L['ph'][:,1:]][L['ph'][:,0]>.0])); lp=asc(on('lp',0,smooth=.05))
ph=np.vstack([[0,ph[0,1]],ph]); corner=(ph[-1]+ll[0])/2; ph[-1]=corner; ll[0]=corner; fl=ln['fl']; fl=fl if fl[0,1]>fl[-1,1] else fl[::-1]
hc=np.array([ll[-1][0]+.012,top]); ll=np.vstack([ll,hc]); fl=np.vstack([hc,fl[fl[:,1]<top-.012]])
i=np.argmin(np.linalg.norm(fa-fl[-1],axis=1)); fl=np.vstack([fl[:-2],fa[i]])
fa2=ext(fa,0,.0); lp=np.vstack([lp,[fa[-1][0]+.0,fa[-1][1]-.13]]); fa2=np.vstack([fa,lp[-1]])
# intake: from the nose's foot down to the lip
ik=ray('t5',F5,(585,862),(610,815),(640,770),(668,717),(700,688),(760,676),(850,667),(1000,649),smooth=False)
ik=p.curve(np.vstack([[ik[0][0]+.005,bot],[ik[0][0]+.004,ik[0][1]-.04],ik[:-1],[0,ik[-2][1]+.006]]),ang=28)
bl_=[(1296,792)]
# rear
tg=on('tg',0,keep=lambda q:q[:,1]<1.243,smooth=.03); tg=tg if tg[0,1]>tg[-1,1] else tg[::-1]; tg=np.vstack([[tg[0,0],top+.01],tg])
tb=asc(on('tb',0,keep=lambda q:q[:,0]>.01,smooth=.05)); tb=np.vstack([tb,[X+.01,tb[-1][1]]]); tb[:,1]=np.maximum(tb[:,1],np.interp(tb[:,0],SHELF[:,0],SHELF[:,1],left=0)+.005)      # the tailgate ends above the shelf, not on it
j=np.argmin(tg[:,1]); c0=tg[-1]; tb=tb[tb[:,0]>c0[0]+.03]; tgb=np.vstack([tg,c0+(tb[0]-c0)*.5+[0,-.004],tb])
rb=asc(on('rb',0,keep=lambda q:q[:,0]>.01,smooth=.05)); rb=np.vstack([ra[-1]+[0,-.004],rb[rb[:,0]>ra[-1][0]+.04],[X+.01,rb[-1][1]]]); ra2=np.vstack([ra,rb[0]])
tu,tl=asc(tu),asc(tl); tip=(tu[0]+tl[0])/2; tu[0]=tl[0]=tip
rl=ln['rl']; rl=rl if rl[0,1]>rl[-1,1] else rl[::-1]; i=np.argmin(np.linalg.norm(ra-rl[-1],axis=1)); rl=np.vstack([tip,rl[(rl[:,1]<tip[1]-.01)][:-2],ra[i]])
# the lamp band across the tailgate dips round the badge
yb=tl[-1][1]; bx=lambda x:FW.to(np.array([END-x]),np.array([.5]))[0][0]
dip=ray('h3',HR,(1290,580),(1323,577),(1332,585),(1345,598),(1360,602),(1385,602),smooth=False)
tl2=np.vstack([tl[tl[:,0]<bx(.235)],p.curve(np.array([(bx(.215),yb),(bx(.18),yb-.004),(bx(.152),yb-.022),(bx(.122),yb-.050),(bx(.10),yb-.060),(bx(.05),yb-.061),(X,yb-.061)]),ang=60)]); tu2=np.vstack([tu[tu[:,0]<X-.02],[X,tu[-1][1]]])
sill=np.array([(fo[-1][0]-.05,.045),(ro[0][0]+.05,.045)])
fr=[np.array(q,float) for q in ([(0,0),(X,0)],[(X,0),(X,top)],[(X,top),(0,top)],[(0,top),(0,0)])]
low=lambda a:np.vstack([a,[a[-1][0],-.01]]) if a[-1][1]<a[0][1] else np.vstack([[a[0][0],-.01],a])
_q=tgb.copy(); _i=np.argmin(np.linalg.norm(_q-c0,axis=1)); _s=p.smooth(_q,.030); tgb=np.vstack([_q[:1],_s,_q[-1:]])
allw=fr+[ln['fd'],ln['sp'],ln['rd'],dl,fa2,ra2,fo,ro,ll,ph,lp,fl,ik,tgb,rb,tl2,tu2,rl]
faces=p.faces(allw); pick=lambda *q:p.face(faces,*q)
def names():
    c=lambda a,b:tuple((np.asarray(a)+np.asarray(b))/2)
    fx=fa[len(fa)//2]
    return dict(fender=(fx[0]+.03,top-.10),doorf=(ln['sp'][5][0]-.4,.5),doorr=(ln['sp'][5][0]+.4,.5),quarter=(tip[0]-.10,top-.12),nose=(.15,top-.18),corner=(ll[-1][0]-.15,.42),lip=(ik[0][0]+.12,.05),intake=(.1,.12),lampf=(ll[-1][0]-.18,top-.05),
      gatetop=(X-.3,top-.03),tail=(X-.4,tu2[-1][1]-.03),gate=(X-.3,tb[-1][1]+.12),bumper=(tgb[0][0]-.15,.42),apron=(X-.3,rb[-1][1]-.1),rocker=(ln['sp'][5][0]-.4,.08))

def Y(u,y):
    """The flat place at a way round and a height."""
    v=np.linspace(0,1,70); h=W.eval(np.full(70,float(np.clip(u,0,END))),v)[:,1]; return np.array([np.interp(u,W.gu,FW.pu),np.interp(np.interp(y,np.maximum.accumulate(h),v),W.gv,FW.pv)])
def field_bot(u): return float(skins.field.BOT(np.clip(u,0,END)))
poly=lambda a:p.big(sg.Polygon(a).buffer(0))
def smoothstep(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def snap(P,s=None,f=None):
    """A shape's points beside the car's middle, laid on it, so that its mirror image goes on without a rim."""
    f=f or FW; w,t=f.pu[-1],f.pv[-1]; ax=sorted({(a,float(c)) for a,c in f.sym})
    def g(x,y,z=None):
        q=[np.array(x,float),np.array(y,float)]
        for a,c in ax: q[a]=np.where(np.abs(q[a]-c)<.003,c,q[a])
        return tuple(map(tuple,q))
    from shapely.ops import transform
    return transform(g,P)
def raised(P,h,finish,part='body',both=True,radius=.0015,cell=.02,s=W,f=FW,step=.006,depth=.004,inset=None):
    """A piece that stands h metres out of the body."""
    P=snap(P,s,f); REC.append((finish,P,s,f,(-h if inset is None else inset),both)); a=[P] if P.geom_type=='Polygon' else list(P.geoms)
    for g in a:
        if g.area>2e-6: put(part,finish,p.panel(s,f,np.array(g.exterior.coords)[:-1],[np.array(q.coords)[:-1] for q in g.interiors],gap=0,cell=cell,step=step,radius=radius,depth=depth,inset=(-h if inset is None else inset)),both=both)
def strip(a,w): return sg.LineString(a).buffer(w/2,cap_style=2,join_style=1)
REC=[]      # (finish, piece, sheet, flat, how deep, both sides): what the far copy is made of
def skinp(poly_,finish='paint',gap=.0045,both=True,**k):
    w=[]; poly_=snap(poly_); REC.append((finish,poly_,W,FW,k.get('inset',0.),both)); put('body',finish,pan(poly_,gap,walls=w,**k),both=both); put('body','within',*w,both=both)

# ---- the front
inner=ray('t5',F5,(632,320),(700,240),(688,186),(684,150),smooth=False); inner[0]=corner; inner[-1][1]=top+.01
bf_low=ray('t5',F5,(700,240),(722,240),(960,240),(990,262),(1010,300),(1045,345),(1078,386),smooth=False); cy=float(bf_low[-1][1])
lampP=poly(np.vstack([inner,[[hc[0]+.1,top+.01]],[[hc[0]+.02,top]],ll[::-1]]))
nose=pick(names()['nose']).union(lampP).difference(lampP); nose=p.big(nose); lampf=p.big(pick(names()['nose']).union(pick(names()['lampf'])).intersection(lampP))
bf=poly(np.vstack([[inner[1]],bf_low[1:],[[0,cy-.004]],[[0,top+.02]],[[inner[2][0],top+.02]],[inner[2]]])).intersection(nose.buffer(.001))
pk=ray('t5',F5,(724,244),(690,300),(684,328),(692,348),(720,369),(900,371),(1058,383),(1036,346),(1000,288),(966,244),smooth=False); pk=p.rnd(poly(pk),.006)
nosep=nose.difference(bf).difference(pk).buffer(-.0001)
nosep=p.big(nosep)

skinp(nosep,gap=.004,cell=.012)
raised(bf.difference(pk).buffer(-.001),.0,'black')
floor_y=pk.bounds[1]; pky=pk.bounds[3]-pk.bounds[1]
low_=pk.intersection(sg.box(-1,floor_y-.01,9,floor_y+pky*.40)); up_=pk.intersection(sg.box(-1,floor_y+pky*.40,9,9))
ramp=lambda q:.003+.075*np.clip((q[:,1]-floor_y)/(pky*.40),0,1)**.8
put('body','paint',p.panel(W,FW,np.array(p.big(low_).exterior.coords)[:-1],gap=0,cell=.012,step=.008,radius=.001,depth=.001,inset=ramp))
raised(p.big(up_),0,'within',inset=.078)
# the light bar runs from the lamps down into the V
bar=ray('t5',F5,(700,205),(880,208),(975,209),(1003,226),(1028,262),(1064,320),ang=60,smooth=False); bar=p.curve(bar,ang=60,h=.004)
raised(strip(bar,.030),.004,'chrome',radius=.004,cell=.012); raised(strip(bar[:-2],.013),.0085,'drl',radius=.002,cell=.012)
def vee(end,y1,y0,t=.017,w=.052,h=.012,finish='chrome',front=True):
    q=[(w,y1),(w-t,y1-.004),(0.0,y0+.036),(0,y0),(.010,y0+.012)]
    P=poly([Y(end+x if front else END-x,y) for x,y in q]); raised(P,h,finish,radius=.003,cell=.01,step=.004)
vee(0,.940,.838)
# headlamp: a black tray with a light strip along its top and two square lenses, behind a clear cover
LP=p.big(lampf.buffer(-.003)); 
raised(LP,0,'lampbed',inset=.030,cell=.02); 
HL=(.36,1150,540); hl=lambda *q:poly(ray('t5',HL,*q,smooth=False)); LQ=LP.buffer(-.004)
raised(hl((60,102),(130,100),(170,122),(560,167),(960,216),(1360,250),(1372,310),(960,275),(560,222),(200,190),(115,165)).intersection(LQ),0,'drl',inset=.008,cell=.012,depth=.012)
raised(hl((200,193),(560,226),(960,279),(1372,314),(1372,338),(960,302),(560,247),(232,216)).intersection(LQ),0,'satin',inset=.015,cell=.014,depth=.006)
for ring,lens in ((((345,262),(372,270),(500,272),(512,300),(506,350),(480,364),(345,357),(338,310)),((377,287),(484,282),(494,315),(486,349),(382,344),(367,315))),
                  (((868,328),(892,336),(1010,322),(1027,370),(1016,432),(990,442),(890,452),(856,400)),((902,347),(998,337),(1008,380),(998,424),(907,436),(887,390)))):
    R_,B_=p.rnd(hl(*ring),.004),p.rnd(hl(*lens),.006); raised(R_.difference(B_),0,'chrome',inset=.012,cell=.01,step=.004,depth=.016); raised(B_.buffer(.001),0,'beam',inset=.020,cell=.01,step=.004)
for x0_,x1_,y_ in ((205,250,270),(212,250,284),(222,250,298),(545,602,270),(545,592,284),(545,582,298),(545,570,311),(725,768,335),(711,761,352),(698,760,369),(684,758,386),(1055,1210,337),(1055,1190,354),(1055,1170,370),(1055,1150,386)):
    raised(hl((x0_,y_-3),(x1_,y_-3),(x1_,y_+3),(x0_,y_+3)).intersection(LQ),0,'satin',inset=.016,cell=.02,step=.01,radius=.0008,depth=.002)
raised(LP,-.0005,'lens',radius=.003,cell=.014)
# bumper corner, with the hollowed face between the nose and the upright slit
slit=p.rnd(poly(ray('t5',F5,(209,399),(220,401),(218,480),(214,560),(207,680),(203,742),(193,753),(182,745),(179,680),(182,560),(190,470),(200,420),smooth=False)),.003)
hol=poly(ray('t5',F5,(219,398),(236,380),(300,374),(450,381),(560,389),(655,400),(720,520),(640,768),(612,826),(400,801),(240,786),(196,766),(207,680),(215,560),(219,480),smooth=False))
import shapely.prepared
sd=wheel.w.inside_by(hol.union(slit.buffer(.004)).buffer(.0005)); x1=slit.centroid.x; x0=float(poly([(0,0),(0,1),(1,1)]).centroid.x*0+corner[0]-.10)
hollow=lambda q:.040*smoothstep(sd(q)/.045)*np.clip((q[:,0]-x0)/(x1-x0),0,1)**1.1*(q[:,0]<x1+.03)
cp=pick(names()['corner']).union(pick(names()['lip'])); lipline=np.vstack([lp,[fo[0]+[.05,lp[-1][1]]]]) if False else lp
cut_=sg.LineString(np.vstack([[ik[3]+[-.03,0]],lp])).buffer(.0001); parts=[g for g in (cp.difference(cut_).geoms if hasattr(cp.difference(cut_),'geoms') else [cp.difference(cut_)]) if g.area>.004]
parts=sorted(parts,key=lambda g:-g.centroid.y); print('corner pieces',[round(g.area,3) for g in parts])
skinp(parts[0].difference(slit),cell=.0075,inset=hollow,gap=.003); raised(slit,0,'within',inset=.05)
lipP=so.unary_union([g.buffer(.0002) for g in parts[1:]]) if len(parts)>1 else None
# lip: painted, with a chrome-edged slot and the low lamp
slot=poly(ray('t5',F5,(448,913),(500,926),(640,928),(800,906),(900,889),(957,881),(957,862),(945,849),(900,852),(750,870),(600,886),(530,892),smooth=False)); lowl=poly(ray('t5',F5,(148,888),(190,871),(300,876),(472,886),(442,911),(300,914),(180,909),smooth=False))
arc_=poly(ray('t5',F5,(448,935),(640,948),(900,905),(985,885),(1000,870),(975,842),(940,822),(900,820),(700,846),(585,862),(500,880),smooth=False))
lipP=lipP.union(arc_) if lipP is not None else arc_
IK=pick(names()['intake']).difference(arc_); holes_=slot.union(lowl)
for g in (lipP.geoms if hasattr(lipP,'geoms') else [lipP]):
    if g.area>.002: skinp(g.difference(holes_),cell=.012,gap=.002)
raised(slot,0,'within',inset=.035); 
ring_=slot.buffer(.004).difference(slot.buffer(-.007)); raised(ring_,.004,'chrome',radius=.002,cell=.012,step=.004)
raised(lowl,0,'lampbed',inset=.012); tl_=lowl.centroid; b=lowl.bounds
raised(lowl.intersection(sg.box(b[0]+(b[2]-b[0])*.62,0,9,9)).buffer(-.005),0,'turn-fr',inset=.004,both=False); raised(lowl.intersection(sg.box(0,0,b[0]+(b[2]-b[0])*.58,9)).buffer(-.008),0,'drl',inset=.004); raised(lowl.buffer(-.0005),-.0005,'lens',cell=.02)
g=G['body','turn-fr'][-1]; put('body','turn-fl',sh.mirror(g),both=False)
# intake
chin=[plan_u for plan_u in np.linspace(0,.72,24)]; chin=poly(np.vstack([[Y(a,field_bot(a)) for a in chin],[Y(a,field_bot(a)+.020) for a in chin[::-1]]])); raised(chin,.010,'paint',radius=.003,cell=.014,inset=lambda q:-.010*smoothstep((FW.to(np.array([.72]),np.array([0.]))[0][0]-q[:,0])/.14))
raised(p.big(IK),0,'within',inset=.055,cell=.03)
x_,y0_,_,y1_=p.big(IK).bounds
for t in (.30,.52,.74): raised(p.big(IK).intersection(sg.box(-1,y0_+(y1_-y0_)*t,9,y0_+(y1_-y0_)*t+.012)),0,'trim',inset=.022,cell=.03,depth=.02)
raised(p.big(IK).intersection(sg.box(-1,y1_-.055,9,9)).buffer(-.003),0,'black',inset=.006,cell=.03)
radar=poly([Y(0,.50),Y(.105,.50),Y(.085,.415),Y(.055,.395),Y(0,.392)]); raised(radar,-.002,'black',radius=.003,depth=.03)
hz=float(W.eval(*FW.back(np.array([Y(0,.562)])))[0][2]); put('body','trim',sh.face(sh.plate(sg.box(-.25,-.046,.25,.046).buffer(-.01).buffer(.01),lambda q,h:np.c_[-q[:,0],.562+q[:,1],hz-.012-np.asarray(h)*np.ones(len(q))],.05,r=.003),(0,.562,-6)),both=False)
# ---- side
fender=pick(names()['fender'])
fuel=np.vstack([ray('b2',TR.B2F,(1310,322),(1283,345),(1275,400),(1277,450),(1300,495),(1350,522),(1400,535),(1480,540),smooth=False),ray('b2',TR.B2M,(160,858),(195,838),(208,800),(212,740),(212,690),(200,665),(165,648),(60,640),smooth=False)]); fuel=p.rnd(poly(fuel),.02)
skinp(fender,both=False); REC[-1]=(*REC[-1][:5],True); m=G['body','paint'].pop(); w_=G['body','within'].pop(); G['body','paint'].append(m); G['body','within'].append(w_)
w_=[]; q1=pan(fender.difference(fuel),.0045,walls=w_); q2=pan(fuel,.0035,walls=w_); put('body','paint',sh.mirror(q1),sh.mirror(q2),both=False); put('body','within',*[sh.mirror(a) for a in w_],both=False)
for n in ('doorf','doorr','quarter'): skinp(pick(names()[n]),cell=.014)
below=pick(names()['rocker']); apron=pick(names()['apron'])
band=lambda a,b:poly(np.vstack([a,b[::-1]]))
print('div',rb[0],ro[-2],below.equals(apron)); rest=below if below.equals(apron) else below.union(apron)
div=sg.LineString(np.vstack([rb[0]+[.03,.012],[ro[-2][0]-.10,rb[0][1]-.03]])).buffer(.0001); rest=rest.difference(div); rest=sorted(rest.geoms,key=lambda g:-g.area) if hasattr(rest,'geoms') else [rest]
for g in rest:
    if g.contains(sg.Point(names()['apron'])): apron=g
    elif g.contains(sg.Point(names()['rocker'])): rocker=g
# arches and sill in one, the sill dark under the strip as the running board hides it
skinp(rocker,cell=.012,gap=.003)
st=np.vstack([ray('b2',TR.B2M,(368,1368),(425,1340),(1404,1254),smooth=False),ray('b2',TR.B2R,(440,1037),(500,1042),(590,1060),(597,1068),(585,1083),(300,1103),smooth=False),ray('b2',TR.B2M,(1404,1310),(385,1387),smooth=False)]); st=poly(st)
sx=float(np.interp(st.centroid.y,ln['sp'][::-1,1] if ln['sp'][0,1]>ln['sp'][-1,1] else ln['sp'][:,1],ln['sp'][::-1,0] if ln['sp'][0,1]>ln['sp'][-1,1] else ln['sp'][:,0]))
raised(st.difference(sg.box(sx-.002,-1,sx+.002,9)),.008,'satin',radius=.004,cell=.02)
mk=poly(np.vstack([ray('b2',TR.B2F,(467,812),(523,806),(478,885),(462,940),(448,1004),(414,1007),(430,920),(445,862),smooth=False)])); raised(mk,.003,'marker')
for k_,a in (('b2',ray('b2',TR.B2M,(1198,692),(1206,678),(1218,673),(1330,666),(1348,656),(1368,650),(1386,655),(1398,672),(1386,690),(1300,694),smooth=False)),('b2',ray('b2',TR.B2R,(693,512),(702,499),(800,496),(815,486),(832,482),(844,488),(853,505),(840,515),(760,518),smooth=False))): raised(p.rnd(poly(a),.003),.007,'satin',radius=.004,cell=.012,step=.005)
# ---- rear
gt=pick(names()['gatetop']); skinp(gt); 
lampr=p.faces(allw); tail_=pick(names()['tail']); side_=p.face(faces,(tip[0]+.12,(tu2[len(tu2)//4][1]+tl2[len(tl2)//4][1])/2))
raised(tail_.buffer(-.0015),-.002,'lampred',cell=.014); raised(side_.buffer(-.0015),-.002,'lampred',cell=.014)
gate=pick(names()['gate'])
# The face above the number plate breaks at one line; below it the gate steps in as a trapezoid, and beside that a sloping facet goes
# in to the same lower face. Corners read in two photographs. The smooth sheet knows only the average of this, so the faces are laid beside it.
YT,YL,XT,XL=.918,.824,.295,.385
gz=skins.curve; xs_=lambda q:END-np.interp(q[:,0],FW.pu,W.gu)
def hgt_(q): u,v=FW.back(q); return W.eval(u,v)[:,1]
P1=gz([(-.1,-.006),(0,-.006),(.2,-.003),(.4,.005),(.55,.018),(.72,.032)]); P2=gz([(-.1,-.052),(0,-.052),(.2,-.053),(.4,-.044),(.55,-.020),(.72,.026)])
def aim(q,inner=False):
    x=np.maximum(xs_(q),0); y=hgt_(q); u=END-x; f=lambda y_:W.F(u,np.full(len(u),y_) if np.isscalar(y_) else y_); yb0=np.interp(q[:,0],tgb[:,0],[0]*len(tgb)) if False else np.full(len(q),.722)
    lo=f(.722); up=f(1.045); a1,a2=P1(x),P2(x); d=np.where(y>YT,a1+(up-a1)*np.clip((y-YT)/(1.045-YT),0,1),np.where(y>YL,a2+(a1-a2)*(y-YL)/(YT-YL),lo+(a2-lo)*np.clip((y-.722)/(YL-.722),0,1)))
    if inner: d=np.where(y>YL,a2+.010*(y-YL)/(YT-YL),d)
    w=smoothstep((.675-x)/.09)*np.where(y>1.045,0,1)*np.where(y<.722,0,1); return (W.F(u,y)-d)*w
def gapped(poly_,gap,radius=.0025):
    q=poly_
    for ax,c in FW.sym: q=so.unary_union([q.buffer(1e-5),affinity.scale(poly_,-1,1,origin=(c,0)).buffer(1e-5)]) if ax==0 and min(abs(poly_.bounds[0]-c),abs(poly_.bounds[2]-c))<.003 else q
    return p.big(q.buffer(-gap/2-.8*radius,join_style='mitre',mitre_limit=3).intersection(sg.box(0,0,X,top)))
GP=snap(gapped(snap(gate),.0045)); U=np.linspace(END-.72,END,60); lv=lambda y,x0,x1:np.array([Y(END-x,y) for x in np.linspace(x0,x1,max(3,int(abs(x1-x0)/.02)+2))])
topw=lv(YT,0,XT); diag=np.array([Y(END-XT,YT),Y(END-XL,YL)]); opens=[lv(YT,XT,.75),lv(YL,0,XL),lv(YL,XL,.75),np.array([Y(END-XT,YT),Y(END-XT,1.25)]),np.array([Y(END-XL,YL),Y(END-XL,.60)])]
GF=[f for f in p.faces([np.array(GP.exterior.coords),topw,diag,*opens]) if GP.buffer(1e-4).contains(f.representative_point()) and f.area>1e-4]
free=sg.MultiLineString([sg.LineString(a) for a in opens]); dpt=sg.Point(Y(END-.1,(YT+YL)/2)); print('gate pieces',[round(f.area,4) for f in GF])
aim.keep=True; floor=lambda q:aim(q,True); floor.keep=True
for f in GF:
    f=snap(f); deep=f.contains(dpt); ins=floor if deep else aim; w_=[]
    m=p.panel(W,FW,np.array(f.exterior.coords)[:-1],gap=0,cell=.012,step=.006,radius=.0022,depth=.050 if not deep else .004,inset=ins,open=lambda q:shapely.distance(shapely.points(q),free)<2.5e-4,walls=w_)
    put('body','paint',m); REC.append(('paint',f,W,FW,ins,True))
    for a in w_:        # the step round the number plate is painted, a shut line is dark
        c=a[0][a[2]].mean(1); st=(np.abs(c[:,0])<XL+.012)&(c[:,1]>YL-.004)&(c[:,1]<YT+.012); put('body','paint',(a[0],a[1],a[2][st])); put('body','within',(a[0],a[1],a[2][~st]))
skinp(pick(names()['bumper']),cell=.013)
cs=poly(ray('h3',HR,(805,1160),(860,1125),(920,1103),(1000,1090),(1100,1070),(1200,1040),(1300,1000),(1380,957),(1384,972),(1300,1016),(1200,1056),(1150,1075),(1120,1100),(1060,1150),(1000,1167),(830,1181),(812,1174),smooth=False))
e_=cs.bounds; ych=[q for q in cs.exterior.coords if q[0]>e_[2]-.02]; ya,yb_=min(q[1] for q in ych),max(q[1] for q in ych); cs=cs.union(sg.box(e_[2]-.012,ya,X+.01,yb_)).buffer(.001).buffer(-.001).intersection(sg.box(0,0,X,9))
rf=poly(ray('h3',HR,(848,1168),(900,1140),(1000,1115),(1080,1103),(1062,1130),(1030,1148),(950,1161),smooth=False))
dark=p.big(rf.buffer(.012,join_style=2).intersection(cs.buffer(-.0105)).union(rf)); ap=apron.difference(dark); skinp(p.big(ap),cell=.013,gap=.003)
raised(cs.union(dark.buffer(.012)).difference(dark),.007,'satin',radius=.0055,cell=.010,step=.005); raised(dark.buffer(.002),0,'lampred',inset=.006,cell=.012); raised(rf.buffer(-.002),0,'reflector',inset=.0035,depth=.003)
sl_=ray('a2',A2,(1190,618),(1160,636),(1100,652),(1000,667),(834,682),(834,661),(1000,648),(1100,632),smooth=False); sl_[4:6,0]=X; raised(poly(sl_),-.0,'within',inset=-.0015,depth=.002,cell=.02)
stripe=ray('h3',HR,(604,512),(640,507),(700,514),(830,522),(980,528),(1100,523),(1250,516),(1300,514),smooth=False)
bump_=np.array([(bx(.215),yb+.030),(bx(.19),yb+.022),(bx(.160),yb-.008),(bx(.135),yb-.044)]); stp=np.vstack([stripe[stripe[:,0]<bx(.25)],bump_]); stp=p.smooth(p.curve(stp,ang=70),.022)
raised(strip(stp,.008),.0005,'tail',radius=.001,cell=.01,step=.005,depth=.003)
for a,fin in ((((562,552),(608,520),(690,529),(726,566),(640,566)),'brake'),(((790,538),(982,543),(982,578),(840,580),(806,570)),'brake'),(((1000,546),(1062,545),(1078,560),(1072,580),(1000,582)),'brake'),(((1068,543),(1146,543),(1142,555),(1082,557)),'reverse')): raised(poly(ray('h3',HR,*a,smooth=False)),.0002,fin,depth=.002,cell=.012)
r_=poly(ray('h3',HR,(720,532),(780,536),(800,572),(740,568),smooth=False)); raised(r_,.0002,'turn-rr',depth=.002,both=False); put('body','turn-rl',sh.mirror(G['body','turn-rr'][-1]),both=False)
vee(0,1.131,1.033,h=.010,front=False,w=.049)
# VF9 at the right of the tailgate
B9=ray('a2',A2,(1282,421),(1367,413),(1365,382),(1286,390),smooth=False); org,eu,ev=B9[0],B9[1]-B9[0],B9[3]-B9[0]
ST=lambda pts,w=.17,close=False:sg.LineString(pts+([pts[0]] if close else [])).buffer(w/2,cap_style=2,join_style=1 if close else 2,quad_segs=4)
V_=ST([(.06,1.0),(.30,.06),(.66,1.0)]).intersection(sg.box(-1,0,9,1)); F_=so.unary_union([ST([(.86,0),(1.00,.62),(1.09,.86),(1.20,.915),(1.62,.915)]),ST([(1.00,.50),(1.46,.50)])]).intersection(sg.box(-1,0,9,1))
N_=so.unary_union([p.rnd(sg.Polygon([(1.86,1.0),(2.50,1.0),(2.40,.40),(1.72,.40)]),.10).difference(p.rnd(sg.Polygon([(1.97,.83),(2.32,.83),(2.27,.57),(1.90,.57)]),.05)),ST([(2.405,.72),(2.33,.24),(2.24,.085),(1.72,.085)])]).intersection(sg.box(-1,0,9,1))
h9=np.linalg.norm(ev); ex=eu/np.linalg.norm(eu)*h9; dx=np.linalg.norm(eu)/2.56/h9
for g_ in (V_,F_,N_): raised(affinity.affine_transform(g_,[ex[0]*dx,ev[0],ex[1]*dx,ev[1],org[0],org[1]]),.0045,'badge',both=False,radius=.0008,cell=.006,step=.0025,inset=lambda q:aim(q)-.0045)
# ---- bonnet: one panel, with the two folds that run back from the badge
from tools.vehicles.crease import Creased
h_=lambda x,z:FH.to(*[np.array([a]) for a in (lambda f:(f[0][0],f[1][0]))(H.foot(np.array([[x,1.1,z]])))])[0]
fold=lambda pts,high,wide:dict(line=np.array([h_(*q) for q in pts]),high=high,wide=wide,sharp=.03)
HC=Creased(H,[fold([(.245,-2.16),(.27,-1.95),(.33,-1.7),(.40,-1.4),(.45,-1.25)],np.array([0,.005,.007,.005,0]),(.18,.12))])
FHC=p.Flat(HC); full=sg.box(0,0,FH.pu[-1],FH.pv[-1]); REC.append(('paint',full,H,FH,0.,True)); w_=[]; put('body','paint',p.cut(HC,FHC,full,gap=.007,cell=.02,walls=w_)); put('body','within',*w_)
# ---- windows and roof on the canopy
RK=lambda view,k,*q:ray(view,k,*q,sheet=K,flat=FK,smooth=False)
ka=FK.pu[-1]; kb=FK.pv[-1]
def onK(q): u,v,_=K.foot(np.asarray(q)); return FK.to(u,v)
dt,qt,bt,qb=[(lambda q:q*[1,1,1])(np.c_[np.abs(L[k][:,0]),L[k][:,1:]]) for k in ('dt','qt','bt','qb')]
topl=np.vstack([dt[dt[:,1]>1.45],qt[qt[:,2]>1.42]]); topl=topl[np.argsort(topl[:,2])]; topl=p.smooth(onK(topl)[2:],.035); tl_e=onK(np.array([[.606,1.562,2.0],[.592,1.561,2.06]])); topl=np.vstack([[[-.01,topl[0][1]-.004]],topl,tl_e[:1],[[ka+.01,tl_e[1][1]]]])
# the painted tower between the rear door and the quarter glass
lowt=np.vstack([bt[bt[:,2]>.80],qb[(qb[:,2]>1.42)&(qb[:,2]<2.3)]]); tower=p.smooth(onK(lowt),.03); tower=np.vstack([[tower[0][0]-.02,-.01],tower,[tower[-1][0]+.02,-.01]])
rdk=onK(np.array([[.785,1.38,1.36],[.80,1.34,1.365],[.835,1.27,1.372],[.86,1.236,1.372]])); rdk=np.vstack([rdk,[rdk[-1][0],-.01]])
kf=p.faces([np.array(q,float) for q in ([(0,0),(ka,0)],[(ka,0),(ka,kb)],[(ka,kb),(0,kb)],[(0,kb),(0,0)])]+[topl,tower,rdk])
roofP=p.face(kf,(ka*.5,kb*.8)); dlo=p.face(kf,(ka*.3,.15)).union(p.face(kf,(ka*.88,.15)))
tw=[f for f in kf if not f.equals(roofP) and f.intersection(dlo).area<1e-6 and f.area>.002]; print('tower pieces',[round(f.area,3) for f in tw])
for f in tw: REC.append(('paint',f,K,FK,0.,True)); w_=[]; put('body','paint',p.cut(K,FK,f,gap=.0045,cell=.014,walls=w_)); put('body','within',*w_)
# the roof is black glass behind a painted header, between painted sides
pane_=[]
for z in (-.30,1.72):
    for x in (.0,.49): pane_.append(onK(np.array([[x,1.64,z]]))[0])
sun=p.rnd(poly([pane_[0]+[0,.03],pane_[1],pane_[3],pane_[2]+[0,.03]]),.03).intersection(sg.box(0,0,ka,kb))
REC.append(('paint',roofP.difference(sun),K,FK,0.,True)); w_=[]; put('body','paint',p.cut(K,FK,roofP.difference(sun.buffer(.002)),gap=.003,cell=.018,walls=w_)); put('body','within',*w_)
Kp=lambda P,h,fin,**k:raised(P,h,fin,s=K,f=FK,**k)
Kp(sun,-.001,'black',cell=.03)
fr_=RK('b2',TR.B2M,(1000,142),(1200,150),(1400,166),(1366,500),(1200,512),(1000,518),(760,524),(560,530),(600,500),(700,415),(850,290),(930,215))
re_=RK('b2',TR.B2R,(92,52),(200,60),(320,74),(480,90),(640,98),(690,111),(732,152),(757,322),(738,331),(700,344),(500,354),(300,359),(80,366))
fx_=RK('b2',TR.B2R,(750,160),(790,192),(822,236),(824,260),(797,288),(772,316))
qu_=RK('h3',H3R:=TR.H3R,(262,205),(312,175),(355,140),(405,116),(455,110),(600,113),(770,117),(810,215),(850,300),(884,386),(800,383),(650,375),(500,365),(375,355),(330,335),(300,300),(280,268),(262,240))
panes=[p.rnd(poly(a),r).intersection(dlo.buffer(-.006)) for a,r in ((fr_,.012),(re_,.02),(fx_,.006),(qu_,.02))]
panes=[p.big(a) for a in panes]; Kp(dlo.buffer(-.002).difference(so.unary_union([a.buffer(-.004) for a in panes])),-.001,'black',cell=.02)
for a in panes: Kp(p.big(a),.0012,'tint',cell=.03,radius=.0012,depth=.001)
# a bright line under the side windows, as on the car
belt=np.vstack([onK(bt[(bt[:,2]>-.45)])]); belt=belt[belt[:,0]<tower[2][0]]
belt=np.vstack([[[.10,.006]],[[tower[1][0]-.03,.006]]]); Kp(strip(belt,.009),.003,'satin',radius=.001,cell=.02,step=.01)
emb=onK(np.array([M['dv']]))[0]; eu_=np.array([1.,0]); e1=onK(np.array([M['dv']])+[[-.012,.05,0]])[0]-emb; e1/=np.linalg.norm(e1)
for sgn in(1,-1): Kp(poly([emb,emb+e1*.052+[.020*sgn,0],emb+e1*.050+[.010*sgn,0],emb+e1*.020]),.002,'chrome',radius=.001,cell=.01,step=.004)
# ---- windscreen, pillars, cowl
qa,qb_=FQ.pu[-1],FQ.pv[-1]; qf=sg.box(0,0,qa,qb_)
WS=p.rnd(sg.box(-.2,.055,qa-.04,qb_-.045),.03).intersection(qf); raised(qf.difference(WS.buffer(-.006)),0,'black',s=Q,f=FQ,cell=.05,depth=.006); raised(WS,.001,'windscreen',s=Q,f=FQ,cell=.05,radius=.001,depth=.0005)
v_=np.linspace(0,1,40); wa=Q.eval(np.ones(40),v_)
vk=np.linspace(0,np.interp(kb*0+onK(np.array([[.68,1.581,-.409]]))[0][1],FK.pv,K.gv),40); pa=K.eval(np.zeros(40),vk); mid_=(wa+pa)/2+[.006,.005,-.004]
wi=Q.eval(np.full(40,.965),v_)-Q.frame(np.full(40,.965),v_)[2]*.004; pi_=K.eval(np.full(40,.012),vk)-K.frame(np.full(40,.012),vk)[2]*.004      # under both neighbours, so that no light comes through
put('body','black',sh.face(sh.skin([wi,wa-Q.frame(np.ones(40),v_)[2]*.001,mid_,pa-K.frame(np.zeros(40),vk)[2]*.001,pi_],[1,4,4,1]),(3,1.6,-3)))
u_=np.linspace(0,1,50); he=H.eval(u_,np.ones(50)); qb0=Q.eval(u_,np.zeros(50)); put('body','trim',sh.face(sh.skin([he+[0,-.012,-.02],he+[0,-.016,.012],qb0+[0,-.006,0]],[2,3]),(0,3,-2)))
# from the end of the bonnet to the pillar's foot
# ---- back glass, its strip, the spoiler
ba,bb=FB.pu[-1],FB.pv[-1]; BG=p.rnd(sg.box(-.2,.02,ba-.035,bb*.80),.02).intersection(sg.box(0,0,ba,bb)); raised(sg.box(0,0,ba,bb).difference(BG.buffer(-.006)),0,'black',s=B,f=FB,cell=.05,depth=.006); raised(BG,.001,'tint',s=B,f=FB,cell=.05,radius=.001,depth=.0005)
vk=np.linspace(0,.5,40); ke=K.eval(np.ones(40),vk); be=np.stack([np.interp(ke[:,1],B.eval(np.ones(60),np.linspace(0,1,60))[:,1],B.eval(np.ones(60),np.linspace(0,1,60))[:,i]) for i in range(3)],1); bv=np.interp(ke[:,1],B.eval(np.ones(60),np.linspace(0,1,60))[:,1],np.linspace(0,1,60)); bi=B.eval(np.full(40,.96),bv)-B.frame(np.full(40,.96),bv)[2]*.004; ki=K.eval(np.full(40,.988),vk)-K.frame(np.full(40,.988),vk)[2]*.004
put('body','black',sh.face(sh.skin([ki,ke-K.frame(np.ones(40),vk)[2]*.001,(ke+be)/2+[.004,0,.004],be-B.frame(np.ones(40),bv)[2]*.001,bi],[1,3,3,1]),(4,1.4,5)))
def gridm(s): 
    P=s.P.reshape(*s.shape,3); return sh.grid(P)
put('body','paint',sh.face(gridm(T1),(0,6,2.2))); put('body','black',sh.face(gridm(T2),(0,0,4)))
tt=np.linspace(0,1,80); put('body','paint',sh.face(sh.skin([skins.fn(sedge)(tt),skins.fn(sedge)(tt)+[.002,-.008,.003],skins.fn(slip)(tt)],[2,2]),(0,1.5,6)))
q=skins.fn(sedge)(np.linspace(0,.42,20)); put('body','stop',sh.face(sh.skin([q+[0,-.020,-.004],q+[0,-.034,-.018]],[2]),(0,1.4,6)))
fin=np.array([(1.90,.0),(1.94,.018),(1.99,.040),(2.05,.066),(2.075,.070),(2.082,.055),(2.088,.0)]); ry=lambda z:float(np.interp(z,*(lambda a:(a[:,2],a[:,1]))(K.eval(np.linspace(0,1,80),np.ones(80)))))
zz=np.linspace(1.90,2.088,24); hgt=np.interp(zz,fin[:,0],fin[:,1]); secs=np.stack([np.stack([w*.024*np.interp(z,[1.90,1.96,2.05,2.088],[.15,.9,1,.55]),ry(min(z,2.055))-.004+a*(h+.004),z]) for z,h in zip(zz,hgt) for w,a in ((1,0),(.75,.35),(.4,.75),(.12,1),(0,1.0))]).reshape(24,5,3); put('body','paint',sh.face(sh.grid(secs),(3,1.7,2)))
# roof rails
zr=np.linspace(-.28,1.62,60); xr=np.interp(zr,[-.28,.4,1.0,1.62],[.625,.635,.625,.585]); fo_=K.foot(np.c_[xr,np.full(60,1.62),zr]); base=K.eval(fo_[0],fo_[1]); base[:,1]=np.polyval(np.polyfit(zr,base[:,1],2),zr); lift=.030*np.clip(np.minimum((zr+.28)/.12,(1.62-zr)/.16),0,1)**.6; put('body','black',sh.tube(base+np.c_[0*lift,lift,0*lift],np.array([(-.014,-.012),(.014,-.012),(.015,.004),(.010,.011),(-.010,.011),(-.015,.004)])))
for z in(-.22,.72,1.52): 
    i=np.argmin(np.abs(zr-z)); put('body','black',sh.tube(np.array([base[i]+[0,-.004,0],base[i]+[0,max(lift[i],.01),0]]),sh.oval(.035,.012,10),up=(1,0,0)))
# ---- running board
def atx(view,k,x,*q):
    c=cams[view]; o=c.place*[abs(1),1,1]; d=c.sight(np.array(TR.c(k,*q))); s_=-1 if c.place[0]<0 else 1; o=o*[s_,1,1]; d=d*[s_,1,1]; return o+d*((x-o[0])/d[:,0])[:,None]
rbn=atx('b2',TR.B2M,1.035,(225,1467),(700,1440),(1500,1405)); rbn=np.vstack([rbn,atx('b2',TR.B2R,1.035,(400,1185),(640,1155))]); print('board edge',rbn.round(3).tolist())
z=np.linspace(-1.0,1.08,60); end=np.clip(np.minimum((z+1.0)/.16,(1.08-z)/.12),0,1); xo=.955+.080*np.sin(end*np.pi/2)**.8; yt=np.full(60,.290)
sec=lambda x,y:np.c_[x,y,z]
put('body','tread',sh.face(sh.skin([sec(np.full(60,.90),yt+.006),sec(xo-.012,yt)],[4]),(1,5,0))); put('body','paint',sh.face(sh.skin([sec(xo-.012,yt),sec(xo,yt-.002),sec(xo+.001,yt-.012),sec(xo-.02,yt-.026)],[1,2,1]),(4,.3,0))); put('body','within',sh.face(sh.skin([sec(xo-.02,yt-.026),sec(np.full(60,.86),yt-.045)],[2]),(1,-3,0)))
# ---- mirror
bx_=[atx('b2',TR.B2M,1.03,(512,460),(775,440),(640,373),(690,565),(600,490),(770,520))]; print('mirror at',bx_[0].round(3).tolist())
mx=np.array([.945,.965,1.0,1.045,1.085,1.112,1.124,1.127]); mz0=np.array([-.745,-.800,-.848,-.852,-.822,-.765,-.715,-.68]); mz1=np.array([-.640,-.628,-.620,-.616,-.616,-.620,-.632,-.655]); my0=np.array([1.222,1.206,1.196,1.194,1.198,1.210,1.224,1.240]); my1=np.array([1.288,1.310,1.324,1.327,1.318,1.300,1.284,1.262])
tm=np.linspace(0,1,34); se_=lambda a:skins.PI(np.linspace(0,1,8),a)(tm); th=np.linspace(0,2*np.pi,44,endpoint=False); cc,ss=np.cos(th),np.sin(th); pw=lambda a,k:np.sign(a)*np.abs(a)**k
XX,Z0,Z1,Y0_,Y1_=map(se_,(mx,mz0,mz1,my0,my1)); 
sz=np.where(cc>0,.30,.80)          # square towards the glass, round into the wind
XX=np.r_[XX,XX[-1]]; Z0,Z1,Y0_,Y1_=[np.r_[a,(a[-1]*.01+b[-1]*.99+a[-1]*0) if 0 else (a[-1]+b[-1])/2] for a,b in ((Z0,Z1),(Z1,Z0),(Y0_,Y1_),(Y1_,Y0_))]
P_=np.stack([np.repeat(XX[:,None],44,1),(Y0_+Y1_)[:,None]/2+(Y1_-Y0_)[:,None]/2*pw(ss,.62)[None],(Z0+Z1)[:,None]/2+(Z1-Z0)[:,None]/2*pw(cc,.62)[None]],-1)
v,n,f=sh.grid(P_,closed=True); v,n,f=(v,n,f) if ((v-[1.04,1.26,-.72])*n).sum()>0 else (v,-n,f[:,::-1]); cen=v[f].mean(1); back_=cen[:,2]>-.640; lowr=cen[:,1]<1.213
put('body','paint',(v,n,f[~lowr&~back_])); put('body','black',(v,n,f[lowr|back_])); 
gl=sg.box(-.068,-.050,.062,.050).buffer(-.02).buffer(.02); 
def onz(q,h): return np.c_[1.040+q[:,0],1.262+q[:,1],-.6125+0*np.asarray(h)+np.asarray(h)]
put('body','mirror',sh.face(sh.plate(gl,onz,.004,r=.001),(1.04,1.26,3)))
ang=np.linspace(0,1,16); st_=np.c_[np.interp(ang,[0,.5,.8,1],[1.03,1.10,1.127,1.131]),np.full(16,1.216),np.interp(ang,[0,.5,.8,1],[-.853,-.800,-.72,-.655])]
g=sh.tube(st_,np.array([(-.002,-.008),(.003,-.008),(.004,.008),(-.002,.008)])); put('body','turn-fr',g,both=False); put('body','turn-fl',sh.mirror(g),both=False)
arm=skins.fn([(.845,1.172,-.80),(.90,1.172,-.775),(.96,1.180,-.745),(1.01,1.196,-.725)])(np.linspace(0,1,14)); put('body','black',sh.tube(arm,np.stack([sh.oval(a,b,14) for a,b in zip(np.linspace(.075,.055,14),np.linspace(.014,.022,14))])))
# ---- a dark lining, so that no gap or grille shows daylight through the car
arch=sg.Polygon(np.vstack([fo,fo[:1]])).buffer(.03).union(sg.Polygon(np.vstack([ro,ro[:1]])).buffer(.03))
_l=sg.box(0,0,X,top).difference(arch.union(sg.box(fo[0][0],-1,fo[-1][0],.2)).union(sg.box(ro[0][0],-1,ro[-1][0],.2)))
for g in (_l.geoms if hasattr(_l,"geoms") else [_l]):
    put('body','within',p.bare(W,FW,g,cell=.12,step=.06,inset=lambda q:.10-.075*smoothstep((q[:,1]-top+.16)/.12)))
# ---- wheel houses, floor, wheels
def house(o,z0):
    u,vv=FW.back(np.clip(o[1:-1],[0,.0],[X,top])); e=W.eval(u,vv); e=np.vstack([[e[0][0],.25,e[0][2]],e,[e[-1][0],.25,e[-1][2]]]); i=e*[0,1,1]+[.56,0,0]; e=e-[.018,0,0]; m=sh.grid(np.stack([e,i],1)); m=sh.face(m,(.8,.35,z0)); put('body','within',m)
    fan=np.vstack([[[.56,.25,z0]],i]); k=len(i); put('body','within',sh.face((fan,np.tile([1.,0,0],(k+1,1)),np.c_[np.zeros(k-1,int),np.arange(1,k),np.arange(2,k+1)]),(5,.4,z0)))
house(fo,-1.5745); house(ro,1.5745)
uu=np.linspace(0,END,240); zb_=np.array([field_bot(a) for a in uu]); 
for a_,b_ in ((0,fo[0][0]-.01),(fo[-1][0]+.01,ro[0][0]-.01),(ro[-1][0]+.01,X)):       # a dark return under the painted edge, not across the wheels
    ua=np.linspace(*FW.back(np.array([[a_,0],[b_,0]]))[0],80); pp=W.eval(ua,np.zeros(80)); inr=pp*[.90,1,.965]+[0,.03,0]; put('body','within',sh.face(sh.skin([pp,inr],[1]),(0,-3,0)))
ff=np.stack([np.stack([s_*np.clip(np.interp(z,[-2.36,-2.1,-1.9,1.9,2.2,2.5],[.45,.70,.55,.55,.72,.45]),0,.9),.27+max(0,(abs(z)-1.9))*.18,z]) for z in np.linspace(-2.36,2.5,30) for s_ in(-1,1)]).reshape(30,2,3); put('body','within',sh.face(sh.grid(ff),(0,-5,0)),both=False)
mid2=np.stack([np.stack([s_*.93,.262,z]) for z in np.linspace(-1.02,1.10,12) for s_ in(-1,1)]).reshape(12,2,3); put('body','within',sh.face(sh.grid(mid2),(0,-5,0)),both=False)
WH=wheel.wheel(); WX,WY=.968,.3767
for end,s_,z in (('fl',-1,-1.5745),('fr',1,-1.5745),('rl',-1,1.5745),('rr',1,1.5745)):
    for part in ('wheel','hub'):
        for fin_,l in WH[part].items(): put(f'{part}-{end}',{'rimdark':'rim'}.get(fin_,fin_),*[wheel.place(m,s_,WX,WY,z) for m in l],both=False)
