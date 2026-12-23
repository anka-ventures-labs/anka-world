"""Finish the head texture: colour, normal and surface maps from the raw bake."""
import sys
from bake import *; from scipy.spatial import cKDTree
KEY=sys.argv[1]; mk=settings(KEY); R=ROOT+KEY+'/'; Z=np.load(R+'head_raw.npz'); C=np.load(R+'head_C.npy').astype(np.float32); G=np.load(R+'head_G.npy').astype(np.float32); B=np.load(R+'head_B.npy'); rel=np.load(R+'head_rel.npy').astype(np.float32)
W=dict(np.load(R+'wrap.npz',allow_pickle=True)); X,F,part=W['X'],W['F'],W['part']; N=normals(X,F); q=np.load('mhr/assets/lod1.npz'); base=q['base_shape']/100.; uv,uf=q['texcoords'].astype(float),q['texcoord_faces']; ab,ff=Z['ab'],Z['ff']; u2=(uv-ab[:2])/(ab[2:]-ab[:2]); SZ=C.shape[0]
Tg=tangents(X,N,F[ff],u2,uf[ff]); cor=np.full((len(uv),3),0.); cor[uf[ff].ravel()]=N[F[ff].ravel()]
# frames per texel (the split mesh has one frame per texture corner)
P,Nn,Tt,m=layout(np.c_[u2,np.zeros(len(u2))]*0+0,cor,Tg[:,:3],uf[ff],u2,uf[ff],SZ); sgn=float(np.median(Tg[uf[ff].ravel(),3])); print('handedness',sgn)
P=layout(X,N,base,F[ff],u2,uf[ff],SZ)[0]
m=B.any(-1); lum=C@np.array([.3,.59,.11],np.float32); px=SZ/1000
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
    T*=1-cv2.GaussianBlur(dm.astype(np.float32),(0,0),2*px)
ear=(x>.070)&(z<front-.088)&(B[...,1]>top-.17)&(B[...,1]<top-.08); T=np.where(ear&(B[...,0]*(1 if mk.get('ear')=='l' else -1)>0),G*(lum>95),T)
if 'uv_drop' in mk: T=T*(1-cv2.GaussianBlur(dm.astype(np.float32),(0,0),2*px))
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
mo=[int(k*SZ) for k in mk['uv_mouth']]; yy,xx=np.mgrid[0:SZ,0:SZ]; e=((xx-(mo[0]+mo[2])/2)/((mo[2]-mo[0])/2))**2+((yy-(mo[1]+mo[3])/2)/((mo[3]-mo[1])/2))**2; k=np.clip((1.05-e)/.35,0,1)[...,None]*(1-T[...,None]); out=out*(1-k)+np.array([70,28,28],np.float32)*k
# scalp: hair roots over skin, faded in from the hairline
hair=np.load(R+'labels2.npy')==1; v=load(KEY,mk['stem'])[0]; hv=v[hair]; hv=hv[hv[:,1]>X[part=='head'][:,1].min()]
s4=8; dh=cKDTree(hv[::3]).query(P[::s4,::s4].reshape(-1,3),workers=-1)[0].reshape(SZ//s4,SZ//s4).astype(np.float32); zs,ys=z[::s4,::s4],y[::s4,::s4]; near=np.clip((np.where(ys<top-.085,.006,np.interp(zs,[front-.12,front-.07],[.020,.0075]))-dh)/.005,0,1); line=np.interp(zs,[front-.16,front-.12],[top-.17,top-.135]); up=np.clip((ys-line)/.012,0,1)*np.clip((front-.112-zs)/.02,0,1); sc=np.maximum(up,near*np.clip((ys-top+.17)/.02,0,1))*(m[::s4,::s4]); fr=zs>front-.075; sc=np.where(fr,np.minimum(sc,sc[:,::-1]),sc); sc=np.where(ear[::s4,::s4]&(ys<top-.10),0,sc); sc*=np.clip((np.interp(ys,[top-.2,top-.09],[.071,.09])-x[::s4,::s4])/.006,0,1); mk_=m[::s4,::s4].astype(np.float32); b_=lambda r:cv2.GaussianBlur(sc,(0,0),r*px/s4)/np.maximum(cv2.GaussianBlur(mk_,(0,0),r*px/s4),.02); sc=np.clip(b_(11)*1.15-.12,0,1); n2,c2,s2,_=cv2.connectedComponentsWithStats((sc>.02).astype(np.uint8)); sc=sc*np.isin(c2,np.where(s2[:,4]>sc.size*.01)[0]); sc=cv2.resize(sc.astype(np.float32),(SZ,SZ)).clip(0,1); sc*=1-np.clip(T*1.2-.2,0,1)*np.clip((.03-0)/.03,0,1)*.9
hc=np.median(S_:=np.load(R+'vcol.npy')[hair],0)*255 if os.path.exists(R+'vcol.npy') else np.array(mk['hair'].get('scalp',[50,36,29])); print('hair colour',hc)
rng=np.random.default_rng(3); no=cv2.GaussianBlur(rng.normal(size=(SZ,SZ)).astype(np.float32),(0,0),1.2); no/=no.std(); st_=cv2.GaussianBlur((rng.random((SZ,SZ))>.985).astype(np.float32),(0,0),sigmaX=1.1,sigmaY=7); st_/=st_.std(); no=no*.3+st_*.9; kr=k=np.clip(sc*(1+.30*no*np.clip(1.6-sc*1.6,0,1)),0,1)[...,None]*.9; out=out*(1-k)+hc*k*.8
out=np.clip(np.where(m[...,None],out,fill(out,m.astype(np.float32))),0,255)
# relief: the scan's own shape, and pores read from the fine tone
Nn/=np.linalg.norm(Nn,axis=-1,keepdims=True)+1e-9; Tt/=np.linalg.norm(Tt,axis=-1,keepdims=True)+1e-9; Bt=np.cross(Nn,Tt)*sgn
r=np.stack([(rel*Tt).sum(-1),(rel*Bt).sum(-1)],-1)*T[...,None]; r-=cv2.GaussianBlur(r,(0,0),25*px)*.6; r=np.clip(r,-.5,.5)*(1-np.clip(cv2.GaussianBlur((x>.064).astype(np.float32)*(z<front-.07),(0,0),4*px)*1.2,0,1))[...,None]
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
