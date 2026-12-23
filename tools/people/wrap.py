"""Move the fitted head, neck and chest onto the captured skin with a smooth offset."""
import sys; sys.path.insert(0,'lab')
from scan import *; import igl,scipy.sparse as sp,scipy.sparse.linalg as sl; from seg import adj,vote
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); v,f,_,_=load(KEY,mk['stem']); lab=np.load(ROOT+KEY+'/labels.npy')
b=dict(np.load(ROOT+KEY+'/body3.npz',allow_pickle=True)); P,F,part=b['P'].astype(float),b['F'],b['part']; n0=normals(P,F)
L=np.load(ROOT+KEY+'/mhr_landmarks.npz'); q=np.load(ROOT+KEY+'/marks.npz')['scan'][L['index']]; ok=~np.isnan(q[:,0]); tri,bary,q,idx=L['tri'][ok],L['bary'][ok],q[ok],L['index'][ok]
EYES=[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7,263,466,388,387,386,385,384,398,362,382,381,380,374,373,390,249]; LIPS=[61,146,91,181,84,17,314,405,321,375,291,185,40,39,37,0,267,269,270,409,78,95,88,178,87,14,317,402,318,324,308,191,80,81,82,13,312,311,310,415]
OVAL=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
w=np.full(len(idx),.4); w[np.isin(idx,EYES)]=0; w[np.isin(idx,LIPS)]=3; w[np.isin(idx,OVAL)]=0; w[idx>=468]=0
from scipy.spatial import cKDTree
# captured skin only, away from its edge with hair and cloth, and not the eyeballs
A=adj(f,len(v)); s=(lab==0).astype(np.float32)
for _ in range(14): s=np.minimum(s,(A@s)/np.maximum(np.asarray(A.sum(1)).ravel(),1))
good=s>.9; eyes=[]; fine=np.load(ROOT+KEY+'/fine.npz')['scan']
def ring(ids):
    r=fine[ids]; return r[~np.isnan(r[:,0])]
for ids in (EYES[:16],EYES[16:]):
    r=ring(ids); c=r.mean(0); ax=np.ptp(r[:,0])/2; ay=np.ptp(r[:,1])/2; eyes.append((c,ax,ay)); good&=~((((v[:,0]-c[0])/(ax*1.02))**2+((v[:,1]-c[1])/(ay*1.05))**2<1)&(np.abs(v[:,2]-c[2])<.03))
hc=P[part=='head'].mean(0)+[0,-.01,0]
if 'strand' in mk:          # a loose lock over the forehead: x,y points from the head's middle, nothing beyond it is skin
    k=np.array(mk['strand'])[::-1]; y_=v[:,1]-hc[1]; good&=~((y_>k[0,1])&(v[:,0]-hc[0]>np.interp(y_,k[:,1],k[:,0])))
fg=f[good[f].all(1)]; used=np.unique(fg); re=-np.ones(len(v),int); re[used]=np.arange(len(used)); sv,sf=v[used].astype(float),re[fg]; sn=normals(sv,sf); print('skin faces',len(sf))
N=len(P); M=adj(F,N).astype(float); lap=sp.diags(np.asarray(M.sum(1)).ravel())-M; lap=sp.diags(1/np.asarray(M.sum(1)).ravel())@lap; Q=lap.T@lap
move=np.isin(part,['head','neck'])|((part=='trunk')&(P[:,1]>mk['chest']))|((part=='arm')&(P[:,1]>mk['chest']+.12))
base=np.load('mhr/assets/lod1.npz')['base_shape']/100.; front=base[:,2]>base[part=='head'][:,2].max()-.083; may=move&((part!='head')|front)
E=np.load('lab/mhr_eyes.npz'); lr=[];lt=[]
def arc(p,k): s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; return np.stack([np.interp(k*s_[-1],s_,p[:,i]) for i in range(3)],1)
for name,ids in (('r',EYES[:16]),('l',EYES[16:])):
    lp=E['loop_'+name]; r=ring(ids); B0=base[lp]
    def halves(p,x):          # upper and lower run, both from the smaller x corner to the larger
        a,c=x.argmin(),x.argmax(); q1=np.roll(np.arange(len(x)),-a); k=(c-a)%len(x); up,dn=q1[:k+1],np.r_[q1[k:],q1[0]][::-1]
        return (up,dn) if p[up][:,1].mean()>p[dn][:,1].mean() else (dn,up)
    for a,c in zip(halves(B0,B0[:,0]),halves(r,r[:,0])):
        k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(B0[a],axis=0),axis=1))]; g_=arc(r[c],k/k[-1]); ce=r.mean(0); lr+=list(lp[a]); lt+=list(g_+(ce-g_)*.03+[0,0,-.0012])
lr=np.array(lr); lt=np.array(lt); BL=sp.csr_matrix((np.ones(len(lr)),(np.arange(len(lr)),lr)),(len(lr),N)); print('lid points',len(lr))
for _ in range(25): As=adj(sf,len(sv)); sv=.5*sv+.5*(As@sv)/np.asarray(As.sum(1)).ravel()[:,None]
B=sp.csr_matrix((bary.ravel(),(np.repeat(np.arange(len(tri)),3),tri.ravel())),(len(tri),N))
X=P.copy()
ld=np.sqrt(igl.point_mesh_squared_distance(q,sv,sf.astype(np.int64))[0]); r0=q-B@P; bad=(ld>.003)|(np.linalg.norm(r0-np.median(r0,0),axis=1)>.012); bad&=~np.isin(idx,LIPS); print('landmarks dropped (on hair):',idx[bad&(w>0)]); w[bad]=0
# edge of the captured skin: a nearest point there means the real one is missing
ed=np.sort(np.vstack([sf[:,[0,1]],sf[:,[1,2]],sf[:,[2,0]]]),1); ue,ct=np.unique(ed,axis=0,return_counts=True); rim=np.zeros(len(sv),bool); rim[ue[ct==1].ravel()]=True
Nb=(M>0).astype(float); deg=np.asarray(Nb.sum(1)).ravel()
hd=part=='head'; zf=base[hd][:,2].max(); fade=np.ones(N); fade[hd]=np.clip((base[hd][:,2]-(zf-.083))/.02,0,1)
hold=np.where(hd,1e-4+.004*(1-np.clip((base[:,2]-(zf-.15))/.06,0,1)),1e-5)
for it,(lam,cut) in enumerate([(30,.012)]*3+[(6,.010)]*4+[(1.,.006)]*5+[(.6,.004)]*6+[(.3,.003)]*6):
    nn=normals(X,F); d,fi,cp=igl.point_mesh_squared_distance(X,sv,sf.astype(np.int64))[:3]; d=np.sqrt(d); tn=np.cross(sv[sf[:,1]]-sv[sf[:,0]],sv[sf[:,2]]-sv[sf[:,0]])[fi]; tn/=np.linalg.norm(tn,axis=1,keepdims=True)
    use=may&(d<cut)&((nn*tn).sum(1)>.6)&~rim[sf[fi]].any(1)&~np.isnan(tn[:,0])
    for _ in range(3): use=use&((Nb@use)>=deg*.99)      # only the inside of a matched area counts
    ws=np.where(use,fade,0); off=((cp-X)*nn).sum(1)[:,None]*nn+.15*(cp-X)
    lmw=w*(3 if it<12 else 1.2 if it<18 else .5); H=sp.diags(ws+np.where(move,hold,1e3))+lam*Q+B.T@sp.diags(lmw)@B+BL.T@BL*8
    D0=X-P; rhs=ws[:,None]*(X+off-P)+B.T@(lmw[:,None]*(q-B@P))+BL.T@(8*(lt-P[lr])); X=P+sl.spsolve(H.tocsc(),rhs)
d=np.sqrt(igl.point_mesh_squared_distance(X,sv,sf.astype(np.int64))[0]); k=use
print('wrapped verts',int(k.sum()),'surface mm median %.2f p90 %.2f'%tuple(1000*np.quantile(d[k],[.5,.9])),'landmarks mm median %.2f'%(1000*np.median(np.linalg.norm(B@X-q,axis=1)[w>0])),'largest move mm',1000*np.linalg.norm(X-P,axis=1).max())
print('worst at',[(np.round(P[i],3),round(1000*float(np.linalg.norm(X[i]-P[i])),1)) for i in np.argsort(-np.linalg.norm(X-P,axis=1))[:400:80]])
# ears: the seen one is moved as a whole onto the captured one, the other follows mirrored
if mk.get('ear'):
    sg=1 if mk['ear']=='l' else -1; by=base[:,1]; hy=base[hd]; earm=hd&(np.abs(base[:,0])>.0675)&(base[:,2]<zf-.075)&(base[:,2]>zf-.135)&(by>hy[:,1].max()-.165)&(by<hy[:,1].max()-.085); er=np.where(earm&(base[:,0]*sg>0))[0]; print('ear points',len(er))
    e0=X[er]; c0=e0.mean(0); sk=v[lab==0]; bx=(np.abs(sk-c0)<[.03,.045,.04]).all(1)&((sk[:,0]-c0[0])*sg>-.012); tq=sk[bx]; tr=cKDTree(tq); Rm,tt,sc=np.eye(3),np.zeros(3),1.
    for i_ in range(60):
        e=(e0-c0)@Rm.T*sc+c0+tt; d,i=tr.query(e); d2,i2=cKDTree(e).query(tq); a=np.vstack([e0,e0[i2[d2<np.quantile(d2,.7)]]]); t_=np.vstack([tq[i],tq[d2<np.quantile(d2,.7)]]); ww=np.r_[d<np.quantile(d,.75),np.ones(len(a)-len(e0),bool)]; a,t_=a[ww],t_[ww]; ca,ct=a.mean(0),t_.mean(0); U_,S_,Vt=np.linalg.svd((t_-ct).T@(a-ca)); Dg=np.diag([1,1,np.sign(np.linalg.det(U_@Vt))]); Rm=U_@Dg@Vt; sc=np.clip((S_*np.diag(Dg)).sum()/((a-ca)**2).sum(),.9,1.15); tt=ct-c0-(ca-c0)@Rm.T*sc
    ang=np.degrees(np.arccos(np.clip((np.trace(Rm)-1)/2,-1,1))); print('ear: move mm',(tt*1000).round(1),'turn %.1f scale %.2f fit mm %.1f'%(ang,sc,1000*np.median(d)))
    mv_=np.zeros((N,3)); mv_[er]=(e0-c0)@Rm.T*sc+tt-(e0-c0); o_=np.where(earm&(base[:,0]*sg<0))[0]; j=cKDTree(base[er]*[-1,1,1]).query(base[o_])[1]; ax=X[part=='head'].mean(0); mv_[o_]=mv_[er][j]*[-1,1,1]
    dist=np.minimum(cKDTree(base[er]).query(base)[0],cKDTree(base[o_]).query(base)[0]); wd=np.where(earm,1.,np.where((dist>.022)|use&(dist>.010),1.,0)); X=X+sl.spsolve((sp.diags(wd+1e-6)+.3*Q).tocsc(),wd[:,None]*mv_)
mv=1000*np.linalg.norm(X-P,axis=1); print({p:round(mv[part==p].max(),1) for p in np.unique(part)})
np.savez(ROOT+KEY+'/wrap.npz',X=X,F=F,part=part,use=use,lids_r=ring(EYES[:16]),lids_l=ring(EYES[16:]),iris=fine[468:478],dom=b['dom'],state=b['state'],rstate=b['rstate'],pose=b['pose'],idc=b['idc'],ex=b['ex'])
if __name__=='__main__':
    import gl; at=X[part=='head'].mean(0)+[0,-.01,0]; a=gl.mesh(v,f); c=gl.mesh(X,F); 
    gl.sheet([gl.draw([x],y,at,.14,(480,640)) for x,y in ((a,0),(c,0),(c,1.3),(c,-1.3))],'o2.png')
    t=np.load('mhr/assets/lod1.npz'); uv,uf=t['texcoords'],t['texcoord_faces']; print(uv.min(0),uv.max(0)); im=np.zeros((900,900,3),np.uint8); import cv2
    cols=dict(head=(255,180,140),neck=(255,120,80),trunk=(120,120,255),arm=(120,255,120),hand=(255,255,80),leg=(80,200,200),foot=(200,80,200))
    for a_,t_ in zip(uf,F): cv2.fillPoly(im,[(uv[a_]*[900,-900]+[0,900]).astype(np.int32)],cols[part[t_[0]]])
    Image.fromarray(im).save('o3.png')
