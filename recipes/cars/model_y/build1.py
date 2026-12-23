from car import *
import time
from scipy.interpolate import PchipInterpolator as PI
t0=time.time()
from shapely.ops import unary_union as U
from shapely.geometry import Polygon,LineString,Point,box as rect
from scipy.spatial import cKDTree
gap=.0036; HG=gap/2+.8*.0025
f=lambda *p:face(BF,*p); r=lambda *p:face(TF,*p)
def add(n,s,fl,p,**k):
    for q in (p.geoms if hasattr(p,'geoms') else [p]):
        if q.area>2e-5: w_=[] if n.startswith('paint.') else None; m_=cut(s,fl,q,**k,**({} if w_ is None else {'walls':w_})); put(n,m_,walls=w_ or ())
def rnds(p,r):   # round corners, but not those on the centre plane
    q=U([p.buffer(1e-5),shapely.affinity.scale(p,-1,1,origin=(ub,0)).buffer(1e-5)]); return big(rnd(q,r).intersection(rect(0,B.pv[0],ub,vb)))
def shrink(p,d,c=0.):   # draw an outline in by d, but not from the centre plane
    q=U([p.buffer(1e-5),shapely.affinity.scale(p,-1,1,origin=(c,0)).buffer(1e-5)]); return big(q.buffer(-d).intersection(rect(0,B.pv[0],ub,vb)))
def dist(line):   # flat distance to a line, as a function of position
    t=cKDTree(even(np.asarray(line),.002,False)); return lambda q:t.query(q)[0]
ss=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1))
bf=lambda p,d:p.buffer(d)
# --- side sheet: faces
bar,head,fender,bump,fd,rd,quarter,lampo,tail,corner,gate=[f(p) for p in ((.5,.76),(.75,.64),(1.99,.44),(.65,.43),(2.66,.44),(3.76,.44),(4.75,.62),(5.07,.74),(5.59,.75),(5.09,.33),(5.71,.44))]
hole=loop('drl_hole',r=.003)
hf,hr=loop('handle_f',r=.004),loop('handle_r',r=.004); rep=loop('repeat',r=.004)
DARK=dict(depth=.03)
add('paint.bumper',band,B,bump.difference(hole),radius=.003)
wing=big(fender.difference(rep).difference(rect(0,.5,u1,2)).union(rect(0,0,0,0) if 0 else Point(9,9).buffer(1e-9))); add('paint.fender',band,B,wing,gap=0,flange=False) if 0 else None; _e0,_e1=[B.to(*band.foot(np.array(p)[None])[:2])[0,0] for p in(T['hood_seam'][np.argmin(np.abs(T['hood_seam'][:,2]+1.99))],T['foot'][0])]; print('crease along the wing from',_e0,'to',_e1)
_wg=big(U([fender.buffer(-HG,join_style='mitre'),fender.intersection(rect(_e0,vb-.02,_e1-HG,vb+1))]).difference(rect(0,.5,u1,2)).difference(rep.buffer(HG))); _ow=lambda q:((np.abs(q[:,0]-u1)<1e-4)&(q[:,1]>.5))|((np.abs(q[:,1]-vb)<2e-4)&(q[:,0]>_e0-1e-4)&(q[:,0]<_e1))|((np.abs(q[:,1]-vb+.003)<1e-4))
for _p in(_wg.intersection(rect(0,-1,9,vb-.003)),_wg.intersection(rect(0,vb-.003,9,vb+1))): add('paint.fender',band,B,_p,gap=0,open=_ow)
# the narrow strip between the crease and the bonnet, which goes on up to the pillar beside the glass
_K,_G,_E=T['bonnet_gap'],T['glass_edge'],T['hood_seam']; _pg=T['pillar_gap']; _hi=np.vstack([_K[_K[:,2]>-1.99],_G[(_G[:,2]>_K[-1,2]+.003)&(_G[:,2]<_pg[0,2]-.002)],_pg[:1]]); _lo=np.vstack([_E[(_E[:,2]>-1.99)],T['foot'][:1]])
ST=Ruled(_lo,_hi,(-.1,1.,-.2),nu=200,nv=8,end=_pg[::-1]); STF=Flat(ST); _w=STF.pv[-1]; _l=STF.pu[-1]; _os=lambda q:(q[:,1]<1e-4)|(np.abs(q[:,1]-.003)<1e-4)
for _p in(rect(0,0,_l-HG,.003),rect(0,.003,_l-HG,_w-HG)): add('paint.fender',ST,STF,_p,gap=0,open=_os,cell=.010)
_in=np.array([-1,0,0]); LK=Ruled(_lo-[0,.018,0],np.vstack([_K[_K[:,2]>-1.99],_K[-1:]+[.004,.004,.03]])+[.03,-.018,0],(-.1,1.,-.2),nu=80); LKF=Flat(LK); put('black.linerk',cut(LK,LKF,rect(0,0,LKF.pu[-1],LKF.pv[-1]),gap=0,flange=False,cell=.03)); add('paint.wedge',FS,FSF,rect(0,0,FSF.pu[-1]+0,FSF.pv[-1]).intersection(rect(0,HG,FSF.pu[-1],FSF.pv[-1]-HG)),gap=0,cell=.008,open=lambda q:q[:,0]>FSF.pu[-1]-1e-4); add('paint.fdoor',band,B,fd.difference(hf)); add('paint.rdoor',band,B,rd.difference(hr)); add('paint.quarter',band,B,quarter)
# handles, repeater
for n,h in (('trim.handlef',hf),('trim.handler',hr)): add(n,band,B,h,gap=.006,inset=.0015,cell=.008)
add('black.repeat',band,B,rep,gap=.004,inset=.001,cell=.008)
# rear corner: the outer fin stands proud of the panel behind it, which sinks towards its lower and outer edges
fin=tr('fin'); patch=loop('patch',r=.004); fl=fin[np.argsort(fin[:,1])]; low=ct
cut_=Polygon(np.vstack([fin,tr('patch')[:1]*0+fin[-1:],])) if 0 else None
slot=U([LineString(fin).buffer(1e-4)]); P_=patch
region=Polygon(np.vstack([fin,ct[ct[:,0]>fin[0,0]][:0],])) if 0 else None
# everything of the corner that lies between the fin's edge, the lower cladding and the panel is the shadow gap
topc=fin[-1]; ctl=ct[(ct[:,0]>fin[0,0]-.001)&(ct[:,0]<patch.bounds[2]+.02)]
well=Polygon(np.vstack([fin[::-1],ctl[1:],[(patch.bounds[2]+.0,ctl[-1,1]+.0)],np.array(patch.exterior.coords)[[int(np.argmax(np.array(patch.exterior.coords)[:,0]+np.array(patch.exterior.coords)[:,1]*.5))]]])).buffer(0)
gapz=big(well.intersection(corner)).difference(patch.buffer(.0005))
gapz=U([g for g in (gapz.geoms if hasattr(gapz,'geoms') else [gapz])])
fd_=dist(fin); cd_=dist(ctl); crease=tr('patch'); ce=crease[(crease[:,1]>np.percentile(crease[:,1],72))]; dtop=dist(ce)
dgate=dist(b('gate_side',.05))
def sink(q): return .016*ss(dtop(q)/.10)*ss((patch.buffer(.02).contains_properly if 0 else 1)*1.0)*ss(dgate(q)/.16)*np.where(shapely.contains_xy(patch.buffer(.004),q[:,0],q[:,1]),1,0)
add('paint.corner',band,B,corner.difference(gapz.buffer(.0004)),inset=sink,cell=.010)
add('paint.gate',band,B,gate)
# lower cladding: front mask, sills, rear mask
fl_=tr('front_low'); fl_=fl_[fl_[:,0]>.01]; fskirt=Polygon(np.vstack([pf[pf[:,0]<=fl_[0,0]+.03],fl_,[(0,fl_[-1,1])]])).buffer(0)
op=tr('open_f'); op=op[op[:,0]>.015]; lip=ray('103',[(1110,1682),(1000,1678),(740,1655),(600,1645)],band,B); lip=lip[lip[:,0]>.01]; mouth=Polygon(np.vstack([[(0,op[0,1])],op,lip,[(0,lip[-1,1])]])).buffer(0)
add('trim.fmask',band,B,big(fskirt).difference(mouth),radius=.005,depth=.05,inset=-.002)
sl,sr=ray(*SH['side_low_f'],band,B),ray(*SH['side_low_r'],band,B); lo=np.vstack([sl,sr]); lo=lo[np.argsort(lo[:,0])]; c=np.polyfit(lo[:,0],lo[:,1],2); x=np.linspace(lo[0,0]-.005,lo[-1,0]-.03,60); print('sill lower edge misses the fit by',np.abs(np.polyval(c,lo[:,0])-lo[:,1]).max().round(4))
e0=arf[np.argmin(np.abs(arf[:,1])+(arf[:,0]<1.7)*9)]; e1=arr[np.argmin(np.abs(arr[:,1])+(arr[:,0]>4.3)*9)]; print('sill ends',e0,e1)
sill=Polygon(np.vstack([[(e0[0]-.012,-.001),(e1[0]+.03,-.001),(e1[0]+.028,-.03)],np.c_[x,np.polyval(c,x)][::-1]])).buffer(0)
add('trim.sill',band,B,rnd(sill,.004),radius=.006,depth=.05,inset=-.003)
rl_=tr('rear_low'); ri=tr('ring_in'); ri=ri[ri[:,0]<ub-.01]; rf=tr('ring_face'); 
rskirt=Polygon(np.vstack([ct,[(ub,ri[0,1]-.03)],[(ri[0,0],ri[0,1]-.0)],rl_[::-1]])).buffer(0); rin=Polygon(np.vstack([ri,[(ub,ri[-1,1]),(ub,ri[0,1]-.05),(ri[0,0],ri[0,1]-.05)]])).buffer(0)
ring=big(rskirt).difference(rin); din=dist(ri); RD=.05
add('trim.rmask',band,B,ring,inset=lambda q:-.004+.022*ss(1-din(q)/.045)**1.0,radius=.006,depth=.05,cell=.010)
fg,fg2=loop('fogr',r=.002),loop('fogr2',r=.002)
plate_=big(rskirt.buffer(0).intersection(rin.buffer(.02)))
add('trim.rpanel',band,B,plate_.difference(U([fg,fg2])),inset=RD,gap=0,radius=.002,depth=.02)
add('reflex.fogr',band,B,fg,inset=RD-.003,gap=.002,cell=.01); add('black.fogr2',band,B,fg2,inset=RD-.002,gap=.002,cell=.01)
# arch linings: a band of cladding inside the paint edge
def arch(n,a,x0,x1):
    a=a[(a[:,1]>-.004)]; hole_=Polygon(np.vstack([a,[(a[-1,0],-.03),(a[0,0],-.03)]])).buffer(0); rg=hole_.difference(hole_.buffer(-.030)).difference(rect(0,-1,9,.001)); rg=big(rg)
    add(n,band,B,rg,gap=.004,inset=-.001,radius=.004,depth=.05,cell=.009)
arch('trim.archf',arf,0,0); arch('trim.archr',arr,0,0)
# --- lamps
lens=dict(radius=.0015,depth=.012,cell=.010)
full=lambda F:rect(0,0,F.pu[-1],F.pv[-1])
hg0=big(sg.Polygon(tr('head_guide',LF,LP,38,True)).buffer(0)); hg0=rnd(hg0,.002)
add('lens.head',LP,LF,full(LF),gap=.005,**lens); add('guide.head',LP,LF,big(hg0.intersection(full(LF).buffer(-.004))),gap=0,inset=.010,cell=.010,depth=.003); add('black.headbox',LP,LF,full(LF),gap=.003,inset=.022,cell=.012)
nob=lambda F,d:rect(-1,d,F.pu[-1]-.012,F.pv[-1]-d).intersection(full(F)); hb=BSF.pv[-1]
add('lens.bar',BS,BSF,full(BSF),gap=.004,**lens); add('guide.bar',BS,BSF,nob(BSF,hb*.26),gap=0,inset=.008,depth=.003,cell=.012); add('black.barbox',BS,BSF,full(BSF),gap=.003,inset=.016)
dl,st_,fo=loop('drl_lens',r=.002),loop('drl_strip',r=.002),loop('fog',r=.004)
add('black.drlbox',band,B,hole,gap=.001,inset=.040,depth=.0,cell=.012)
add('lens.drl',band,B,dl,gap=.001,inset=.003,**lens); add('guide.drl',band,B,big(dl.buffer(-.010)),gap=0,inset=.022,cell=.01,depth=.004)
add('black.strip',band,B,st_,gap=.001,inset=.002,cell=.008); add('lens.fog',band,B,fo,gap=.001,inset=.016,**lens); add('guide.fog',band,B,big(fo.buffer(-.012)),gap=0,inset=.034,cell=.01,depth=.004)
add('lens.tailo',band,B,lampo,gap=.005,**lens); add('black.tailobox',band,B,lampo,gap=.004,inset=.030); add('reflex.tail',band,B,loop('reflex',r=.002),gap=0,inset=.012,cell=.01)
po=tr('panel_open',sharp=30); po=po[po[:,0]<ub-.01]; mid=ray('104',SH['panel_open'][1][6:8],band,B)[-1]; low_=ray('104',[(2905,843),(3390,814)],band,B)
opn=Polygon(np.vstack([ray('104',[(2637,852),(2640,825),(2648,795),(2660,775),(2680,764),(2710,759),(2970,739),(3300,713)],band,B),[(ub,mid[1])],[(ub,pl[-1,1]+.0005)],pl[pl[:,0]>5.45][::-1]])).buffer(0); opn=rnds(big(opn),.004)
tl_=big(tail).difference(opn); arm=loop('arm_lens',r=.002)
add('lens.tail',band,B,big(tl_),gap=.005,**lens); add('black.tailbox',band,B,big(tl_),gap=.004,inset=.030,depth=.02)
dc=loop('drl_c',r=.001).union(rect(ub-.03,0,0,0) if 0 else Point(0,0).buffer(1e-9)); dc=big(dc.intersection(rect(0,0,ub,vb))); add('red.drlc',band,B,big(dc.intersection(tail)),gap=0,inset=.010,cell=.008,depth=.003); add('red.arm',band,B,big(arm.intersection(tail)),gap=0,inset=.012,cell=.01,depth=.003)
lw=ray('104',[(2640,852),(2905,843),(3390,814)],band,B); lo_=lambda u:np.interp(u,lw[:,0],np.minimum(lw[:,1],pl[-1,1]+.004))
add('paint.tpanel',band,B,opn,gap=.004,inset=lambda q:.002+.055*ss((q[:,1]-lo_(q[:,0])-.004)/(.085)),cell=.009,depth=.0,radius=.001)
# --- roof sheet
ws,roof,hg,hatch,rail,sideg=[r(p) for p in ((.53,.66),(1.84,.65),(3.03,.65),(3.52,.47),(1.31,.28),(1.69,.15))]
g1,g2,g3,g4=[loop(n,A,tent,30,.004) for n in ('glass_front','pillar_b','glass_rear','glass_q')]
import json as _js; _W={k:np.array(v) for k,v in _js.load(open('window.json')).items()}   # the front window as measured in winline.py
_ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); _old=np.array(g1.exterior.coords); _uu=np.linspace(.556,1.45,60); _lo=np.array([min(g1.intersection(LineString([(q,-1),(q,1)])).bounds[1::2]) if q>.56 else .0324 for q in _uu]); _sl=np.c_[_uu,.0615*(1-_ss((_uu-.556)/.22))+_lo*_ss((_uu-.556)/.22)]
_top=PI(*(lambda q:(np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))],q))(np.vstack([[(.4303,.1575),(.4262,.1660),(.4390,.1800),(.4680,.1955),(.520,.2035)],_W['top'][_W['top'][:,0]>.6][::4]])))(np.linspace(0,1.30,220)); _all=Polygon(np.vstack([_top,[(1.66,-.05),(1.45,-.05)],_sl[::-1],_W['sill'][::-1][1:-1]])).buffer(0); _rear=g1.union(rect(.3,-.05,1.45,.4)); _rt=big(g1.buffer(.03).intersection(rect(1.45,-.05,1.7,.4))); _bk=np.array([q for q in _old if q[0]>1.44 and q[1]<.19]); _k=_bk[np.argsort(_bk[:,1])]; _side=Polygon(np.vstack([[(.3,_k[0,1]-.05)],[(_k[0,0],_k[0,1]-.05)],_k,[(_k[-1,0]+.002,.4)],[(.3,.4)]])).buffer(0)
_all=big(_all.intersection(_side)); _pl=LineString(np.vstack([_W['post'][:1]-(.03,.05),_W['post'],_W['post'][-1:]+(.012,.03)])); gpost=big(_pl.buffer(.0045,cap_style='flat').intersection(_all)); _p=[q for q in _all.difference(_pl.buffer(.0045)).geoms if q.area>1e-4]; _p.sort(key=lambda q:q.centroid.x); print('front window parts',[round(q.area,4) for q in _p]); gfix,g1=_p[0],rnd(_p[-1],.004)
add('paint.hatch',tent,A,hatch); 
_rp=rail.buffer(-HG,join_style='mitre',mitre_limit=3); _far=lambda dv:np.vstack([[crl[0]-(.05,0)],crl+(0,dv),[(crl[-1,0],-.1)],[(crl[0,0]-.05,-.1)]]); _lo,_hi=[Polygon(_far(d)).buffer(0) for d in(-.003,.003)]; _ln=[LineString(crl+(0,d)) for d in(-.003,.003)]+[LineString([(crl[-1,0],0),(crl[-1,0],1)])]
_gl=LineString((lambda q:q[np.cumsum(np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1)])>.062])(even(np.vstack([pgap[::-1] if np.linalg.norm(pgap[0]-ft_[0])<np.linalg.norm(pgap[-1]-ft_[0]) else pgap,ft_]),.003,False))); add('black.linerp',tent,A,big(_gl.buffer(.018,cap_style='flat').intersection(rect(A.pu[0],A.pv[0],A.pu[-1],A.pv[-1]))),gap=0,flange=False,inset=.011,cell=.012)
_op=lambda q:shapely.distance(shapely.union_all(_ln),shapely.points(q))<2e-4
_bk=rect(crl[-1,0],-1,9,2)
for _p,_c2 in((_rp.intersection(_bk),.016),(_rp.difference(_bk).intersection(_lo),.012),(_rp.difference(_bk).intersection(_hi).difference(_lo),.010),(_rp.difference(_bk).difference(_hi),.010)): add('paint.rail',tent,A,_p,gap=0,open=_op,inset=ridge,cell=_c2)
frit=lambda p,w:p.difference(p.buffer(-w).union(rect(p.bounds[0]+w,vt-.3,p.bounds[2]-w,vt+.1)))
for n,p,w in (('ws',ws,.045),('roof',roof,.03),('hatch',hg,.045)):
    q=p.buffer(-.0015); inn=big(U([p,rect(p.bounds[0],vt-1e-4,p.bounds[2],vt+w*2)]).buffer(-w,join_style='round').intersection(p)); inn=rnd(inn,0); add('glass.'+n,tent,A,inn,gap=0,flange=False); add('black.frit'+n,tent,A,p.difference(inn.buffer(1e-6)),cell=.012)
gl=U([g1,gfix,gpost,g2,g3,g4]).buffer(.0008).buffer(-.0008)
from shapely import affinity as aff
seal=big(U([aff.translate(gl,0,k*.0035) for k in range(1,5)]).intersection(sideg.buffer(-.004)).difference(gl).buffer(-.0004).buffer(.0004))          # the dark rubber channel the glass runs up into
add('trim.dlo',tent,A,big(sideg.buffer(0).difference(U([gl,seal]).buffer(.0006).buffer(-.0006))),inset=-.0015,radius=.0025,cell=.010,depth=.012); add('black.seal',tent,A,seal,inset=.005,gap=0,flange=False,cell=.012)
for n,g,m in (('gfront',g1,'glass'),('gfix',gfix,'tint'),('gpost',gpost,'black'),('bpillar',g2,'black'),('grear',g3,'tint'),('gquart',g4,'tint')): add(m+'.'+n,tent,A,g.intersection(sideg),gap=.0012,inset=.004,radius=.001,depth=.008)
uh,vh=H.pu[-1],H.pv[-1]; add('paint.hood',hood,H,rect(0,0,uh,vh))
# dark lining behind every gap
add('black.linera',band,B,rect(0,.0,ub,vb).difference(U([Polygon(arf).buffer(.0),Polygon(arr).buffer(.0),bump.intersection(rect(0,0,.7,.21)),hole.buffer(.01),shrink(tail,.004,ub),lampo.buffer(-.004),plate_,rect(.40,.62,.85,1),bar.buffer(.0),head.buffer(.01)])).buffer(-.001),gap=0,inset=.024,flange=False,cell=.03)
# --- wheels, one shape a side and turned to a natural rest angle
import wheel as WH
PIV=dict(fl=(-.818,.352,-1.445),rl=(-.811,.359,1.445)); ROLE=dict(rim='rim.',plate='trim.wp',rubber='rubber.',disc='metal.',caliper='red.cal')
for k,(x,y,z) in PIV.items():
    w,lipa=WH.wheel(k=='fl')
    for n,(V,N,F) in w.items():
        a=0.35 if n in('rim','plate','rubber') else np.pi/2; c_,s_=np.cos(a),np.sin(a); Q=np.array([[1,0,0],[0,c_,s_],[0,-s_,c_]]); V=V@Q; N=N@Q; T_=np.array([[-1,0,0],[0,1,0],[0,0,1]]); put(ROLE[n]+k,((V@T_)+[x-lipa,y,z],N@T_,F[:,::-1]))
def save(fn):
    d={}
    for n,L in PARTS.items():
        for i,(V,N,F) in enumerate(L): d[f'{n}{i}_v'],d[f'{n}{i}_n'],d[f'{n}{i}_f']=V.astype(np.float32),np.nan_to_num(N).astype(np.float32),F
    np.savez(fn,**d); print(sum(len(d[k]) for k in d if k.endswith('_f')),'triangles',round(time.time()-t0,1),'s')
if __name__=="__main__": save('p1.npz')
