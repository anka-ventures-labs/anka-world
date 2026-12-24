"""Lines of the dash in space, each from its traces in two or three photographs, as height and depth over x. Writes measured/cabin_lines.json."""
import json

import numpy as np
from kit import HERE
from vehicles.photos import Camera

K={v:Camera(r["c"],r["size"]) for v,r in json.loads((HERE/"measured/cabin_cameras.json").read_text()).items()}
# crop: photograph, corner, pixels of the photograph for one of the crop
O=dict(c1=('C',200,650,.7),c2=('C',750,650,.7),c3=('C',150,60,1700/1500),a1=('A',0,700,1250/1500),a2=('A',850,180,1070/1500),b1=('B',550,200,1370/1500))
from scipy.optimize import least_squares
T=dict(
 seam=dict(X=(0,.70),C=[('c3',555,483),('c3',800,484),('c3',1000,488),('c3',1200,506),('c3',1415,535)],A=[('a2',0,942),('a2',300,952),('a2',600,972),('a2',1000,1012),('a2',1500,1062)],B=[('b1',420,237),('b1',640,195),('b1',860,175),('b1',1090,163)]),
 line=dict(X=(.14,.56),C=[('c2',590,188),('c2',930,184),('c2',1290,172)],A=[('a2',530,1270),('a2',960,1269),('a2',1400,1262)],B=[('b1',812,378),('b1',890,350),('b1',1098,268)]),
 strip1=dict(X=(.17,.62),C=[('c2',645,238),('c2',800,233),('c2',1000,226),('c2',1200,216),('c2',1370,203)],A=[('a2',600,1338),('a2',900,1330),('a2',1200,1322),('a2',1500,1312)],B=[('b1',822,412),('b1',900,382),('b1',1000,340),('b1',1100,296)]),
 strip2=dict(X=(.13,.63),C=[('c2',597,268),('c2',700,263),('c2',900,257),('c2',1100,248),('c2',1300,234),('c2',1390,222)],A=[('a2',535,1372),('a2',900,1364),('a2',1200,1357),('a2',1500,1348)],B=[('b1',812,445),('b1',900,410),('b1',1000,368),('b1',1090,325),('b1',1130,300)]),
 fold=dict(X=(0,.62),C=[('c1',1100,500),('c2',480,480),('c2',600,440),('c2',700,390),('c2',860,345),('c2',1100,315),('c2',1400,285)],B=[('b1',760,655),('b1',830,610),('b1',900,520),('b1',1000,440),('b1',1110,365)]),
)
out={}
for n,t in T.items():
    xs=np.linspace(*t['X'],7);tr={v:np.array([[O[o][1]+x*O[o][3],O[o][2]+y*O[o][3]] for o,x,y in t[v]]) for v in 'ABC' if v in t}
    def dist(q,p):
        a,b=p[:-1],p[1:];d=b-a;l=np.clip(((q[:,None]-a)*d).sum(2)/(d*d).sum(1),0,1);l2=l.copy();e=q[:,None]-a-l[...,None]*d;r=np.linalg.norm(e,axis=2);k=r.argmin(1);nn=np.c_[-d[k,1],d[k,0]]/np.linalg.norm(d[k],axis=1)[:,None];return (e[np.arange(len(q)),k]*nn).sum(1)
    fine=np.linspace(*t['X'],25)
    def curve(p): return np.c_[fine,np.interp(fine,xs,p[:7]),np.interp(fine,xs,p[7:])]
    def res(p):
        P=curve(p);r=[]
        for v,q in tr.items():
            uv=K[v].project(P)[0];k=(uv[:,0]>q[:,0].min()-15)&(uv[:,0]<q[:,0].max()+15);r.append(np.where(k,dist(uv,q),0)/2)
        r+=[np.diff(p[:7],2)/.004,np.diff(p[7:],2)/.010,(p[7:]+.62)/.12,(p[:7]-.9)/.12];return np.concatenate(r)
    s=least_squares(res,np.r_[np.full(7,.93),np.full(7,-.62)],loss='soft_l1');P=curve(s.x);miss={}
    for v,q in tr.items():
        uv=K[v].project(P)[0];k=(uv[:,0]>q[:,0].min())&(uv[:,0]<q[:,0].max());miss[v]=round(float(np.median(abs(dist(uv,q))[k])),1)
    out[n]=[[round(float(a),4) for a in q] for q in zip(xs,s.x[:7],s.x[7:])];print(n,miss,[(round(a,2),round(b,3),round(c,3)) for a,b,c in out[n]])
json.dump(out,open(HERE / 'measured/cabin_lines.json', 'w'),indent=0)
