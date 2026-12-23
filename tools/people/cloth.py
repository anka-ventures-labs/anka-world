"""Garments as clean single surfaces from the scan, closed where hair or arms hid them."""
import sys; sys.path.insert(0,'lab')
from bake import *; from scipy.spatial import cKDTree; import pymeshlab as ml,xatlas,igl
from scipy.sparse.csgraph import connected_components as comp; import scipy.sparse as sp
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); S=Source(KEY,mk); R=ROOT+KEY+'/'; W=dict(np.load(R+'wrap.npz',allow_pickle=True)); X,F,part=W['X'],W['F'],W['part']; N=normals(X,F)
def poisson(P,n,depth,near,real=None):
    _,u=np.unique((P*2e4).round(),axis=0,return_index=True); P,n=P[u]+np.random.default_rng(0).normal(size=(len(u),3))*3e-5,n[u]; k=np.isfinite(n).all(1)&(np.linalg.norm(n,axis=1)>.5); P,n=P[k],n[k]
    ms=ml.MeshSet(); ms.add_mesh(ml.Mesh(vertex_matrix=P,v_normals_matrix=n)); ms.generate_surface_reconstruction_screened_poisson(depth=depth,pointweight=6,samplespernode=1.5,preclean=True,threads=1); a=ms.current_mesh(); V,T=a.vertex_matrix(),a.face_matrix()
    
    if real is None: ok=cKDTree(P).query(V,workers=-1)[0]<near
    else:
        g=cKDTree(real).query(P,workers=-1)[0]>2e-4; ok=cKDTree(P[~g]).query(V,workers=-1)[0]<.0035
        if g.any(): ok|=cKDTree(P[g]).query(V,workers=-1)[0]<.017
    T=T[ok[T].all(1)]; return V,T
def largest(V,T,k=1,least=.1):
    e=np.vstack([T[:,[0,1]],T[:,[1,2]]]); c=comp(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(V),)*2),False)[1]; b=np.bincount(c[T[:,0]]); T=T[b[c[T[:,0]]]>=max(b.max()*least,1)]; u,i=np.unique(T,return_inverse=True); return V[u],i.reshape(-1,3)
def hem(V,T,k=60):
    """Even out torn edges: slide each open edge along itself."""
    ed=np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); ue,c=np.unique(np.sort(ed,1),axis=0,return_counts=True); e=ue[c==1]; n=len(V); M=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); d=np.asarray(M.sum(1)).ravel(); b=d>0; V0=V.copy(); V=V.copy()
    for i in range(k): a=(M@V)[b]/d[b][:,None]; V[b]+=(.5 if i%2==0 else -.505)*(a-V[b])
    A=adj_(T,n); D=np.asarray(A.sum(1)).ravel()[:,None]+1e-9; m=V-V0; w=b.astype(float)[:,None]
    for _ in range(12): m=np.where(b[:,None],m,(A@m)/D*.92)
    return V0+m
def adj_(T,n):
    from seg import adj; return adj(T,n)
def simple(V,T,n):
    V=hem(V,T)
    import fast_simplification as fs; V,T=largest(V,T); Vs=igl_smooth(V,T,2); v_,t_=fs.simplify(Vs.astype(np.float32),T.astype(np.int32),target_count=n,agg=4)
    ms=ml.MeshSet(); ms.add_mesh(ml.Mesh(v_.astype(float),t_)); ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices(); ms.meshing_close_holes(maxholesize=60); ms.meshing_decimation_quadric_edge_collapse(targetfacenum=n,preserveboundary=True,boundaryweight=1.,qualitythr=.4); a=ms.current_mesh(); return largest(a.vertex_matrix(),a.face_matrix())
def igl_smooth(V,T,k):
    from seg import adj; A=adj(T,len(V)); D=np.asarray(A.sum(1)).ravel()[:,None]+1e-9
    for _ in range(k): V=.5*V+.5*(A@V)/D
    return V
def simple_old(V,T,n):
    ms=ml.MeshSet(); ms.add_mesh(ml.Mesh(V,T)); ms.meshing_repair_non_manifold_edges(); ms.meshing_close_holes(maxholesize=60); ms.meshing_decimation_quadric_edge_collapse(targetfacenum=n,preserveboundary=True,boundaryweight=2,preservenormal=True,planarquadric=True,qualitythr=.4); a=ms.current_mesh(); V,T=a.vertex_matrix(),a.face_matrix(); return largest(V,T)
def hidden(name,parts,lab,lo,hi,gap,skin=.012,reach=.014):
    """Body points where this garment must run but the camera saw none of it."""
    sel=np.isin(part,parts)&(X[:,1]>lo)&(X[:,1]<hi); g=S.v[S.lab==lab]; d,i=cKDTree(g).query(X,workers=-1); seen=S.v[S.lab==0]; ds=cKDTree(seen).query(X,workers=-1)[0]
    off=((g[i]-X)*N).sum(1).clip(.002,.05); ok=sel&(d<.03); t=cKDTree(X[ok]); dd,ii=t.query(X,k=12,workers=-1); w=1/(dd+.01); o=(off[ok][ii]*w).sum(1)/w.sum(1); o=np.minimum(o,gap)
    o=np.where(X[:,1]<mk['waist'][1]-.03,np.minimum(o,.001),o); Q=X+N*o[:,None]; k=sel&(((N[:,2]<-.3)|(name!='top')))&(X[:,1]>mk['waist'][1]*(name=='top')-.04*(name=='top'))&(ds>skin)&(cKDTree(g).query(Q,workers=-1)[0]>reach); return Q[k],N[k]
def grow(P,n):
    return np.vstack([P]*1),np.vstack([n]*1)
JN=[str(x) for x in np.load('mhr/assets/rig.npz')['joint_names']]; JP=W['state'][:,:3]/100
def cuffs(P,n,side):
    """Trim both sleeves where the cleaner one ends."""
    k=np.ones(len(P),bool); lim=None
    for s in (side,{'l':'r','r':'l'}[side]):
        e,w=JP[JN.index(s+'_lowarm')],JP[JN.index(s+'_wrist')]; L=np.linalg.norm(w-e); a=(w-e)/L; t=(P-e)@a; r=np.linalg.norm(P-e-t[:,None]*a,axis=1); on=(t>L*.55)&(r<.075)&(P[:,1]<1.02)
        if lim is None: lim=np.quantile(t[on]-L,.985); rl=np.quantile(r[on&(t>L*.75)],.96); print('radius',rl,'cuff ends %.1f mm past the wrist'%(lim*1000))
        z=np.array([0,0,1.])-a*a[2]; z/=np.linalg.norm(z); x=np.cross(a,z)*(1 if s=='l' else -1); lc=np.stack([t/L,(P-e)@x,(P-e)@z],1)*[.2,1,1]
        if s==side: ref=cKDTree(lc[on]-np.r_[0,np.median(lc[on][:,1:],0)]); 
        else:
            far=on&(t>L*.62); c0=np.r_[0,np.median(lc[far&(r<rl*.8)][:,1:],0)]; dd=ref.query(lc[far]-c0)[0]; j=np.where(far)[0][dd>.016]; k[j]=False; print('flap points dropped',len(j),'of',far.sum())
        k&=~(on&((t-L>lim)|((r>rl)&(t>L*.7))))
    return P[k],n[k]
def make(name,lab,parts,lo,hi,gap,depth,tris,size,near=.012,extra=None,reach=.014):
    k=S.lab==lab; k&=~((S.v[:,1]<mk.get('floor',.004))); P,n=S.v[k],S.n[k]
    if extra is not None: P,n=extra(P,n)
    for bx in mk.get('stained',{}).get(name,[]):      # and its cloth, where it stands off the body
        inb=((P>np.array(bx[:3]))&(P<np.array(bx[3:]))).all(1); low=np.isin(part,parts); dd,ii=cKDTree(X[low]).query(P); of=((P-X[low][ii])*N[low][ii]).sum(1); lim=np.median(of[~inb&(np.abs(P[:,1]-(bx[1]+bx[4])/2)<.12)])+.010; k=~(inb&(of>lim)); print(name,'cloth of another garment dropped',int((~k).sum()),'limit mm',round(lim*1000,1)); P,n=P[k],n[k]
    for mb in mk.get('mirror',{}).get(name,[]):      # a side the arm rubbed against: take the other side
        a_,b_=JP[JN.index('l_'+mb['joint'])],JP[JN.index('r_'+mb['joint'])]; ax=(a_-b_)/np.linalg.norm(a_-b_); o_=(a_+b_)/2; flip=lambda p:p-2*((p-o_)@ax)[:,None]*ax; bx=mb['box']; ins=lambda p:((p>np.array(bx[:3]))&(p<np.array(bx[3:]))).all(1)
        Pm=flip(P); nm_=n-2*(n@ax)[:,None]*ax; k=ins(Pm); P,n=np.vstack([P[~ins(P)],Pm[k]]),np.vstack([n[~ins(P)],nm_[k]]); print(name,'mirrored points',int(k.sum()))
    REAL=P.copy()
    if parts:
        q,qn=hidden(name,parts,lab,lo,hi,gap,reach=reach); print(name,'hidden points',len(q))
        # thicken the sparse guesses by splitting body faces they sit on
        if len(q): t=cKDTree(q); dd,ii=t.query(q,k=min(7,len(q))); mids=[(q+q[ii[:,j]])/2 for j in range(1,ii.shape[1])]; mn=[qn]*len(mids); q=np.vstack([q]+mids); qn=np.vstack([qn]+mn); P=np.vstack([P,q]); n=np.vstack([n,qn])
    okc=S.lab==lab; from seg import adj; A_=adj(S.f,len(S.v)); bad=(S.lab==1).astype(np.float32)
    for i_ in range(10): bad=((A_@bad>0)|((S.lab==0)&(i_>7))).astype(np.float32)
    okc&=bad==0; print(name,'clean colour',okc.mean().round(3))
    if name=='shoe': k=P[:,0]*mk['shoe_side']>mk['shoe_split']; P,n=P[k],n[k]
    V,T=poisson(P,n,depth,near,REAL)
    if name=='top' and mk['garments']['top'].get('cuff'):      # cut both cuffs square, where the whole ring still exists
        for s_ in 'lr':
            e,w=JP[JN.index(s_+'_lowarm')],JP[JN.index(s_+'_wrist')]; L=np.linalg.norm(w-e); a=(w-e)/L; f_=lambda p:((p-e)@a,p-e-((p-e)@a)[:,None]*a); u=np.unique(T); t,r=f_(V[u]); on=(t>L*.5)&(np.linalg.norm(r,axis=1)<.085); r=r[on]-r[on].mean(0); x=np.cross(a,[0,0,1.]); x/=np.linalg.norm(x); y=np.cross(a,x); sec=((np.arctan2(r@y,r@x)+np.pi)/(2*np.pi)*20).astype(int)%20; end=np.array([np.quantile(t[on][sec==k],.995) if (sec==k).sum()>20 else 9 for k in range(20)]); cut=np.sort(end)[2]-.001; print('cuff',s_,'cut mm before wrist',round((L-cut)*1000)); t_,r_=f_(V); bad=(t_>cut)&(np.linalg.norm(r_,axis=1)<.1)&(V[:,1]<1.05); T=T[~bad[T].any(1)]
    V,T=largest(V,T); print(name,'dense',len(T)); D,DT=V,T; V,T=simple(V,T,tris); print(name,'final',len(V),len(T))
    vm,ix,uv=xatlas.parametrize(V.astype(np.float32),T.astype(np.uint32)); V2=V[vm]; T2=ix.astype(np.int64); n0=normals(V,T); 
    # smooth shading follows the dense surface
    d,fi,cp=igl.point_mesh_squared_distance(V,D,DT.astype(np.int64))[:3]; dn=normals(D,DT)[DT[fi]].mean(1); n0=np.where(((dn*n0).sum(1)>.3)[:,None],dn,n0); n0/=np.linalg.norm(n0,axis=1,keepdims=True)
    N2=n0[vm]; tg=tangents(V2,N2,T2,uv,T2); P_,Nn,Tt,m=layout(V2,N2,tg[:,:3],T2,uv,T2,size); idx=np.where(m); q=P_[idx]
    d,fi,w=S.at(q,okc[S.f].all(1)); col=S.color(fi,w); sn=S.normal(fi,w); nn=Nn[idx]/np.linalg.norm(Nn[idx],axis=1,keepdims=True); good=((d<.006)&((sn*nn).sum(1)>.2)).astype(np.float32)
    soft_=np.zeros(0,int)
    for pt in mk.get('patch',{}).get(name,[]):      # badges and maker's marks: the same cloth from a little further along, or its surroundings
        keep_=okc[S.f].all(1); ce=np.array(pt['at']); e_=np.linalg.norm((q-ce)/np.array(pt['half']),axis=1); inb=e_<1
        if 'from' not in pt: soft_=np.r_[soft_,np.where(inb)[0]]; sn[inb]=nn[inb]; print(name,'smoothed texels',int(inb.sum())); continue
        _,f0,w0=S.at(np.stack([ce,ce+pt['from']]),keep_); p0=(S.v[S.f[f0]]*w0[...,None]).sum(1); r0=[np.median(S.n[np.linalg.norm(S.v-x,axis=1)<.012],0) for x in p0]; a0,b0=(x/np.linalg.norm(x) for x in r0); vx=np.cross(a0,b0); K_=np.array([[0,-vx[2],vx[1]],[vx[2],0,-vx[0]],[-vx[1],vx[0],0]]); Ro=np.eye(3)+K_+K_@K_/(1+a0@b0)
        d2,f2,w2=S.at((q[inb]-p0[0])@Ro.T+p0[1],keep_); al=np.clip((1-e_[inb])/.2,0,1)[:,None]; col[inb]=col[inb]*(1-al)+S.color(f2,w2)*al; sn[inb]=sn[inb]*(1-al)+S.normal(f2,w2)@Ro*al; print(name,'patched texels',int(inb.sum()),'mm off %.1f'%(1000*np.median(d2)))
    for mb in mk.get('mirror',{}).get(name,[]):
        a_,b_=JP[JN.index('l_'+mb['joint'])],JP[JN.index('r_'+mb['joint'])]; ax=(a_-b_)/np.linalg.norm(a_-b_); o_=(a_+b_)/2; bx=mb['box']; inb=((q>np.array(bx[:3]))&(q<np.array(bx[3:]))).all(1)&((good<.5)|bool(mb.get('all')))
        if inb.any(): qm=q[inb]-2*((q[inb]-o_)@ax)[:,None]*ax; d2,f2,w2=S.at(qm,okc[S.f].all(1)); g2=d2<.007; j=np.where(inb)[0][g2]; col[j]=S.color(f2[g2],w2[g2]); s2=S.normal(f2[g2],w2[g2]); sn[j]=s2-2*(s2@ax)[:,None]*ax; good[j]=1; good[np.where(inb)[0][~g2]]=0; print(name,'mirrored texels',int(g2.sum()),'of',int(inb.sum()))
    for bx in mk.get('stained',{}).get(name,[]):      # another garment's colour rubbed off where they touched
        inb=((q>np.array(bx[:3]))&(q<np.array(bx[3:]))).all(1); md=np.median(col[good>0],0); off_=np.abs(col-md)/np.maximum(md,12); st=inb&((off_.max(1)>.75)|(col[:,0]>col[:,2]*.9)|(col.sum(1)<md.sum()*.62)); im_=np.zeros((size,size),np.uint8); im_[idx]=st; im_=cv2.dilate(cv2.morphologyEx(im_,cv2.MORPH_OPEN,np.ones((3,3))),np.ones((41,41))); good*=1-(im_[idx]*inb); print(name,'stained texels',int(im_.sum()))
    C=np.zeros((size,size,3),np.float32); G=np.zeros((size,size),np.float32); C[idx]=col; G[idx]=good; near_=np.zeros_like(C); near_[idx]=col; tone=np.percentile(col[good>0],62,axis=0); fr=cv2.GaussianBlur(cv2.dilate(G,np.ones((9,9))),(0,0),size/200)[...,None].clip(0,1); a_=np.where((G>0)|~m,1,fr[...,0])[...,None]; C=fill(C,G)*a_+tone*(1-a_); C=np.where(m[...,None],C,fill(C,m.astype(np.float32)))
    if len(soft_): on=np.zeros((size,size),np.float32); on[idx[0][soft_],idx[1][soft_]]=1; F0=fill(C,m*(1-on)); a=cv2.GaussianBlur(on,(0,0),2)[...,None]; gr=cv2.GaussianBlur(np.random.default_rng(1).normal(size=(size,size)).astype(np.float32),(0,0),.8)[...,None]*5; C=C*(1-a)+(F0+gr)*a
    print(name,'seen share %.2f'%good.mean())
    t=Tt[idx]; t/=np.linalg.norm(t,axis=1,keepdims=True); sg=float(np.median(tg[:,3])); s_=np.zeros((size,size,3),np.float32); s_[idx]=np.stack([tg[:,3][0]*0+1.]*0) if False else 0
    A=layout(V2,N2,np.repeat(tg[:,3:],3,1),T2,uv,T2,size)[2][idx][:,0]; b=np.cross(nn,t)*np.sign(A)[:,None]; r=np.zeros((size,size,2),np.float32); r[idx]=np.stack([(sn*t).sum(1),(sn*b).sum(1)],1).clip(-.7,.7)*good[:,None]
    if 'logo' in mk and name=='shoe':       # maker's marks: anything pale on the dark upper goes
        lg=mk['logo']; lum=cv2.GaussianBlur(C,(0,0),1.5)@np.array([.3,.59,.11],np.float32); z_,y_=P_[...,2],P_[...,1]; on=np.zeros((size,size),bool)
        for a in lg['boxes']: on|=(z_>a[0])&(z_<a[1])&(y_>a[2])&(y_<a[3])
        on=cv2.dilate((on&(lum>lg['pale'])&m).astype(np.uint8),np.ones((size//100,)*2)); on=cv2.dilate(cv2.morphologyEx(on,cv2.MORPH_CLOSE,np.ones((size//60,)*2)),np.ones((5,5))).astype(np.float32); keep=m*(1-on)*(lum<lg['pale']*.9); F0=fill(C,keep.astype(np.float32)); gr=np.random.default_rng(1).normal(size=(size,size,1)).astype(np.float32)*5; a=cv2.GaussianBlur(on,(0,0),2)[...,None]; C=C*(1-a)+(F0+gr)*a; r*=1-a; hb=lg.get('heel'); hm=((z_>hb[0])&(z_<hb[1])&(y_>hb[2])&(y_<hb[3])&m).astype(np.float32); a=cv2.GaussianBlur(hm,(0,0),4)[...,None]; C=C*(1-a)+(np.percentile(C[hm>0],80,axis=0)+cv2.GaussianBlur(gr,(0,0),1)[...,None]*2)*a; r*=1-a; print('heel texels',int(hm.sum()),'logo texels',int(on.sum()))
    np.savez(R+name+'.npz',V=V2,F=T2,N=N2,uv=uv,T=tg,src=vm); np.savez_compressed(R+name+'_maps.npz',C=C.clip(0,255).astype(np.uint8),r=r.astype(np.float16),m=m,G=G>.5); np.save(R+name+'_P.npy',P_.astype(np.float32))
    return V2,T2,N2,uv,C
if __name__=='__main__':
    only=sys.argv[2:] or list(mk['garments']); ms=[]; g=mk['garments']
    for a in only:
        c=g[a]; V,T,n,uv,C=make(a,c['label'],c['parts'],c['low'],c['high'],c['gap'],c['depth'],c['tris'],c['size'],c.get('near',.012),extra=(lambda P,n:cuffs(P,n,c['cuff'])) if 'cuff' in c else None,reach=c.get('reach',.014)); ms+=[(gl.mesh(V,T,n),gl.mesh(V,T,n,t=uv,tx=gl.tex(Image.fromarray(C.astype(np.uint8))),lit=0.),V.mean(0),np.ptp(V[:,1])*.55)]
    gl.sheet([gl.draw([x],y,at,h,(420,560)) for a,b,at,h in ms for x,y in ((a,0),(b,0),(b,3.14),(a,3.14),(b,1.57))][:10],'o1.png')
