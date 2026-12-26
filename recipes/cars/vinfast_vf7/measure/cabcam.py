"""Where the cabin's parts are: two inside photographs (the Indian one mirrored, so that its wheel is on the left), tied to the body by the screen and wheel seen through the windscreen in `high`."""
import json,numpy as np
from scipy.optimize import least_squares
from ba import load
from vehicles.photos import Camera
k1,k2=2.56,1.25
C={n:(x*k1,y*k1) for n,(x,y) in dict(scTL=(696,236),scTR=(993,231),scBR=(1004,412),btL=(752,541),btR=(968,526),badge=(556,445),cupN=(1055,697),cupF=(965,655),knob=(1107,738),arL=(1143,805),arR=(1215,712),pedal=(447,697),rimT=(530,208),rimL=(302,400),rimR=(757,425),rimB=(585,652),vtL=(757,477),vtR=(992,452)).items()}
D={n:(x*k2,y*k2) for n,(x,y) in dict(scTL=(422,102),scTR=(660,87),scBR=(668,230),scBL=(425,238),btL=(466,321),btR=(638,321),badge=(231,270),cupN=(588,480),cupF=(555,420),knob=(647,506),arL=(555,520),arR=(760,542),pedal=(310,412),rimT=(223,92),rimL=(63,245),rimR=(402,250),rimB=(233,397),vtL=(452,270),vtR=(635,270)).items()}
E={'scTL':(2018,868),'scTR':(1757,875),'rimT':(2275,790)}
F={'scTL':(2342,1387),'scTR':(2013,1387),'rimT':(1767,1367)}
G=dict(scTL=(-.145,1.14,-.60),scTR=(.145,1.14,-.60),scBR=(.145,.96,-.57),scBL=(-.145,.96,-.57),btL=(-.10,.86,-.60),btR=(.10,.86,-.60),badge=(-.37,.97,-.40),cupN=(.03,.72,-.25),cupF=(-.0,.72,-.33),knob=(.05,.74,-.2),arL=(-.09,.74,-.14),arR=(.09,.74,-.14),pedal=(-.37,.5,-.85),rimT=(-.37,1.14,-.46),rimL=(-.55,.98,-.40),rimR=(-.19,.98,-.40),rimB=(-.37,.80,-.34),vtL=(-.12,.91,-.60),vtR=(.12,.91,-.60))
N=list(G); at={n:i for i,n in enumerate(N)}; X0=np.array([G[n] for n in N]); KK=load('cam0.json'); H=KK['high']; FA=KK['far']
c0=Camera.rough((-.45,1.28,.25),(-.1,.88,-.55),17/22.3*3840*1.0,(3840,2560)).c; d0=Camera.rough((-.05,1.30,.55),(-.10,.95,-.5),800,(1200,795)).c
soft={'rimT','rimL','rimR','rimB','pedal','arL','arR'}
def cams(p): return Camera(p[:9],(3840,2560)),Camera(p[9:18],(1200,795))
def res(p):
    a,b=cams(p); X=p[18:].reshape(-1,3); r=[]
    for cam,S,s in((a,C,12.),(b,D,4.),(H,E,14.)):
        for n,q in S.items(): r.append((cam.project(X[[at[n]]])[0][0]-q)/(s*(2.5 if n in soft else 1)))
    for n,q in F.items(): r.append((FA.project(X[[at[n]]]*([-1,1,1] if n=='rimT' else [1,1,1]))[0][0]-q)/(8. if n!='rimT' else 14.))
    for q,(l,m) in {'sc':('scTL','scTR'),'bt':('btL','btR'),'vt':('vtL','vtR')}.items(): r.append((X[at[l]]*[-1,1,1]-X[at[m]])/.006)
    r.append([(np.linalg.norm(X[at['scTL']]-X[at['scTR']])-.291)/.002,(np.linalg.norm(X[at['scTR']]-X[at['scBR']])-.187)/.004,(np.linalg.norm(X[at['scTL']]-X[at['scBL']])-.187)/.004])
    r.append([(np.linalg.norm(X[at['rimL']]-X[at['rimR']])-.365)/.02,(X[at['arL'],0]+X[at['arR'],0])/.02])
    r.append([p[7]/.08,p[8]/.03,p[16]/.08,p[17]/.03,(p[6]-c0[6])/.1,(p[15]-d0[6])/.4]); r.append((X-X0).ravel()/.15); return np.concatenate([np.ravel(q) for q in r])
p=np.r_[c0,d0,X0.ravel()]; q=least_squares(lambda c:res(np.r_[c,p[18:]]),p[:18],x_scale='jac',loss='soft_l1').x; p=least_squares(res,np.r_[q,p[18:]],x_scale='jac',loss='soft_l1',max_nfev=400).x
a,b=cams(p); X=p[18:].reshape(-1,3); print('cab',a.place.round(3),round(a.focal),a.c[7:9].round(3),'dash',b.place.round(3),round(b.focal),b.c[7:9].round(3))
for n in N: print(n,X[at[n]].round(3),'miss',[round(float(np.linalg.norm(c.project(X[[at[n]]])[0][0]-S[n]))) if n in S else '-' for c,S in((a,C),(b,D),(H,E))])
json.dump(dict(cab=a.save(),dash=b.save(),points={n:X[at[n]].round(4).tolist() for n in N}),open('cabin.json','w'))
