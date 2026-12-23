"""The door mirror, carved from thirteen outlines of it folded and then swung open. Run on its own it writes mirror.npz."""
import os,sys; sys.path.insert(0,os.environ['ATUM_WORLD']+'/tools'); from vehicles import carve; import shapely,shapely.geometry as sg
if __name__=='__main__': from mirset import *
else: import numpy as np
if __name__=='__main__': from scipy.spatial.transform import Rotation as R
PIVOT=np.array([-.948,0,-.687]); SWING=38.
def ss(x): x=np.clip(x,0,1); return x*x*(3-2*x)
if __name__=='__main__':
    O,N,S=planes(HEAD); S=np.array([v+('R' if o[0]*CT[0]<0 else '') for v,o in zip(S,O)]); S=np.array(['044' if v=='044R' else v for v in S])
    nv,h,miss,mv=carve.fit(O,N,S,CT,slack={v:(.004 if v in NEARV else .03) for v in set(S)}); print('outline miss mm rms',round(1e3*np.sqrt((miss**2).mean()),2))
    # the open mirror (102) shows the side the folded ones hide: turned back about the hinge, and no farther off than its camera
    k=So=='102'; Q_=R.from_euler('y',SWING,degrees=True); back=lambda q:Q_.apply(q-PIVOT)+PIVOT; O=np.vstack([O,back(Oo[k])]); N=np.vstack([N,Q_.apply(No[k])]); S=np.r_[S,So[k]]
    nv,h,miss,mv=carve.fit(O,N,S,CT,slack={v:(.004 if v in NEARV else .015 if v=='102' else .03) for v in set(S)}); print('with 102',round(1e3*np.sqrt((miss**2).mean()),2),{q:(1e3*mv[q]).round(0).astype(int).tolist() for q in mv})
    d=((O-CT)*N).sum(1); nn=N*np.sign(d)[:,None]; ball=carve._Ball(); m=ball.read(nn)@h; 
    ok=nn[:,1]>-.12; n0,d0=carve.opened(np.vstack([nn[ok],[[0,-1,0]]]),np.r_[m[ok],.12],.008); q=(n0[:,1]>-.05); n0,d0=n0[q],d0[q]
    base=lambda p:p[:,1]-(1.0695+.055*(p[:,2]+.66)); SPLIT=1.145; TH=.031
    # the glass plane rests on the inner edge and the tail: from the tail straight across to the inner corner, as photo 101 shows it, which takes at most 8 mm off the carved shape
    _v,_=carve.sphere(5); hull=np.array(sg.MultiPoint((_v*carve.Body(CT,n0,d0).reach(_v)[:,None])[:,[0,2]]).convex_hull.simplify(.0025).exterior.coords); e_=np.diff(hull,axis=0); L_=np.hypot(*e_.T); o_=np.c_[e_[:,1],-e_[:,0]]/L_[:,None]; o_*=np.sign((o_*hull[:-1]).sum(1))[:,None]; g_=(o_>.35).all(1); i_=np.argmax(L_*g_); a_=hull[i_] if hull[i_][1]>hull[i_+1][1] else hull[i_+1]; b_=hull[np.argmax(hull[:,0])]; c_=np.array([a_[1]-b_[1],b_[0]-a_[0]]); c_/=np.linalg.norm(c_); nr=np.array([c_[0],0,c_[1]]); dr=float(c_@a_)-.0012; print('most cut away mm',1e3*(hull@c_-dr).max().round(4)); print('glass plane',np.degrees(np.arctan2(nr[2],nr[0])).round(1),'long',L_[i_].round(3),'open, turned in',(90-np.degrees(np.arctan2(nr[2],nr[0]))-SWING).round(1))
    top=carve.Body(CT,np.vstack([n0,nr[None]]),np.r_[d0,dr])
    # the black tray under it: the same sides carried down, turned under with a soft corner
    th=np.radians(np.arange(0,360,4)); ring=np.c_[np.cos(th),0*th,np.sin(th)]; nb=np.array([0,-1,.055]); nb/=np.linalg.norm(nb); db=float((np.array([0,1.0695-TH+.055*(CT[2]+.66),0])-[0,CT[1],0])@nb); p=CT+unit_*0 if False else None
    u=ring+0.; u[:,1]=-.40; u/=np.linalg.norm(u,axis=1)[:,None]; sec=u*top.reach(u)[:,None]; hs=(sec@ring.T).max(0); RR=.018; nn,dd=[nb],[db]
    for e in np.radians([15,30,45,60,75]): nn+=list(ring*np.cos(e)+nb*np.sin(e)); dd+=list((hs-RR)*np.cos(e)+(db-RR)*np.sin(e)+RR)
    nn=np.array(nn); keep=(nn@nr<np.cos(np.radians(3)))|(np.arange(len(nn))==0); body=carve.Body(CT,np.vstack([n0,nr[None],nn[keep]]),np.r_[d0,dr,np.array(dd)[keep]]); V,Nn,F=body.mesh(6); print('folded',V.min(0).round(4),V.max(0).round(4),len(F))
    rear=lambda p:dr-.0105-(p-CT)@nr; G=.0011; P_={}
    bul=.0024*np.exp(-np.maximum(V[:,1]-SPLIT,0)/.009)*ss((V[:,2]+.68)/.10)*(V[:,1]>SPLIT-.004)*np.clip(1-3*np.maximum(Nn@nr-.6,0),0,1)
    P_['paint.mircap']=carve.piece(V+Nn*bul[:,None],Nn,F,[(lambda p:p[:,1]-SPLIT-G,.0013),(lambda p:rear(p)-G,.0013)])
    P_['paint.mirlow']=carve.piece(V,Nn,F,[(lambda p:SPLIT-G-p[:,1],.0010),(lambda p:rear(p)-G,.0013),(lambda p:base(p)-G,.0012)])
    # arm in plan, metres; the tray gives way to it folded and open
    ARM=np.array([(-.780,-.8700),(-.8135,-.8700),(-.826,-.862),(-.856,-.832),(-.900,-.778),(-.945,-.724),(-.968,-.700),(-.983,-.682),(-.984,-.664),(-.970,-.648),(-.945,-.641),(-.900,-.652),(-.860,-.668),(-.780,-.665)]); arm=sg.Polygon(ARM).buffer(-.004).buffer(.004)
    Q=R.from_euler('y',SWING,degrees=True); op=lambda p:Q.inv().apply(p-PIVOT)+PIVOT; fo=lambda p:Q.apply(p-PIVOT)+PIVOT
    arm_open=sg.Polygon(fo(np.c_[ARM[:,0],0*ARM[:,0],ARM[:,1]])[:,[0,2]]); clear=arm.union(arm_open).union(sg.Point(PIVOT[0],PIVOT[2]).buffer(.0385)).buffer(.0025); bd=clear.boundary
    def off(p): q=shapely.points(p[:,[0,2]]); return shapely.distance(bd,q)*np.where(shapely.contains(clear,q),-1,1)
    lip=V+Nn*.0012
    P_['black.mirtray']=carve.piece(lip,Nn,F,[(lambda p:-base(p)-G,.0012),(lambda p:rear(p)-.0004,.0008),(off,.0015)],wall=.02)
    P_['black.mirrim']=carve.piece(V,Nn,F,[(lambda p:-rear(p)+0*G,.0010),(lambda p:dr-(p-CT)@nr,.0028)],wall=.003)
    c=V-Nn*.0035; P_['black.mircore']=carve.split(c,Nn,F,np.minimum(base(c)+.002,dr-.004-(c-CT)@nr))
    # glass: the rear outline drawn in, set back a little, turned towards the driver
    ex=np.array([nr[2],0,-nr[0]]); ey=np.array([0,1.,0]); pts=V[np.abs((V-CT)@nr-dr)<4e-4]; pl=sg.MultiPoint(np.c_[(pts-CT)@ex,(pts-CT)@ey]).convex_hull; cx=np.array(pl.centroid.coords)[0]
    loop=lambda g,m=220:np.array([g.exterior.interpolate(t,normalized=True).coords[0] for t in np.arange(m)/m])
    g0=pl.buffer(-.0028); gl=pl.buffer(-.0112).buffer(-.012).buffer(.012); ang=np.linspace(0,2*np.pi,240,endpoint=False)
    def ray(g): r=np.array([np.array(sg.LineString([cx,cx+.5*np.array([np.cos(q),np.sin(q)])]).intersection(g.exterior).coords)[0] for q in ang]); return r
    lift=lambda q,back:CT+np.outer(q[:,0],ex)+np.outer(q[:,1],ey)+np.outer(np.full(len(q),dr-back),nr)
    A_,B_=ray(g0),ray(gl); print('glass',np.array(pl.bounds).round(3),np.array(gl.bounds).round(3),cx.round(3),len(pts)); full=sg.MultiPoint(np.c_[(pts-CT)@ex,(pts-CT)@ey]).convex_hull.buffer(-.0026); A_=ray(full)
    rows=[lift(A_,0),lift(A_*.5+B_*.5,.0002),lift(B_*.93+A_*.07,.0004),lift(B_*.985+A_*.015,.0010),lift(B_,.0022),lift(B_,.0060)]; W=np.array(rows); r_,m_=W.shape[:2]; idx=np.arange(r_*m_).reshape(r_,m_); f=[]
    for i in range(r_-1):
        a_,b_=idx[i],idx[i+1]; a1,b1=np.roll(a_,-1),np.roll(b_,-1); f+=[np.c_[a_,b_,a1],np.c_[a1,b_,b1]]
    f=np.vstack(f); v=W.reshape(-1,3); n=carve.normals(v,f); f=f if (n[:m_]@nr).mean()>0 else f[:,::-1]; n=carve.normals(v,f); P_['black.mirface']=(v,n,f)
    from panels import mesh2d; q_,t_=mesh2d(B_ if sg.Polygon(B_).exterior.is_ccw else B_[::-1],[],.012); v=lift(q_,.0042); nn_=np.tile(nr,(len(v),1)); g=np.cross(v[t_[:,1]]-v[t_[:,0]],v[t_[:,2]]-v[t_[:,0]])@nr; P_['mirror.glass']=(v,nn_,t_ if g.sum()>0 else t_[:,::-1])
    P_={k:(op(v),Q.inv().apply(n),f) for k,(v,n,f) in P_.items()}
    # the arm, which stays with the door: top a little domed, front turned under
    import mapbox_earcut as ec; q=np.array(arm.buffer(0).exterior.coords)[:-1]; m_=260; lp=loop(arm,m_); lp=lp if sg.Polygon(lp).exterior.is_ccw else lp[::-1]; along=lambda p:np.clip((-.80-p[:,0])/.17,0,1); yt=lambda p:1.0590+.0062*along(p); yb=lambda p:1.0225+.0125*along(p)
    prof=[(.020,.0010),(.010,.0006),(.0045,-.0004),(.0016,-.0022),(.0003,-.0050)]; rows=[]
    def inn(d): g=arm.buffer(-d); return np.array([np.array(g.exterior.interpolate(g.exterior.project(sg.Point(*p))).coords[0]) for p in lp])
    for d_,y in prof: p=inn(d_); rows.append(np.c_[p[:,0],yt(p)+y,p[:,1]])
    for d_,y in [(.0000,.0150),(.0012,.0075),(.0045,.0025),(.011,.0002),(.020,0)]: p=inn(d_); rows.append(np.c_[p[:,0],yb(p)+y,p[:,1]])
    W=np.array(rows); r_=len(W); idx=np.arange(r_*m_).reshape(r_,m_); f=[]
    for i in range(r_-1): a_,b_=idx[i],idx[i+1]; a1,b1=np.roll(a_,-1),np.roll(b_,-1); f+=[np.c_[a_,b_,a1],np.c_[a1,b_,b1]]
    v=W.reshape(-1,3); f=np.vstack(f)
    for i,w in ((0,1),(r_-1,-1)): t_=ec.triangulate_float64(W[i][:,[0,2]],np.array([m_],np.uint32)).reshape(-1,3).astype(int); f=np.vstack([f,idx[i][t_]])
    ce=np.array([-.9,1.045,-.74]); 
    n=carve.normals(v,f[:(r_-1)*m_*2]); sgn=np.sign((n[2*m_:7*m_]*(v[2*m_:7*m_]-np.c_[inn(.018),W[5][:,1]][:,[0,2,1]].repeat(1,0)[np.tile(np.arange(m_),5)])).sum()); f[:(r_-1)*m_*2]=f[:(r_-1)*m_*2] if sgn>0 else f[:(r_-1)*m_*2][:,::-1]
    for s0,w in (((r_-1)*m_*2,1),):
        g=np.cross(v[f[s0:,1]]-v[f[s0:,0]],v[f[s0:,2]]-v[f[s0:,0]])[:,1]; hi=v[f[s0:,0],1]>1.045; bad=(g>0)!=hi; f[s0:][bad]=f[s0:][bad][:,::-1]
    v[:,2]+=-.60*(1.0578-v[:,1])*np.clip((-.80-v[:,2])/.05,0,1)   # its front follows the shut line, which leans
    P_['black.mirfoot']=(v,carve.normals(v,f),f)
    al=np.vstack([p[0] for k,p in P_.items() if k!='black.mirfoot']); print('open',al.min(0).round(4),al.max(0).round(4),'(Tesla: 1.0645 half width)')
    np.savez('mirror.npz',**{f'{k}|{j}':x for k,m in P_.items() for j,x in enumerate(m)}); print({k:len(m[2]) for k,m in P_.items()})
def parts():
    Z=np.load('mirror.npz'); return {k:tuple(Z[f'{k}|{j}'] for j in range(3)) for k in dict.fromkeys(q.split('|')[0] for q in Z.files)}
