"""Where the cabin's parts are: three inside photographs, tied to the body by the screen and wheel that `n1` shows through the windscreen, and by symmetry. Writes measured/cabin.json."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
from scipy.optimize import least_squares
M=dict(
 st=dict(scTL=(1116,543),scTR=(1635,535),scBR=(1674,856),scBL=(1163,861),mTL=(1211,893),mTR=(1600,886),mR=(1640,930),mBR=(1579,1012),mBL=(1237,1015),mL=(1168,933),tabL=(1311,957),tabR=(1493,943),ring=(780,946),vL=(728,909),vR=(834,909),vB=(776,1003),rimT=(800,517),rimL=(405,943),rimR=(1163,943),rimB=(758,1267),kP=(1375,1196),kR=(1432,1272),kN=(1497,1373),sens=(826,738),lTL=(321,722),lBL=(316,840)),
 dr=dict(scTR=(1269,435),scBR=(1312,618),mTR=(1298,647),tabR=(1255,690),ring=(1023,730),vL=(985,709),vR=(1045,697),vB=(1034,769),rimT=(974,416),kP=(1245,844),kR=(1295,863),kN=(1350,882),kD=(1409,905),knob=(1488,891),sens=(904,607),lTL=(293,675),lTR=(540,654),lR=(612,732),lBR=(569,799),lBL=(317,816),lTab=(448,730),defA=(383,591),defB=(553,554),bk=(1731,1294),rTR=(1493,509),rBR=(1495,564),arm=(1498,982)),
 tx=dict(scTL=(692,728),scTR=(1084,751),scBR=(1072,1026),scBL=(637,976),mTL=(682,1005),mL=(655,1053),mBL=(684,1105),mBR=(979,1151),mR=(1032,1063),tabL=(737,1069),tabR=(903,1089),ring=(273,948),vL=(242,937),vR=(295,916),vB=(265,981),kP=(740,1293),kR=(700,1355),kN=(651,1432),rTR=(1868,963),rBR=(1889,1089),rR=(1589,1016),rBL=(1674,1074),rTab=(1779,1023),dfA=(1747,886),dfB=(1579,850)),
 rr=dict(scTL=(777,428),scTR=(1012,429),scBR=(1011,568),scBL=(773,563),mTL=(808,576),mTR=(992,578),mL=(788,602),mR=(1000,602),mBL=(816,634),mBR=(981,635),tabL=(853,605),tabR=(937,605),aL=(808,795),aR=(987,795),vTL=(832,832),vTR=(974,832),vBL=(842,953),vBR=(963,953)),
 fs=dict(scTL=(335,356),scTR=(513,256),scBR=(637,468),ring=(626,663),kR=(758,714),kN=(813,711),kD=(868,703),knob=(918,668),arm=(974,737),lTR=(100,798),lR=(202,911),bk=(1245,849)),
 ck=dict(scTR=(547,308),scBR=(674,553),ring=(324,984),kP=(698,872),kR=(763,872),kN=(829,872),kD=(900,872),knob=(955,824),arm=(1011,937),mTR=(676,600),mR=(693,653),mBR=(653,716),bk=(1219,1086)),
 n1=dict(scTL=(1027,361),scTR=(847,365),rimT=(1082,341)))
G=dict(scTL=(-.18,1.17,-.60),scTR=(.18,1.17,-.60),scBR=(.18,.95,-.56),scBL=(-.18,.95,-.56),mTL=(-.13,.93,-.58),mTR=(.13,.93,-.58),mR=(.16,.90,-.58),mBR=(.12,.85,-.56),mBL=(-.12,.85,-.56),mL=(-.16,.90,-.58),tabL=(-.06,.89,-.57),tabR=(.06,.89,-.57),ring=(-.39,.98,-.36),vL=(-.42,1.0,-.37),vR=(-.36,1.0,-.37),vB=(-.39,.95,-.35),rimT=(-.39,1.15,-.42),rimL=(-.575,.98,-.37),rimR=(-.205,.98,-.37),rimB=(-.39,.81,-.30),kP=(-.06,.76,-.32),kR=(-.06,.755,-.25),kN=(-.06,.75,-.18),kD=(-.06,.745,-.11),knob=(.03,.75,-.05),sens=(-.38,1.07,-.52),lTL=(-.74,1.02,-.60),lTR=(-.60,1.02,-.62),lR=(-.56,.96,-.62),lBR=(-.60,.91,-.6),lBL=(-.74,.91,-.58),lTab=(-.67,.96,-.6),defA=(-.70,1.08,-.72),defB=(-.58,1.09,-.78),arm=(-.08,.78,.0),bk=(-.17,.64,.18),aL=(-.10,.78,.32),aR=(.10,.78,.32),vTL=(-.075,.74,.34),vTR=(.075,.74,.34),vBL=(-.07,.60,.36),vBR=(.07,.60,.36))
for a,b in dict(rTR='lTL',rBR='lBL',rR='lR',rBL='lBR',rTab='lTab',dfA='defA',dfB='defB').items(): G[a]=tuple(A(G[b])*[-1,1,1])
N=list(G); at_={n:i for i,n in enumerate(N)}; X0=A([G[n] for n in N])
PAIR=[('scTL','scTR'),('scBL','scBR'),('mTL','mTR'),('mL','mR'),('mBL','mBR'),('tabL','tabR'),('lTL','rTR'),('lBL','rBR'),('lR','rR'),('lBR','rBL'),('lTab','rTab'),('defA','dfA'),('defB','dfB'),('aL','aR'),('vTL','vTR'),('vBL','vBR')]
SZ=(1920,1440)
c0=[Camera.rough(a,b,f,SZ).c for a,b,f in (((-.36,1.27,.22),(-.12,.98,-.55),760),((-.80,1.33,.25),(-.20,.92,-.45),760),((.22,1.27,.35),(.10,1.02,-.55),760),((0,1.10,1.55),(0,.95,-.3),1370),((-1.18,1.36,-.14),(-.30,.88,-.20),1370),((-.52,1.30,.22),(.10,.90,-.20),760))]
soft={'rimT':3,'rimL':3,'rimR':3,'rimB':3,'sens':2,'mTL':1.5,'mTR':1.5,'arm':2,'rTR':1.5,'rBR':1.5,'lTL':1.5}
nc=len(c0[0]); 
def cams(p): return [Camera(p[i*nc:(i+1)*nc],SZ) for i in range(6)]
def res(p):
    C=cams(p)+[K['n1']]; X=p[6*nc:-3].reshape(-1,3); r=[]
    for c,(v,S) in zip(C,M.items()):
        k=[at_[n] for n in S]; q=c.project(X[k])[0]; w=A([(5. if v!='n1' else 5.)*soft.get(n,1) for n in S]); r.append(((q-A(list(S.values())))/w[:,None]).ravel())
    for l,m in PAIR: r.append((X[at_[l]]*[-1,1,1]-X[at_[m]])/.006)
    x=lambda n:X[at_[n]]; d=lambda a,b:np.linalg.norm(x(a)-x(b))
    r.append([(d('scTL','scBL')-d('scTR','scBR'))/.003,(x('vL')[1]-x('vR')[1])/.004,(x('ring')[0]-(x('rimL')[0]+x('rimR')[0])/2)/.004,(x('ring')[0]-x('vB')[0])/.004])
    t=p[-1]; mid=(x('rimL')+x('rimR'))/2; u=A([0,np.cos(t),-np.sin(t)]); w_=A([0,np.sin(t),np.cos(t)])
    r+= [(x('rimR')-x('rimL')-A([p[-2],0,0]))/.002,(x('rimT')-mid-u*p[-2]/2)/.003,(x('rimB')-mid+u*p[-3])/.004,[(p[-2]-.372)/.012,(p[-3]-.165)/.012,(t-.42)/.2]]
    r.append([((x('vL')-x('vB'))@w_)/.006,((x('ring')-mid)@u)/.02])
    r.append([((x('kR')-x('kP'))-(x('kN')-x('kR')))[2]/.003,((x('kD')-x('kN'))-(x('kN')-x('kR')))[2]/.004,(x('kD')-x('kN'))[1]/.004])
    r.append([(x('kP')[0]-x('kR')[0])/.004,(x('kR')[0]-x('kN')[0])/.004,(x('kN')[0]-x('kD')[0])/.004]); 
    for i in range(6): r.append([p[i*nc+7]/.06,p[i*nc+8]/.03,(p[i*nc+6]-c0[i][6])/.35])
    F=[p[i*nc+6] for i in range(6)]; r.append([(F[0]-F[1])/.01,(F[0]-F[5])/.01,(F[3]-F[4])/.01])   # one phone, two lenses
    r.append(((X-X0)/.2).ravel()); return np.concatenate([np.ravel(q) for q in r])
p=np.r_[np.concatenate(c0),X0.ravel(),.165,.372,.42]
q=least_squares(lambda c:res(np.r_[c,p[6*nc:]]),p[:6*nc],x_scale='jac',loss='soft_l1').x
o=least_squares(res,np.r_[q,p[6*nc:]],x_scale='jac',loss='soft_l1',max_nfev=600); p=o.x; C=cams(p); X=p[6*nc:-3].reshape(-1,3); print('rim down',p[-3].round(3),'wide',p[-2].round(3),'tilt',p[-1].round(3))
for v,c in zip(M,C[:6]): print(v,'at',c.place.round(3),'focal',round(c.focal),'bend',c.c[7:9].round(3))
for n in N: print(f'{n:5}',X[at_[n]].round(3),{v:round(float(np.linalg.norm(c.project(X[[at_[n]]])[0][0]-S[n])),1) for c,(v,S) in zip(C+[K['n1']],M.items()) if n in S})
write_json(MEASURED / 'cabin.json',dict(cams={v:dict(c=[float(a) for a in c.c],size=SZ) for v,c in zip(M,C)},rim=dict(down=float(p[-3]),wide=float(p[-2]),tilt=float(p[-1])),points={n:X[at_[n]].round(4).tolist() for n in N}))
