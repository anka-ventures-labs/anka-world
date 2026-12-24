"""Hair from the captured hair: strand directions read from the photographs, ribbons grown along them, photographed strands on the ribbons."""
import sys
from bake import *; from seg import adj,vcolor; from cloth import poisson,largest; from scipy.spatial import cKDTree
KEY=sys.argv[1]; mk=settings(KEY); R=ROOT+KEY+'/'; S=Source(KEY,mk); W0=np.load(R+'wrap.npz',allow_pickle=True); X,part=W0['X'],W0['part']
rng=np.random.default_rng(7); hv=S.lab==1
if mk['hair'].get('matte'):        # grey hair over skin: single hairs along the hairline were labelled skin, but they have next to no colour
    c_=vcolor(KEY,S.v,S.f,S.t,S.g); ch=(c_[:,0]-c_[:,2])/(c_.sum(1)+.02); hx_=X[part=='head']; d_=cKDTree(S.v[hv]).query(S.v,workers=-1)[0]; sk=(S.lab==0)&(d_>.03)&(d_<.09); line=np.median(ch[hv])*(1-mk['hair']['matte'])+np.median(ch[sk])*mk['hair']['matte']
    new=((S.lab==0)&(d_<.03)&(ch<line)&((S.v[:,1]>hx_[:,1].max()-.085)|(S.v[:,2]<hx_[:,2].max()-.07))).astype(np.float32); A_=adj(S.f,len(S.v)); D_=np.asarray(A_.sum(1)).ravel()+1e-9; new=np.where(hv,1,new)
    for _ in range(8): new=np.where(hv,1,.4*new+.6*(A_@new)/D_)
    was=hv.sum(); hv=(new>.36)&((S.lab<2)); keep_=S.f[hv[S.f].all(1)]; import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc; q_=cc(sp.coo_matrix((np.ones(len(keep_)*2),(np.r_[keep_[:,0],keep_[:,1]],np.r_[keep_[:,1],keep_[:,2]])),(len(hv),)*2),False)[1]; hv&=np.bincount(q_)[q_]>4000; print('hair by its lack of colour: %d more points on %d'%(hv.sum()-was,was))
core=hv.copy()
if mk['hair'].get('thin'):         # where hair thins out over the skin it was labelled skin. The surface goes on over it, and the photograph says later what is hair
    hx_=X[part=='head']; d_=cKDTree(S.v[hv]).query(S.v,workers=-1)[0]; ey=np.nanmean(np.load(R+'fine.npz')['scan'][468:478,1]); hv=hv|((S.lab==0)&(d_<mk['hair']['thin'])&(S.v[:,1]>ey-.012)&(S.v[:,2]>hx_[:,2].max()-.135)); print('thin hair over skin: %d points more on %d'%(hv.sum()-core.sum(),core.sum()))
part_=np.array(mk['parting'],float)
def smooth(V,T,k):
    A=adj(T,len(V)); D=np.asarray(A.sum(1)).ravel()[:,None]+1e-9
    for _ in range(k): V=.5*V+.5*(A@V)/D
    return V
# 1. a clean surface over the hair
top_=S.v[hv][:,1].max(); mid_=S.v[hv].mean(0); mid_[1]=(S.v[hv][:,1].max()+S.v[hv][:,1].min())/2; tall=np.ptp(S.v[hv][:,1]); hx=X[part=='head']; crown=~hv&(S.v[:,1]>top_-.075)&(S.v[:,2]<hx[:,2].max()-.055); hv=hv|crown; print('crown points added',crown.sum())
P,n=S.v[hv],S.n[hv]
# nobody photographed the top of the head: raise the skull there by the thickness of the hair around it
sk_=part=='head'; SX=X[sk_]; SN_=normals(X,W0['F'])[sk_]; hd_=cKDTree(P); k=(SX[:,1]>top_-.13)&(SX[:,2]<hx[:,2].max()-.06)&(hd_.query(SX)[0]>.02); up_=cKDTree(SX); f_,i_=up_.query(P); thick=((P-SX[i_])*SN_[i_]).sum(1); near_=P[:,1]>top_-.12
if k.sum():
    dd,j_=cKDTree(P[near_]).query(SX[k],k=60); w_=1/(dd+.004)**2; t_=(thick[near_][j_]*w_).sum(1)/w_.sum(1); G_=SX[k]+SN_[k]*t_[:,None]; G_=np.vstack([G_,(G_[:,None]+rng.normal(0,.0035,(len(G_),14,3))).reshape(-1,3)]); NG=np.vstack([SN_[k],np.repeat(SN_[k],14,0)]); G_=G_-NG*0; P=np.vstack([P,G_]); n=np.vstack([n,NG])
print('top of the head filled from the skull:',int(k.sum())); 
if mk['hair'].get('whole'):          # made by picture.py: it has no holes, and its opening for the face must stay open
    f_=S.f[(S.lab==1)[S.f].all(1)]; u_,i_=np.unique(np.round(S.v[f_].reshape(-1,3),5),axis=0,return_inverse=True); f_=i_.ravel().reshape(-1,3); f_=f_[(f_[:,0]!=f_[:,1])&(f_[:,1]!=f_[:,2])&(f_[:,0]!=f_[:,2])]; H,T=largest(u_.astype(float),f_,least=.5)
else: H,T=poisson(P,n,8,.007); H,T=largest(H,T,least=.5)
H=smooth(H,T,mk['hair'].get('smooth',12)); Hn=normals(H,T); print('hair surface',len(H),len(T)); tree=cKDTree(H)
# 2. strand direction, from the picture's own grain in many views
im=cv2.resize(S.img,(8192,8192),interpolation=cv2.INTER_AREA); kf=hv[S.f].all(1); tx=gl.tex(im); m_=gl.mesh(S.v,S.f[kf],t=S.t,g=S.g[kf],tx=tx,lit=0.); Q=np.zeros((len(H),3,3)); W_=np.zeros(len(H)); w,h=1000,1200; half=.17
for at in ([[mid_[0],top_-.13,mid_[2]],[mid_[0],top_-.33,mid_[2]]] if tall>.3 else [[mid_[0],top_-.10,mid_[2]]]):
    for yaw,pit in [(y,p) for y in np.arange(0,2*np.pi,np.pi/6) for p in (0,.5)]+[(0,1.4),(1.57,1.3),(3.14,1.2),(-1.57,1.3)]:
        g=np.asarray(gl.draw([m_],yaw,at,half,(w,h),pit)).astype(np.float32)@np.array([.3,.59,.11],np.float32); pos=gl.positions(S.v,S.f[kf],yaw,at,half,(w,h),pit); ok_=~np.isnan(pos[...,0]); g=np.log(g+6); g=np.where(ok_,g,0); ok_=cv2.erode(ok_.astype(np.uint8),np.ones((13,13)))>0
        b=cv2.GaussianBlur(g,(0,0),1.); gx,gy=cv2.Sobel(b,cv2.CV_32F,1,0),cv2.Sobel(b,cv2.CV_32F,0,1); xx,yy,xy=(cv2.GaussianBlur(a*ok_,(0,0),6) for a in (gx*gx,gy*gy,gx*gy)); th=.5*np.arctan2(2*xy,xx-yy)+np.pi/2; coh=np.hypot(xx-yy,2*xy)/(xx+yy+1e-6)
        dx=np.stack([np.roll(pos,-4,1)-np.roll(pos,4,1),np.roll(pos,-4,0)-np.roll(pos,4,0)],-1); d=dx[...,0]*np.cos(th)[...,None]+dx[...,1]*np.sin(th)[...,None]; L=np.linalg.norm(d,axis=-1); flat=2*half/h*8; good=ok_&(coh>.35)&(L<flat*2.2)&(L>1e-5)&(np.linalg.norm(dx[...,0],axis=-1)<flat*2)&(np.linalg.norm(dx[...,1],axis=-1)<flat*2)
        s=np.zeros_like(good); s[::3,::3]=True; k=np.where(good&s); d=d[k]/L[k][:,None]; dd,i=tree.query(pos[k],workers=-1); j=dd<.008; w_=coh[k][j]**2; np.add.at(Q,i[j],w_[:,None,None]*d[j][:,:,None]*d[j][:,None,:]); np.add.at(W_,i[j],w_)
print('surface with a direction %.2f'%(W_>0).mean()); A=adj(T,len(H)); D=np.asarray(A.sum(1)).ravel()[:,None]+1e-9; q=Q.reshape(-1,9)/(1+W_[:,None])
# where nothing was read (the crown hole), fall away from the parting
def seg(p):
    best=None
    for a,b in zip(part_,part_[1:]):
        ab=b-a; t=np.clip(((p-a)@ab)/(ab@ab),0,1); c=a+t[:,None]*ab; d=np.linalg.norm((p-c)[:,[0,2]],axis=1); best=(d,c) if best is None else (np.minimum(d,best[0]),np.where((d<best[0])[:,None],c,best[1]))
    return best
pd,pc=seg(H); ref=H-pc; ref[:,1]=0; ref/=np.linalg.norm(ref,axis=1,keepdims=True)+1e-6; ref=ref*np.clip((H[:,1:2]-top_+.15)/.08,0,1)+np.array([0,-1,0])*(1-np.clip((H[:,1:2]-top_+.09)/.08,0,1)); ref-=Hn*(ref*Hn).sum(1,keepdims=True); ref/=np.linalg.norm(ref,axis=1,keepdims=True)+1e-9
near=((pd<.03)&(H[:,1]>top_-.08))|(cKDTree(S.v[crown]).query(H)[0]<.012); q=q*np.where(near,.05,1)[:,None]+(ref[:,:,None]*ref[:,None,:]).reshape(-1,9)*np.where(near,1.,.03)[:,None]
for _ in range(200 if tall<.3 else 25): q=.4*q+.6*(A@q)/D
e,vec=np.linalg.eigh(q.reshape(-1,3,3)); d=vec[:,:,2]; d-=Hn*(d*Hn).sum(1,keepdims=True); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9; d*=np.sign((d*ref).sum(1,keepdims=True)+1e-9); 
for _ in range(10): d=.5*d+.5*(A@d)/D; d-=Hn*(d*Hn).sum(1,keepdims=True); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9
# 3. grow
def at_(p):
    dd,i=tree.query(p,k=6); w=1/(dd+.0015); w/=w.sum(-1,keepdims=True); q=(H[i]*w[...,None]).sum(-2); nn=(Hn[i]*w[...,None]).sum(-2); f=(d[i]*w[...,None]).sum(-2); nn/=np.linalg.norm(nn,axis=-1,keepdims=True); p2=p-nn*((p-q)*nn).sum(-1,keepdims=True); f-=nn*(f*nn).sum(-1,keepdims=True); return p2,nn,f/(np.linalg.norm(f,axis=-1,keepdims=True)+1e-9),dd[...,0]
def grow_(seed,sg):
    st=.005; p=seed.copy(); out=[p.copy()]; live=np.ones(len(p),bool); old=None
    for i in range(130):
        _,_,f,_=at_(p); f=f*sg; 
        if old is not None: f=.6*f+.4*old; f/=np.linalg.norm(f,axis=1,keepdims=True)
        n_,_,_,far=at_(p+f*st); live&=(far<.0075)&((n_-p)*f).sum(1).__gt__(.35*st)
        if sg<0: live&=~((seg(p)[0]<.004)&(p[:,1]>top_-.10))
        p=np.where(live[:,None],n_,p); old=f; out.append(p.copy())
        if not live.any(): break
    return np.stack(out,1)
def path(seed):
    a,b=grow_(seed,-1),grow_(seed,1); L=[]
    for x,y in zip(a,b):
        l=np.vstack([x[::-1],y[1:]]); k=np.r_[True,np.linalg.norm(np.diff(l,axis=0),axis=1)>1e-5]; L.append(l[k])
    return L
WID=mk['hair']['width']; low=mk['hair']['low']
bs=np.load('mhr/assets/lod1.npz')['base_shape']/100.; bh=bs[part=='head']; earV=X[(part=='head')&(np.abs(bs[:,0])>.072)&(bs[:,2]<bh[:,2].max()-.075)&(bs[:,1]>bh[:,1].max()-.165)&(bs[:,1]<bh[:,1].max()-.095)]; earV=earV[earV[:,0]*(1 if mk.get('ear')=='l' else -1)>-.03*0+(-.035 if 0 else -.0)] if mk.get('ear') else np.zeros((1,3)); earV=earV[earV[:,1]<earV[:,1].max()-.012]; earT=cKDTree(earV); print('ear guard',len(earV))
def cover_():
    out=[]; cov=np.zeros(len(H),bool)
    while (~cov).mean()>.015 and len(out)<mk['hair']['guides']:
        left=np.where(~cov)[0]; s_=rng.choice(left,min(24,len(left)),replace=False)
        for l in path(H[s_]):
            l=l[l[:,1]>low]; e_=earT.query(l)[0]<.0045 if len(l) else l; l=l[:np.argmax(e_)] if len(l) and e_.any() and e_.argmax()>5 else (l[len(l)-np.argmax(~e_[::-1]):] if len(l) and e_.any() else l); L_=np.linalg.norm(np.diff(l,axis=0),axis=1).sum() if len(l)>1 else 0
            if L_<(mk['hair'].get('least') or (.09 if len(l)>1 and l[0,2]>X[part=='head'][:,2].max()-.075 else (.16 if len(l)>1 and l[0,1]<top_-.11 else .05))): cov[left[0]]=True; cov[s_]=True; continue
            hit=np.unique(np.concatenate(tree.query_ball_point(l,WID*.42)).astype(int))
            if (~cov[hit]).mean()<.12: cov[hit]=True; continue
            cov[hit]=True; dd,c=seg(l[:1])
            if .004<dd[0]<.035 and l[0,1]>top_-.10:        # carry the root up to the parting
                k=max(int(dd[0]/.005),1); ex=l[0]+(c[0]*[1,0,1]+[0,l[0,1],0]-l[0])*np.linspace(1,0,k,endpoint=False)[:,None]*.93; ex,_,_,_=at_(ex); l=np.vstack([ex,l])
            out.append(l)
    return out
sets_=[cover_() for _ in range(4)]; guides=sum(sets_,[])
ln=np.array([np.linalg.norm(np.diff(l,axis=0),axis=1).sum() for l in guides]); print('guides',len(guides),'length cm',(100*np.quantile(ln,[.1,.5,.9])).round(1))
np.savez(R+'guides.npz',top=top_,hv=hv,core=core,P=np.concatenate(guides),n=[len(g) for g in guides],layer=np.repeat(np.arange(4),[len(x) for x in sets_]),H=H,T=T,Hn=Hn,d=d)
if __name__=='__main__':
    bl=[]
    for l in guides:
        p,nn,f,_=at_(l); s=np.cross(nn,f)*.0012; p=p+nn*.002; a,b=p-s,p+s; k=len(l); V=np.vstack([a,b]); Fc=[[i,i+1,k+i] for i in range(k-1)]+[[i+1,k+i+1,k+i] for i in range(k-1)]; bl.append((V,np.array(Fc),np.tile(rng.uniform(.2,1,3),(2*k,1))))
    o=np.cumsum([0]+[len(x[0]) for x in bl]); gm=gl.mesh(np.vstack([x[0] for x in bl]),np.vstack([x[1]+o[i] for i,x in enumerate(bl)]),c=np.vstack([x[2] for x in bl]),n=np.vstack([x[0]*0+[0,0,1] for x in bl]),lit=0.); hm=gl.mesh(H,T,c=np.full((len(H),3),.25)); c=[mid_[0],top_-tall/2,mid_[2]]
    gl.sheet([gl.draw([hm,gm],y_,c,tall*.62,(560,800),p_) for y_,p_ in ((0,0),(1.57,0),(3.14,0),(-1.57,0),(0,1.45))],'o1.png')
