"""far.glb.bin: the car for traffic beyond 40 m, below 6,000 triangles. The same pieces as near by, laid on the same sheets without rims,
gaps or anything small, so that no hole opens and the outline stays. far.py ASSET_FOLDER"""
import sys,json,tools_path,numpy as np,car,wheel,shapely.geometry as sg
from pathlib import Path
from shapely import affinity
from tools.vehicles import far,panels as p,shapes as sh
from export import rename
out={}
def add(part,k,m,both=False):
    k=rename.get(k,k)
    for q in ([m,sh.mirror(m)] if both else [m]): out.setdefault((part,k),[]).append(q)
SKIP={'lens','within','bed','satin2'}; LAMP=('drl','beam','tail','brake','reverse','turn')
for fin,P,s,f,ins,both in car.REC:
    if fin in SKIP or (fin=='trim' and P.area<.02): continue
    lamp=fin.startswith(LAMP); big=fin in('paint','black','tint','windscreen','lampred')
    for g in ([P] if P.geom_type=='Polygon' else P.geoms):
        if g.area<(.0002 if lamp else .0030 if fin in('satin','chrome','badge') else .0012): continue
        step=.13 if g.area>.15 else .07 if g.area>.03 else .05 if fin in('satin','chrome') else .035
        try: v,n,t=p.bare(s,f,g.buffer(0),cell=.27 if s is car.W else .3,step=step,inset=(ins if getattr(ins,'keep',0) else 0. if callable(ins) else (float(ins)-(0 if big else .003))))
        except Exception as e: print('left out',fin,round(g.area,4),e); continue
        if getattr(ins,'keep',0): n=sh.smoothn(v,t); n[np.abs(v[:,0])<.002,0]=0; n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
        if len(t): add('body',fin,(v,n,t),both)
# grille, intake and slits are dark holes near by: here they are laid 10 mm behind the paint
for fin,P,s,f,ins,both in car.REC:
    if fin in('within','bed') and P.area>.004:
        for g in ([P] if P.geom_type=='Polygon' else P.geoms): v,n,t=p.bare(s,f,g.buffer(.006),cell=.3,step=.08,inset=.012); add('body',fin,(v,n,t),both)
def coarse(s,nu,nv):
    u,v=np.meshgrid(np.linspace(s.tu[0],s.tu[-1],nu),np.linspace(s.tv[0],s.tv[-1],nv),indexing='ij'); return sh.grid(s.eval(u.ravel(),v.ravel()).reshape(nu,nv,3))
q=car.skins.fn(car.sedge)(np.linspace(0,.42,5)); add('body','brake',sh.face(sh.skin([q+[0,-.020,-.002],q+[0,-.034,-.016]],[1]),(0,1.4,6)),True)
add('body','paint',sh.face(coarse(car.T1,12,4),(0,6,2.2)),True); add('body','black',sh.face(coarse(car.T2,10,2),(0,0,4)),True)
for k in range(2):      # pillars beside the screens
    a,b=[(car.wa[::6],car.pa[::6]),(car.ke[::8],car.be[::8])][k]; add('body','black',sh.face(sh.skin([a,b],[1]),[(3,1.6,-3),(4,1.4,5)][k]),True)
i=np.linspace(0,59,7).astype(int); r=car.base+np.c_[0*car.lift,car.lift,0*car.lift]; add('body','black',sh.tube(r[i],np.array([(-.016,-.012),(.016,-.012),(0,.014)])),True)
z=np.array([-.98,-.84,.95,1.06]); board=np.stack([np.c_[[.93,1.03,1.03,.95],np.full(4,.288),z],np.c_[[.93,1.03,1.03,.95],np.full(4,.262),z],np.c_[np.full(4,.86),np.full(4,.27),z]]); add('body','paint',sh.face(sh.grid(board[:2]),(5,.3,0)),True)
top_=np.stack([np.c_[np.full(4,.90),np.full(4,.292),z],board[0]]); add('body','trim',sh.face(sh.grid(top_),(1,5,0)),True)
P_=car.P_[[0,8,20,30,34]][:,::6]; v,n,f_=sh.grid(P_,closed=True); m=(v,n,f_) if ((v-[1.04,1.26,-.72])*n).sum()>0 else (v,-n,f_[:,::-1]); add('body','paint',m,True)
add('body','black',sh.tube(car.arm[::6],sh.oval(.06,.02,4)),True); add('body','paint',sh.face(sh.grid(car.secs[::6][:,[0,2,4]]),(3,1.7,2)))
for o,z0 in ((car.fo,-1.5745),(car.ro,1.5745)):         # wheel houses, a dark arch and its back
    u,vv=car.FW.back(np.clip(o[1:-1:6],[0,0],[car.X,car.top])); e=car.W.eval(u,vv)-[.018,0,0]; i=e*[0,1,1]+[.62,0,0]; add('body','within',sh.face(sh.grid(np.stack([e,i],1)),(.8,.35,z0)),True)
add('body','within',sh.face(sh.grid(np.array([[[-.6,.30,-2.2],[.6,.30,-2.2]],[[-.6,.30,2.3],[.6,.30,2.3]]])),(0,-5,0))); box=lambda x:np.array([[[x,.30,-2.2],[x,.85,-2.2]],[[x,.30,2.3],[x,.85,2.3]]]); add('body','within',sh.face(sh.grid(box(.6)),(5,.5,0)),True)
from tools.vehicles import wheels as w
arms=[affinity.rotate(wheel.ARM.simplify(.006),72*k,origin=(0,0)) for k in range(5)]
tyre=w.lathe([(.262,-.004),(.300,.012),(.345,.012),(.3767,-.012),(.3767,-.225),(.30,-.25)],22); tyre=w.orient(tyre,lambda V:np.c_[(V[:,0]+.12)*2,V[:,1:]])
disc=w.lathe([(.010,-.026),(.13,-.018),(.274,-.006)],20); disc=w.orient(disc,lambda V:np.tile([1.,0,0],(len(V),1)))
def flat(g): v2,t=sh.fill(g); v=np.c_[-.002-.02*np.clip(1-np.hypot(*v2.T)/.25,0,1)**1.3,v2]; return v,np.tile([1.,0,0],(len(v),1)),t if (lambda a,b:a[0]*b[1]-a[1]*b[0])(v2[t[0,1]]-v2[t[0,0]],v2[t[0,2]]-v2[t[0,0]])>0 else t[:,::-1]
for end,s_,z in (('fl',-1,-1.5745),('fr',1,-1.5745),('rl',-1,1.5745),('rr',1,1.5745)):
    for k,l in (('rubber',[tyre]),('rim',[disc]),('machined',[flat(a) for a in arms])):
        for m in l: add('wheel-'+end,k,wheel.place(m,s_,car.WX,car.WY,z))
# shade: what the near car has at the nearest place that faces the same way
from scipy.spatial import cKDTree
a=Path(sys.argv[1]); near={}
for g,k,v,n,f,sn in far.rows(a/'body.glb.bin'): near.setdefault(k,[]).append((v,n,sn))
rows=[]
for (g,k),l in out.items():
    v,n,f=sh.join(*l); n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); q=near.get(k); used,inv=np.unique(np.asarray(f),return_inverse=True); v,n,f=v[used],n[used],inv.reshape(-1,3)
    if q: V,N,Z=[np.concatenate([b[i] for b in q]) for i in range(3)]; d,j=cKDTree(np.c_[V,N*.05]).query(np.c_[v,n*.05],k=6); seen=np.median(Z[j],1)
    else: seen=np.ones(len(v))
    if k=='paint': seen=np.maximum(seen,.45)
    rows.append((g,k,v.astype(np.float32),n.astype(np.float32),f.astype(np.uint32),None,seen.astype(np.float32),None))
t=sum(len(r[4]) for r in rows); by={}; [by.__setitem__(r[1],by.get(r[1],0)+len(r[4])) for r in rows]; size=far.glb(rows,str(a/'far.glb.bin')); print(t,'triangles',size//1024,'KB',sorted(by.items(),key=lambda q:-q[1]))
