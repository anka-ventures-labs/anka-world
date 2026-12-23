from build1 import *
from lofts import *
from wheel import join,relief,inside_by,lathe,sharp
from tri import at
from scipy.interpolate import PchipInterpolator as PI
from tri import tri
C104=lambda x,y:None
def ztl(x): o=np.argsort(T['tl_top'][:,0]); return np.interp(-np.abs(x),T['tl_top'][o,0],T['tl_top'][o,2])
# --- rear blade: its edge is read off the photo; it grows out of the hatch and ends over the lamp bar
zoff=lambda x:ztl(x)-.055*(1-ss((.62-abs(x))/.16))
top=np.array([at(p,zoff) for p in [(2683,617),(2740,607),(2800,596),(2900,577),(3000,566),(3100,556),(3300,541)]]); top=np.vstack([top,[0,top[-1,1]+.006,ztl(0)]]); o_=np.argsort(top[:,0]); X=np.linspace(top[:,0].min(),0,70); X=X[0]+(X-X[0])**1.25*(-X[0])**-.25; TY,TZ=PI(top[o_,0],top[o_,1])(X),PI(top[o_,0],top[o_,2])(X)
th=.004+.030*ss((X-X[0])/.30); tip=ray('104',[(2683,617)],tent,A)[0]; w_=((X-X[0])/-X[0])
ru=tip[0]+(3.435-tip[0])*ss(w_/.75); rl=tip[0]+(3.585-tip[0])*ss(w_/.6)
def hat(u,x):   # point of the hatch at station u and half-width x
    v=np.linspace(0,vt,160); P=tent.eval(*A.back(np.c_[np.full(160,u),v])); o=np.argsort(P[:,0]); return np.array([x,np.interp(x,P[o,0],P[o,1]),np.interp(x,P[o,0],P[o,2])])
rows_t,rows_b=[],[]
for i,x in enumerate(X):
    a,b=hat(ru[i],x),hat(rl[i],x); k_=ss(i/14); p=np.array([x,TY[i],TZ[i]])*k_+(hat(tip[0]+.0,x)+[0,.0006,0])*(1-k_); q=p-[0,th[i],.006*min(1,th[i]/.03)]; k=np.linalg.norm(p-a); s0=(hat(ru[i]+.03,x)-a)/.03
    rows_t.append(np.vstack([bez(a,a+s0*k*.45,p-np.array([0,-.004,k*.35]),p,n=16)+[0,.0008,0],bez(p,p+[0,-th[i]*.12,.004*min(1,th[i]/.03)],q,n=6)[1:]])); rows_b.append(bez(q,q-[0,-.004,min(.05,k*.5)],b+[0,.006,.004],b,n=12))
put('black.blade',face_out(loft(rows_t),[0,1.0,1.6])); m=loft(rows_b); m=m if m[1][:,1].mean()<0 else (m[0],-m[1],m[2][:,::-1]); put('black.bladeu',m)
# --- door mirrors, carved from their outlines (mirror.py)
import mirror
for _k,_m in mirror.parts().items(): put(_k,_m)
# --- nose: grille behind the mouth, floor of the splitter
DM=.105
add('trim.gback',band,B,mouth.buffer(.002),gap=0,inset=DM,flange=False,cell=.03)
W=[]; ex=np.array(mouth.exterior.coords); ex=ex[(ex[:,0]>1e-4)|True]; E_=even(ex[:-1],.01); u,v=B.back(E_); X0,N0=band.eval(u,v),band.frame(u,v)[2]; keep=~((E_[:,0]<.002)&(np.roll(E_,-1,0)[:,0]<.002)); G=np.stack([X0-N0*d for d in (.0,.002,.05,DM)]); m=loft(G,closed=True); cen=band.eval(*B.back(np.array([[.35,(mouth.bounds[1]+mouth.bounds[3])/2]])))[0]; m=m if ((m[0]-[0,cen[1],0]-[0,0,0])*m[1])[:,1].sum()<0 else (m[0],-m[1],m[2][:,::-1]); idx=np.arange(len(E_)); bad=set(np.nonzero(~keep)[0]); f_=np.array([t for t in m[2] if not ({int(q)%len(E_) for q in t}&bad and {(int(q)+0)%len(E_) for q in t}<=({b for b in bad}|{(b+1)%len(E_) for b in bad}))]); put('trim.gwall',(m[0],m[1],f_))
y0,y1=mouth.bounds[1],mouth.bounds[3]
for k in (.30,.50,.70,.88): add('black.slat',band,B,mouth.intersection(rect(-.1,y0+(y1-y0)*k-.004,2,y0+(y1-y0)*k+.004)),gap=0,inset=.070,depth=.020,cell=.02)
for u_ in np.arange(.10,.75,.12): add('black.slat',band,B,mouth.intersection(rect(u_-.003,y0+(y1-y0)*.30,u_+.003,2)),gap=0,inset=.074,depth=.016,cell=.02)
add('black.nose',band,B,big(mouth.intersection(rect(-.1,y0-.01,2,y0+.012))),gap=0,inset=-.002,depth=.03,radius=.004,cell=.02)
# --- tail: diffuser under the bumper, shelf, blade, ribs, valance
zb=lambda x:float(np.interp(-abs(x),RBX[np.argsort(RBX[:,0]),0],RBX[np.argsort(RBX[:,0]),2]))
q=ring.exterior; uu=np.linspace(5.25,ub,60); RBX=band.eval(*B.back(np.c_[uu,np.full(60,.16)]))
edge_=[(2700,1672),(2722,1640),(2745,1612),(2768,1604),(2800,1604),(2900,1594),(3000,1584),(3105,1574),(3130,1579),(3155,1600),(3180,1632),(3205,1641),(3300,1632),(3400,1619)]
D3=np.array([at(p,lambda x:zb(x)-.012) for p in edge_]); D3=np.vstack([D3[D3[:,0]<-.03],[0,D3[-1,1],zb(0)-.012]]); print('diffuser edge',D3.round(3).tolist())
t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(D3,axis=0),axis=1))]; ts=np.linspace(0,t[-1],110); E3=np.stack([PI(t,D3[:,i])(ts) for i in range(3)],1)
sh=np.stack([np.stack([e,e+[0,.004,-.004],e+[0,.010,-.030],[e[0],max(e[1]+.022,.300),e[2]-RD-.012]]) for e in E3],0); m=loft(sh); m=m if m[1][:,1].mean()>0 else (m[0],-m[1],m[2][:,::-1]); put('trim.dshelf',m)
lowy=lambda x:np.interp(abs(x),[0,.18,.24,.60,.70],[.300,.300,.232,.232,.25]); vl=np.stack([np.stack([e,e-[0,.010,.001],e-[0,.016,.012],[e[0],min(e[1]-.02,lowy(e[0])+.01),e[2]-.050],[e[0],min(e[1]-.03,lowy(e[0])),e[2]-.075],[e[0]*.80,.205,e[2]-.42]]) for e in E3],0); m=loft(vl); m=m if m[1][:,2].mean()>0 else (m[0],-m[1],m[2][:,::-1]); put('black.dlip',(lambda M:M)(loft(np.stack([np.stack([e+[0,.0025,-.006],e+[0,.0015,.001],e-[0,.004,-.0025],e-[0,.010,.0005],e-[0,.013,.012]]) for e in E3],0)))); put('trim.dval',m)
for xr in (-.575,-.475,-.375,-.285):
    e=np.array([np.interp(xr,E3[:,0],E3[:,i]) for i in range(3)]); pr=np.array([e-[0,.013,.006],e-[0,.05,.012],[xr,lowy(xr)-.006,e[2]-.040],[xr,lowy(xr)-.010,e[2]-.12],e-[0,.013,.12]]); 
    for sx in (-1,1):
        P3=pr+[sx*.0045,0,0]; put('trim.drib',(P3,np.tile([sx,0,0.],(5,1)),np.array([[0,1,2],[0,2,3],[0,3,4]])[:, ::(1 if np.cross(P3[1]-P3[0],P3[2]-P3[0])[0]*sx>0 else -1)]))
    G=np.stack([pr[:4]+[-.0045,0,0],pr[:4]+[.0045,0,0]]); m=loft(G); m=m if m[1][:,2].mean()>0 else (m[0],-m[1],m[2][:,::-1]); put('trim.drib',m)
# --- wheel wells, floor
for (x,y,z),a in ((PIV['fl'],arf),(PIV['rl'],arr)):
    t_=np.linspace(-.35,np.pi+.35,48); prof=[(.402,-.93),(.408,-.90),(.410,-.60),(.40,-.57),(.10,-.56)]; G=np.array([[(px,.36+r_*np.sin(q),z+r_*np.cos(q)) for q in t_] for r_,px in prof]); m=loft(G); c0=np.array([-.75,.36,z]); m=(m if ((c0-m[0])*m[1]).sum()>0 else (m[0],-m[1],m[2][:,::-1])); put('trim.well',m)
fl3=np.array([(-.86,-.98),(-.86,.97),(-.56,.99),(-.56,1.86),(-.50,1.93),(0,1.95),(0,-2.16),(-.52,-2.09),(-.80,-1.95),(-.56,-1.88),(-.56,-1.00)])
import mapbox_earcut as ec
tri_=ec.triangulate_float64(fl3,np.array([len(fl3)],np.uint32)).reshape(-1,3); V=np.c_[fl3[:,0],np.where(fl3[:,1]<-1.9,.262,np.where(fl3[:,1]>1.9,.212,.185)),fl3[:,1]]; g=np.cross(V[tri_[0,1]]-V[tri_[0,0]],V[tri_[0,2]]-V[tri_[0,0]])[1]; put('trim.floor',(V,np.tile([0,-1.,0],(len(V),1)),tri_ if g<0 else tri_[:,::-1]))
# --- lettering on the tail panel and the badge on the nose
def bars(*b): return U([sg.Polygon(p) for p in b])
R4=lambda x0,y0,x1,y1:[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
LT=dict(T=bars(R4(0,.80,1,1),R4(.40,0,.60,.70)),E=bars(R4(0,.80,1,1),R4(0,.40,1,.60),R4(0,0,1,.20)),S=bars(R4(0,.80,1,1),R4(0,.42,.2,1),R4(0,.42,1,.60),R4(.8,0,1,.60),R4(0,0,1,.20)),L=bars(R4(0,0,.2,1),R4(0,0,1,.20)),A=bars(R4(0,.80,1,1),R4(0,0,.2,.62),R4(.8,0,1,.62),R4(0,.42,1,.62)))
pT,pA=ray('104',[(2250+892,480+301),(2250+1281,480+277)],band,B); vm=(pT[1]+pA[1])/2; print('letters',pT,pA)
pan=lambda q:.002+.055*ss((q[:,1]-lo_(q[:,0])-.004)/(.085)); hgt=.024; wd=.026; half=.118*2
for i,ch in enumerate('TESLA'):
    cx=(i-2)*.118
    for side_ in ((-1,1) if ch in 'S' else (1,)):
        g=shapely.affinity.translate(shapely.affinity.scale(LT[ch],wd,hgt,origin=(0,0)),cx-wd/2,pT[1]-hgt/2)
        # seen from behind the letters read left to right: car-left is -X, which is the reader's left
        if cx<=1e-6:
            gg=shapely.affinity.affine_transform(g.intersection(rect(-9,-9,0,9)),[1,0,0,1,ub,0]); 
            for q in (gg.geoms if hasattr(gg,'geoms') else [gg]):
                if q.area>1e-6: put('black.letter',cut(band,B,q,gap=0,inset=lambda z:pan(z)-.0012,cell=.006,step=.004,radius=.0003,depth=.002),mirror=False)
        if cx>=-1e-6:
            gg=shapely.affinity.affine_transform(g.intersection(rect(0,-9,9,9)),[-1,0,0,1,ub,0])
            for q in (gg.geoms if hasattr(gg,'geoms') else [gg]):
                if q.area>1e-6: V,N,F=cut(band,B,q,gap=0,inset=lambda z:pan(z)-.0012,cell=.006,step=.004,radius=.0003,depth=.002); put('black.letter',(V*[-1,1,1],N*[-1,1,1],F[:,::-1]),mirror=False)
        break
tee=U([sg.Polygon([(-.5,.36),(-.42,.44),(0,.5),(.42,.44),(.5,.36),(.40,.26),(.17,.20),(.10,.24),(0,-.62),(-.10,.24),(-.17,.20),(-.40,.26)])]).buffer(-.012).buffer(.012); hv=shapely.affinity.affine_transform(tee.intersection(rect(-9,-9,0,9)),[0,-.045,.045,0,.075,vh]) if 0 else None
for n_ in ('paint.tpanel','trim.gback','lens.bar','lens.tail','paint.gate'): print(n_,PARTS[n_][0][0][:,0].max().round(5),len(PARTS[n_]))
# Head-on photographs 044 and 055 and the published 1.920 m agree that the sheets came out too wide
# low down at the front wheels, where the side views say least about x. Drawn in by what they show.
_y=[0,.35,.5,.62,.7,.8,.9,1.0,3]; _d=[.012,.012,.013,.016,.017,.015,.008,0,0]
def _ss(a,b,t): t=np.clip((t-a)/(b-a),0,1); return t*t*(3-2*t)
def narrower(v):
    x=np.abs(v[:,0]); dy=np.interp(v[:,1],np.linspace(0,1.2,241),np.convolve(np.interp(np.linspace(-.05,1.25,261),_y,_d),np.ones(21)/21,'valid')); z=v[:,2]
    d=dy*_ss(-2.12,-1.85,z)*(1-.65*_ss(-1.35,-.9,z))*_ss(.72,.93,x); q=v.copy(); q[:,0]-=np.sign(v[:,0])*d; return q
for k in PARTS:
    if k.startswith(('mirror','paint.mir','black.mir')) or k.split('.')[1].startswith(('wheel','tyre','rim','hub','disc','cal')): continue
    for i,(v,n,*r) in enumerate(PARTS[k]):
        v=np.asarray(v,float); n=np.asarray(n,float); h=1e-4; q=narrower(v); J=np.stack([(narrower(v+h*e)-narrower(v-h*e))/(2*h) for e in np.eye(3)],2)
        m=np.linalg.solve(np.swapaxes(J,1,2),n[...,None])[...,0]; PARTS[k][i]=(q,m/np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-9),*r)
# the dark strip under the pillar gap stays under the paint, all along
from scipy.spatial import cKDTree as _T
_s=[(v,n) for k in('paint.fender','paint.rail','paint.hood') for v,n,*_ in PARTS.get(k,[])]; _v=np.vstack([q[0] for q in _s]); _n=np.vstack([q[1] for q in _s]); _t=_T(_v)
for i,(v,n,*r) in enumerate(PARTS['black.linerp']):
    d,j=_t.query(v,k=12); h=((v[:,None]-_v[j])*_n[j]).sum(2); w=np.exp(-(d/.006)**2)+1e-9; near=d[:,0]<.03
    m=(_n[j]*w[...,None]).sum(1); m/=np.linalg.norm(m,axis=1,keepdims=True); up=np.where(near,h.max(1),-1); down=np.maximum(0,up+.009)
    print('linerp tucked',float(down.max())); PARTS['black.linerp'][i]=(v-m*down[:,None],n,*r)
save('p2.npz')
