"""Finish the head texture: colour, normal and surface maps from the raw bake."""
import sys
from bake import *; from scipy.spatial import cKDTree; import scipy.sparse as sp, scipy.sparse.csgraph
KEY=sys.argv[1]; mk=settings(KEY); R=ROOT+KEY+'/'; Z=np.load(R+'head_raw.npz'); C=np.load(R+'head_C.npy').astype(np.float32); G=np.load(R+'head_G.npy').astype(np.float32); B=np.load(R+'head_B.npy'); rel=np.load(R+'head_rel.npy').astype(np.float32)
W=dict(np.load(R+'wrap.npz',allow_pickle=True)); X,F,part=W['X'],W['F'],W['part']; N=normals(X,F); q=np.load('mhr/assets/lod1.npz'); base=q['base_shape']/100.; uv,uf=q['texcoords'].astype(float),q['texcoord_faces']; ab,ff=Z['ab'],Z['ff']; u2=(uv-ab[:2])/(ab[2:]-ab[:2]); SZ=C.shape[0]
Tg=tangents(X,N,F[ff],u2,uf[ff]); cor=np.full((len(uv),3),0.); cor[uf[ff].ravel()]=N[F[ff].ravel()]
# frames per texel (the split mesh has one frame per texture corner)
P,Nn,Tt,m=layout(np.c_[u2,np.zeros(len(u2))]*0+0,cor,Tg[:,:3],uf[ff],u2,uf[ff],SZ); sgn=float(np.median(Tg[uf[ff].ravel(),3])); print('handedness',sgn)
P=layout(X,N,base,F[ff],u2,uf[ff],SZ)[0]
P,Nn,Tt=(a.astype(np.float32) for a in (P,Nn,Tt)); m=B.any(-1); lum=C@np.array([.3,.59,.11],np.float32); px=SZ/1000
hd=base[part=='head']; top,front=hd[:,1].max(),hd[:,2].max(); y,z,x=B[...,1],B[...,2],np.abs(B[...,0])
# trust: well inside the clean area, and only the front of head and neck
T=G*np.clip((z-(front-.105))/.012,0,1); T=np.where(B[...,1]<hd[:,1].min()+.02,G,T); hole=(T<.5).astype(np.uint8)
n_,cc,st,_=cv2.connectedComponentsWithStats(1-hole); keep=np.isin(cc,np.where(st[:,4]>SZ*SZ*.02)[0])&(cc>0); T=T*keep
big=cv2.morphologyEx(keep.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((int(9*px),)*2)); big=(big|(((~m)&(np.mgrid[0:SZ,0:SZ][0]<SZ*.3)))).astype(np.uint8); ff_=np.pad(1-big,1,constant_values=1); lab_=cv2.connectedComponents(ff_)[1]; big=(lab_[1:-1,1:-1]!=lab_[0,0]).astype(np.uint8); edge=cv2.distanceTransform(big,cv2.DIST_L2,5)/px   # thousandths of the picture from the rim
loc=fill(C,T); soft=cv2.GaussianBlur(loc,(0,0),14*px)@np.array([.3,.59,.11],np.float32); dark=lum<soft*np.interp(edge,[0,60],[.93,.70]); eyes_=np.zeros((SZ,SZ),bool)
for c in mk['uv_keep']: eyes_[int(c[1]*SZ):int(c[3]*SZ),int(c[0]*SZ):int(c[2]*SZ)]=True
dark&=~eyes_&(edge<90); dark=cv2.dilate(dark.astype(np.uint8),np.ones((int(5*px)|1,)*2)); small=(edge<60)|False
T=T*(1-dark*small)*np.clip((edge-np.where(B[...,1]>top-.10,30,16))/26,0,1)
if 'uv_drop' in mk:
    dm=np.zeros((SZ,SZ),np.uint8)
    for poly in mk['uv_drop']:
        if len(poly[0])==3: 
            for (a,b,w),(c,d,_) in zip(poly,poly[1:]): cv2.line(dm,(int(a*SZ),int(b*SZ)),(int(c*SZ),int(d*SZ)),1,int(w*SZ))
        else: cv2.fillPoly(dm,[(np.array(poly)*SZ).astype(np.int32)],1)
    T*=np.clip(cv2.distanceTransform(1-dm,cv2.DIST_L2,5)/px/24,0,1)       # a rim faded over 12 mm: a sharp one shows as a line
s8=8; dc=cKDTree((lambda v,l:v[l==2])(load(KEY,mk['stem'])[0],np.load(R+'labels2.npy'))[::3]).query(P[::s8,::s8].reshape(-1,3),workers=-1)[0].reshape(SZ//s8,SZ//s8).astype(np.float32); T*=cv2.resize(np.clip((dc-.010)/.022,0,1),(SZ,SZ))       # a collar leaves its ribs and its shadow on the neck
ear=(x>.070)&(z<front-.088)&(B[...,1]>top-.17)&(B[...,1]<top-.08); T=np.where(ear&(B[...,0]*(1 if mk.get('ear')=='l' else -1)>0),G*(lum>95),T)
if 'uv_drop' in mk: T=T*np.clip(cv2.distanceTransform(1-dm,cv2.DIST_L2,5)/px/24,0,1)
# single hairs on the skin: thin, long and darker than what lies beside them. Moles and freckles are round and stay.
# Only where long hair can lie: on others this finds creases and stubble
if mk['hair'].get('thin'):
    q_=cv2.GaussianBlur(lum,(0,0),1.2); hat=cv2.morphologyEx(q_,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))-q_; hat=((hat>5)&~eyes_&(T>.05)).astype(np.uint8); n_,cc,st,_=cv2.connectedComponentsWithStats(hat,connectivity=8); ext=np.hypot(st[:,2],st[:,3]); thin=np.where((ext>45)&(st[:,4]<ext*9))[0]; thin=thin[thin>0]; ln_=cv2.dilate(np.isin(cc,thin).astype(np.uint8),np.ones((9,9))); T*=1-cv2.GaussianBlur(ln_.astype(np.float32),(0,0),3); print('single hairs taken off the skin',len(thin))
eb=cv2.GaussianBlur(ear.astype(np.float32),(0,0),4*px)[...,None]; C=C*(1-eb)+fill(cv2.GaussianBlur(C*T[...,None],(0,0),3.5*px)/np.maximum(cv2.GaussianBlur(T,(0,0),3.5*px),.02)[...,None],np.clip(cv2.GaussianBlur(T,(0,0),3.5*px)*3,0,1))*eb
# other side: same place mirrored, moved to this side's tone
Cm,Tm=C[:,::-1],T[:,::-1]; both=np.minimum(T,Tm); diff=fill(C-Cm,cv2.GaussianBlur(both,(0,0),4*px)*(both>.9)); mir=Cm+cv2.GaussianBlur(diff,(0,0),10*px)
Ta=np.maximum(T,Tm); K=C*T[...,None]+mir*(1-T[...,None]); fine=C-cv2.GaussianBlur(fill(C,T),(0,0),5*px)
skin=np.median(C[(T>.95)&(z>front-.06)],0); print('mean skin',skin)
base_=fill(K,Ta); far=cv2.GaussianBlur(1-np.clip(cv2.distanceTransform((Ta<.5).astype(np.uint8),cv2.DIST_L2,5)/(60*px),0,1),(0,0),5*px)[...,None]
# grain for the parts nobody saw: a patch of her own cheek, repeated mirrored
a,b,c,d=[int(k*SZ) for k in mk['uv_grain']]; g=(C-cv2.GaussianBlur(C,(0,0),6*px))[b:d,a:c]; g=np.clip(g,-14,14); g=np.block([[[g],[g[:,::-1]]],[[g[::-1]],[g[::-1,::-1]]]]) if False else np.vstack([np.hstack([g,g[:,::-1]]),np.hstack([g[::-1],g[::-1,::-1]])]); r=int(np.ceil(SZ/min(g.shape[:2]))); g=np.tile(g,(r,r,1))[:SZ,:SZ]
nk=(T>.95)&(B[...,1]<np.percentile(hd[:,1],12)); nk=np.median(C[nk],0) if nk.sum()>1000 else skin; print('neck skin',nk); back=(nk+skin)/2*np.array([.99,.97,.96]); out=K*Ta[...,None]+(base_*far+back*(1-far)+g)*(1-Ta[...,None])
# inside of the lips goes dark
mo=[int(k*SZ) for k in mk['uv_mouth']]; yy,xx=np.mgrid[0:SZ,0:SZ].astype(np.float32); e=((xx-(mo[0]+mo[2])/2)/((mo[2]-mo[0])/2))**2+((yy-(mo[1]+mo[3])/2)/((mo[3]-mo[1])/2))**2; k=np.clip((1.05-e)/.35,0,1)[...,None]*(1-T[...,None]); out=out*(1-k)+np.array([70,28,28],np.float32)*k
# scalp: hair roots over skin, faded in from the hairline
hair=np.load(R+'labels2.npy')==1; v=load(KEY,mk['stem'])[0]; hv=v[hair]; hv=hv[hv[:,1]>X[part=='head'][:,1].min()]
s4=8; dh=cKDTree(hv[::3]).query(P[::s4,::s4].reshape(-1,3),workers=-1)[0].reshape(SZ//s4,SZ//s4).astype(np.float32); zs,ys=z[::s4,::s4],y[::s4,::s4]; near=np.clip((np.where(ys<top-.085,.006,np.interp(zs,[front-.12,front-.07],[.020,.0075]))-dh)/.005,0,1); line=np.interp(zs,[front-.16,front-.12],[top-.17,top-.135]); up=np.clip((ys-line)/.012,0,1)*np.clip((front-.112-zs)/.02,0,1); sc=np.maximum(up,near*np.clip((ys-top+.17)/.02,0,1))*(m[::s4,::s4]); fr=zs>front-.075; sc=np.where(fr,np.minimum(sc,sc[:,::-1]),sc); sc=np.where(ear[::s4,::s4]&(ys<top-.10),0,sc); sc*=np.clip((np.interp(ys,[top-.2,top-.09],[.071,.09])-x[::s4,::s4])/.006,0,1); mk_=m[::s4,::s4].astype(np.float32); b_=lambda r:cv2.GaussianBlur(sc,(0,0),r*px/s4)/np.maximum(cv2.GaussianBlur(mk_,(0,0),r*px/s4),.02); sc=np.clip(b_(11)*1.15-.12,0,1); n2,c2,s2,_=cv2.connectedComponentsWithStats((sc>.02).astype(np.uint8)); sc=sc*np.isin(c2,np.where(s2[:,4]>sc.size*.01)[0]); sc=cv2.resize(sc.astype(np.float32),(SZ,SZ)).clip(0,1); sc*=1-np.clip(T*1.2-.2,0,1)*np.clip((.03-0)/.03,0,1)*.9
hc=np.median(S_:=np.load(R+'vcol.npy')[hair],0)*255 if os.path.exists(R+'vcol.npy') else np.array(mk['hair'].get('scalp',[50,36,29])); print('hair colour',hc)
rng=np.random.default_rng(3); no=cv2.GaussianBlur(rng.standard_normal((SZ,SZ),np.float32),(0,0),1.2); no/=no.std(); st_=cv2.GaussianBlur((rng.random((SZ,SZ),np.float32)>.985).astype(np.float32),(0,0),sigmaX=1.1,sigmaY=7); st_/=st_.std(); no=no*.3+st_*.9; kr=k=np.clip(sc*(1+.30*no*np.clip(1.6-sc*1.6,0,1)),0,1)[...,None]*.9; out=out*(1-k)+hc*k*.8
out=np.clip(np.where(m[...,None],out,fill(out,m.astype(np.float32))),0,255)
# The upper lid is folded away in the photograph: no camera saw it, and what stood there was a collage of its edges. What a fold hides is found by
# looking at the head from the front. It gets the tone of the clean skin round about, pores from the cheek, a soft fold line and a little pink at the lashes.
from strands import facing_way; from embreex.rtcore_scene import EmbreeScene; from embreex.mesh_construction import TriangleMesh
out=out.astype(np.float32); lid=np.zeros((SZ,SZ),np.float32); E_=np.load('data/mhr_eyes.npz'); caps_=np.r_[E_['cap_r'],E_['cap_l']]; Fs=np.delete(F,caps_,0); ed=np.unique(np.sort(np.vstack([Fs[:,[0,1]],Fs[:,[1,2]],Fs[:,[2,0]]]),1),axis=0); ln=np.linalg.norm(X[ed[:,0]]-X[ed[:,1]],axis=1); gr=sp.csr_matrix((np.r_[ln,ln],(np.r_[ed[:,0],ed[:,1]],np.r_[ed[:,1],ed[:,0]])),(len(X),)*2)
scene=EmbreeScene(); TriangleMesh(scene,X[Fs].astype(np.float32)); lum3=np.array([.3,.59,.11],np.float32)
for s_ in 'rl':
    ring=E_['loop_'+s_]; L=X[ring]; a,b=L[:,0].argmin(),L[:,0].argmax(); n_=len(L); r1=np.arange(a,a+(b-a)%n_+1)%n_; r2=np.arange(b,b+(a-b)%n_+1)%n_; upper=ring[r1 if L[r1][:,1].mean()>L[r2][:,1].mean() else r2]
    dl,dn=(np.minimum(sp.csgraph.dijkstra(gr,indices=i_,min_only=True,limit=.03),.03) for i_ in (upper,np.setdiff1d(ring,upper))); c0,c1=L[a],L[b]; e_=(c1-c0)/np.linalg.norm(c1-c0); t_=((X-c0)@e_)/np.linalg.norm(c1-c0)
    A_=layout(X,N,np.stack([dl,dn,t_],1),F[ff],u2,uf[ff],SZ)[2]; own=m&(A_[...,0]<.028)&(A_[...,1]>A_[...,0]*.9); j=np.where(own); q=tuple(slice(max(v_.min()-120,0),v_.max()+120) for v_ in j); d_,t_,o_=A_[q][...,0]*1000,A_[q][...,2],own[q]; p_,n__=P[q][o_].astype(float),Nn[q][o_]; n__=n__/(np.linalg.norm(n__,axis=1,keepdims=True)+1e-9)
    ahead=facing_way(X,Fs,ring); hit=scene.run((p_+n__*.0004).astype(np.float32),np.repeat(ahead[None],len(p_),0).astype(np.float32))>=0; gone=np.zeros(o_.shape,bool); gone[o_]=hit|((n__@ahead)<.12)
    bins=np.linspace(-.35,1.35,35); k=np.digitize(t_,bins); far=np.array([np.quantile(d_[o_&gone&(k==i_)],.97) if (o_&gone&(k==i_)).sum()>30 else 0. for i_ in range(36)]); far=np.maximum(far,cv2.GaussianBlur(far[None].astype(np.float32),(0,0),1.5)[0]); edge=np.interp(t_,np.r_[bins[0]-.05,bins+.025],far)
    edge=np.maximum(edge+1.2,mk['lid_fold'][s_]*np.clip(np.minimum(t_+.30,1.30-t_)/.34,0,1)**.6)          # as high as the collage reaches, read off the picture
    print('lid',s_,'hidden to mm',far.round(1).max(),'texels',int(gone.sum()))
    w_=np.where(o_,np.clip((edge+1.2-d_)/2.4,0,1),0).astype(np.float32); w_=cv2.GaussianBlur(w_,(0,0),1.2*px)*np.where(o_,1,0); part_=out[q]; Y=cv2.GaussianBlur(part_@lum3,(0,0),1.5*px); clean=o_&(w_<.02)&(d_<edge+7)&(edge>2); clean&=(Y>np.quantile(Y[clean],.45))&(Y<np.quantile(Y[clean],.95))
    tone=np.median(part_[clean],0); two=2**int(np.ceil(np.log2(max(clean.shape)))); pad_=[(0,two-clean.shape[0]),(0,two-clean.shape[1])]; near_=fill(np.pad(part_*clean[...,None],pad_+[(0,0)]),np.pad(clean.astype(np.float32),pad_))[:clean.shape[0],:clean.shape[1]]; near_=np.dstack([cv2.GaussianBlur(near_[...,i_].astype(np.float32),(0,0),24*px) for i_ in range(3)]); skin_=near_*.6+tone*.4
    pink=np.exp(-d_/2.2)[...,None]; skin_=skin_*(1-pink*np.array([.03,.12,.10])); fold=np.exp(-((d_-edge*.62)/1.1)**2)*np.clip(np.sin(np.pi*np.clip(t_,0,1))*2,0,1); skin_=skin_*(1-fold[...,None]*np.array([.06,.10,.11]))*(1-.38*np.exp(-(d_/.8)**2))[...,None]+g[q]*.6
    out[q]=part_*(1-w_[...,None])+skin_*w_[...,None]; lid[q]=np.maximum(lid[q],w_)
# relief: the scan's own shape, and pores read from the fine tone
Nn/=np.linalg.norm(Nn,axis=-1,keepdims=True)+1e-9; Tt/=np.linalg.norm(Tt,axis=-1,keepdims=True)+1e-9; Bt=np.cross(Nn,Tt)*sgn
r=np.stack([(rel*Tt).sum(-1),(rel*Bt).sum(-1)],-1)*T[...,None]; r-=cv2.GaussianBlur(r,(0,0),25*px)*.6; r=np.clip(r,-.5,.5)*(1-lid)[...,None]*(1-np.clip(cv2.GaussianBlur((x>.064).astype(np.float32)*(z<front-.07),(0,0),4*px)*1.2,0,1))[...,None]
out=out.astype(np.float32); L=out@np.array([.3,.59,.11],np.float32); h1=np.clip((L-cv2.GaussianBlur(L,(0,0),2.2*px))/255,-.05,.05); h1=cv2.GaussianBlur(h1,(0,0),.9); gx=cv2.Sobel(h1,cv2.CV_32F,1,0)*1.5; gy=cv2.Sobel(h1,cv2.CV_32F,0,1)*1.5
nm=np.stack([r[...,0]-gx,r[...,1]+gy],-1)*(1-sc[...,None]*.7); nz=np.sqrt(np.clip(1-(nm**2).sum(-1),.05,1)); nm=np.dstack([nm,nz]); nm=np.where(m[...,None],nm,[0,0,1])
# gloss: oilier brow, nose and chin; wet lips
lips=np.clip((out[...,0]-out[...,1]-58)/22,0,1)*(yy>mo[1]-60*px)*(yy<mo[3]+60*px)*(np.abs(xx-SZ/2)<130*px); glo=.13+.07*np.clip(1-x/.045,0,1)*(z>front-.06); glo=np.maximum(glo*(1-.5*sc),lips*.33); glo=glo+np.clip(h1*1.5,-.05,.05)
sur=np.dstack([np.clip(glo,0,1)*255,255-255*kr[...,0],255*kr[...,0]])      # gloss, skin, hair roots
os.makedirs(R+'out',exist_ok=True); sv=lambda a,n,s: Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8)).resize((s,s),Image.LANCZOS).save(R+'out/'+n)
sv(out,'head_albedo.png',4096); sv((nm*.5+.5)*255,'head_normal.png',4096); sv(sur,'head_surface.png',1024)
Image.fromarray(np.hstack([out,(nm*.5+.5)*255,np.repeat(sc[...,None]*255,3,2)]).astype(np.uint8)).resize((2700,900)).save('o1.png')
uvv=u2; me=gl.mesh(X,F[ff],N,t=np.c_[u2[:,0],u2[:,1]],g=uf[ff],tx=gl.tex(Image.fromarray(out.astype(np.uint8))),lit=.0); hc_=X[part=='head'].mean(0)+[0,-.01,0]
gl.sheet([gl.draw([me],a_,hc_,.14,(560,700)) for a_ in (0,.8,-.8,3.14)],'o2.png')
