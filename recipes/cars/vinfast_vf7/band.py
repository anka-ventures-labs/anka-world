"""The wall round the car, right half: one smooth sheet from the middle of the nose round to the middle of the tail."""
import sys,json,numpy as np
import os; from pathlib import Path
sys.path.insert(0,os.path.join(os.environ.get('ATUM') or next((str(p) for p in Path(__file__).resolve().parents if (p/'tools/vehicles').is_dir()),'.'),'tools'))
from sheets import lofted,outside
from vehicles import skim
from trace import K,resamp
A=np.array
L3={n:A(p)*[-1,1,1] for n,p in json.load(open('lines3.json')).items()}
for _k in ("intake","stripRC"): pass
X3={n:A(p) for n,p in json.load(open('cam0_pts.json')).items()}
O=json.load(open('outlines.json'))
# rough places: bottom .. top at stations round the car
B=[(0,.24,-2.17),(.3,.24,-2.14),(.55,.245,-2.06),(.74,.25,-1.93),(.85,.25,-1.80),(.89,.25,-1.55),(.895,.22,-1.2),(.88,.21,-.85),(.87,.21,-.3),(.865,.21,.2),(.87,.21,.7),(.89,.21,1.1),(.90,.24,1.45),(.89,.27,1.75),(.84,.27,1.95),(.72,.27,2.07),(.45,.27,2.17),(0,.27,2.21)]
C=[(0,.56,-2.24),(.3,.56,-2.20),(.6,.56,-2.10),(.79,.56,-1.97),(.87,.56,-1.83),(.905,.56,-1.55),(.915,.56,-1.2),(.915,.56,-.85),(.905,.56,-.3),(.905,.56,.2),(.91,.56,.7),(.92,.56,1.1),(.93,.56,1.45),(.925,.58,1.75),(.875,.58,1.98),(.74,.58,2.11),(.45,.58,2.21),(0,.58,2.25)]
D=[(0,.72,-2.25),(.3,.72,-2.20),(.6,.72,-2.08),(.79,.73,-1.95),(.875,.74,-1.80),(.905,.76,-1.55),(.915,.78,-1.2),(.918,.76,-.85),(.905,.78,-.3),(.90,.78,.2),(.905,.80,.7),(.915,.82,1.1),(.92,.84,1.45),(.915,.84,1.72),(.865,.84,1.97),(.72,.84,2.1),(.45,.84,2.18),(0,.84,2.22)]
E=[(0,.78,-2.25),(.3,.785,-2.18),(.58,.80,-2.06),(.76,.82,-1.92),(.84,.86,-1.78),(.875,.90,-1.5),(.885,.95,-1.2),(.905,.95,-.87),(.90,.97,-.3),(.89,.99,.22),(.89,1.0,.7),(.895,1.02,1.1),(.89,1.05,1.42),(.86,1.05,1.72),(.79,1.05,1.98),(.67,1.06,2.12),(.40,1.05,2.22),(0,1.05,2.25)]
T=[(0,.835,-2.215),(.28,.84,-2.16),(.555,.858,-2.045),(.725,.875,-1.91),(.80,.90,-1.77),(.808,.985,-1.56),(.81,1.085,-1.2),(.825,1.092,-.87),(.832,1.128,-.29),(.812,1.15,.24),(.79,1.165,.6),(.755,1.19,1.1),(.70,1.28,1.38),(.662,1.311,1.6),(.63,1.25,1.84),(.61,1.19,1.96),(.35,1.162,2.07),(0,1.155,2.11)]
M=A([-1,1,1])
class Mir:   # photographs show the left side; the sheet is the right one, so the camera is reflected
    def __init__(s,c): s.c=c; s.place=c.place*M
    def sight(s,p): return s.c.sight(p)*M
    def project(s,p): return s.c.project(A(p)*M)
def onplane(v,p,ax,val):
    c=K[v.rstrip("'")]; c=c if v.endswith("'") else Mir(c); d=c.sight(A(p,float)); o=c.place; t=(val-o[ax])/d[:,ax]; return o+d*t[:,None]
KV=[0,.2,.4,.55,.7,.8,.88,.94,1.0]
def build(stiff=8e-3,verbose=True):
    bu=[0,1.6,2.9,3.9,5.0,6.4,8,10,11.5,12.6,13.4,14,14.6,15.2,16,17]
    S=outside(lofted([B,C,D,E,T],A(bu),KV,nu=300,nv=90),A([0,.7,0]))
    pts=[];w=[];tag=[]
    def add(name,p,wt=1.0):
        p=A(p,float).reshape(-1,3).copy(); pts.append(p); w.extend([wt]*len(p)); tag.extend([name]*len(p))
    for nme in ('doorF','doorB','doorR','clad','belt','flap','archR','quarter','hatchL','hatchS','panelT','tri','clamp','stripRC','stripRT','stripRB','stripB','lampO','bonnet','seamF','seamR'):
        q=resamp(L3[nme],.03); add(nme,q[q[:,0]>.03],.5 if nme in('stripRC','stripRT','stripRB','clamp') else 1)
    p=L3['archF']; add('archF',resamp(p[(p[:,2]<-1.6)&(p[:,0]>.8)],.03))
    q=L3['stripT']; add('stripT',resamp(q[q[:,0]<.79],.03),.3); add('top',T[:4],.3)
    p=L3['intake']; add('intake',resamp(p[p[:,0]>.05],.03),1)
    p=L3['chinT']; add('chinT',resamp(p[p[:,0]<.85],.03),.6)
    for k in ('hf_l','hr_l','sl_l','tl_l','fbr_l','ftf_l','ftr_l'):
        if k in X3: add('m_'+k,X3[k]*[-1,1,1],1)
    add('bot',[b for b in B if b[2]<-1.7 or b[2]>1.5],.3)
    add('cent',[(0,.915,2.25),(0,1.153,2.11),(.3,1.160,2.08),(0,1.112,2.192),(.3,1.114,2.176),(.5,1.118,2.12),(0,1.070,2.272),(.226,1.070,2.262),(.45,1.070,2.222),(.6,1.070,2.168),(0,.605,-2.225),(0,.64,-2.235),(0,.45,-2.22)],1); add('sillT',resamp(L3['sillT'],.05),.2)
    pts=np.vstack(pts); w=A(w); tag=A(tag)
    S.fit(pts,w,stiff=stiff,centre=('u0','u1'),rounds=8)
    pl=[];nm=[]
    for name,v,inside,wh in (('sideF','g4',(2560,1500),lambda P:P[:,2]<0),('sideB','g9',(1050,1800),lambda P:P[:,2]>.8),('hipO','g9',(1240,1350),lambda P:P[:,2]>.8),('sideFar','far',(3200,1700),lambda P:P[:,2]<0),('tailO','g7',(3400,1600),lambda P:P[:,2]>1),('hip5','g5',(3150,1250),lambda P:P[:,2]>.9)):
        pl.append(skim.planes(Mir(K[v]),A(O[name]['tr'][v]),inside,n=40,where=wh)); nm.append(name)
    if verbose: print('outlines before',{n:(round(float(np.median(q))*1000),round(float(np.abs(q).max())*1000)) for n,q in zip(nm,[skim.touch(S,q)[0] for q in pl])})
    m,o=skim.fit(S,pts,w,pl,hold=1.0,stiff=stiff*20,centre=('u0','u1'),rounds=10)
    if verbose:
        for t in dict.fromkeys(tag): print(t,'med',round(np.median(m[tag==t])*1000,1),'max',round(m[tag==t].max()*1000,1),end='; ')
        print('\noutlines',{n:(round(float(np.nanmedian(q))*1000,1),round(float(np.nanmax(np.abs(q)))*1000)) for n,q in zip(nm,o)})
    return S
def zebra(S,out,views=('side','front','rear')):
    import cv2
    N=S.N.reshape(*S.shape,3); Pq=S.P.reshape(*S.shape,3); ims=[]
    for name in views:
        a,b,fa=dict(side=((0,0,1),(0,1,0),(1,0,0)),front=((1,0,0),(0,1,0),(0,0,-1)),rear=((-1,0,0),(0,1,0),(0,0,1)))[name]
        sc=310;im=np.full((420,1500 if name=='side' else 520,3),255,np.uint8); sc=310
        U=Pq@A(a,float); V=Pq@A(b,float); n=N@A(fa,float); R=2*n[...,None]*N-A(fa,float); sky=np.clip(R[...,1]*.5+.5,0,1); st=(np.sin(sky*40)>0)*60+sky*150
        x=(U*sc+(750 if name=='side' else (30 if name=='front' else 490))).astype(int); y=(400-V*sc).astype(int)
        for i in range(x.shape[0]-1):
            for j in range(x.shape[1]-1):
                if n[i,j]>0: cv2.fillConvexPoly(im,np.int32([(x[i,j],y[i,j]),(x[i+1,j],y[i+1,j]),(x[i+1,j+1],y[i+1,j+1]),(x[i,j+1],y[i,j+1])]),(int(st[i,j]),)*3)
        ims.append(im)
    rows=[ims[0]]
    if len(ims)==3: rows.append(np.hstack([ims[1],ims[2],np.full((420,460,3),255,np.uint8)]))
    cv2.imwrite(out,np.vstack(rows))
if __name__=='__main__':
    S=build(); print('width',S.P[:,0].max(),'z',S.P[:,2].min(),S.P[:,2].max()); np.savez('band.npz',C=S.C,tu=S.tu,tv=S.tv); zebra(S,'c/band.png')
