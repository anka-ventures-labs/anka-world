"""Ribbons along the hair guides, with photographed strands and cut-out edges, over an opaque base."""
import sys; sys.path.insert(0,'lab')
from bake import *; from seg import adj; from scipy.spatial import cKDTree; import fast_simplification as fs,xatlas
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); S=Source(KEY,mk); R=ROOT+KEY+'/'; W=dict(np.load(R+'wrap.npz',allow_pickle=True)); X=W['X']; JN=[str(x) for x in np.load('mhr/assets/rig.npz')['joint_names']]; J=W['state'][:,:3]/100
Z=np.load(R+'guides.npz'); H,T,Hn,d=Z['H'],Z['T'],Z['Hn'],Z['d']; G=np.split(Z['P'],np.cumsum(Z['n'])[:-1]); layer=Z['layer']; tree=cKDTree(H); rng=np.random.default_rng(11); WID=mk['hair']['width']
skull_=W['part']=='head'; SK=X[skull_]; SN=normals(X,W['F'])[skull_]; skull=cKDTree(SK)
def on(p):
    dd,i=tree.query(p,k=8); w=1/(dd+.002); w/=w.sum(-1,keepdims=True); n=(Hn[i]*w[...,None]).sum(-2); return n/(np.linalg.norm(n,axis=-1,keepdims=True)+1e-9)
def even(l,step):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(l,axis=0),axis=1))]; k=max(int(round(s[-1]/step)),4)+1; t=np.linspace(0,s[-1],k); o=np.stack([np.interp(t,s,l[:,j]) for j in range(3)],1)
    for _ in range(3): o[1:-1]=.5*o[1:-1]+.25*(o[2:]+o[:-2])
    return o,t
SW,SH,SZ=128,2048,4096; NS=(SZ//SW)*(SZ//SH); LEN=.62; hairf=(S.lab[S.f]==1).all(1); atlas=np.zeros((SZ,SZ,4),np.float32)
# photographed strips, straightened, from the longest guides of the first layers
ln=np.array([np.linalg.norm(np.diff(g,axis=0),axis=1).sum() for g in G]); cand=np.where((layer<2)&(ln>.30))[0]; pick_=rng.permutation(cand)[:NS] if len(cand)>=NS else rng.choice(cand,NS); tone=np.array(mk['hair'].get('tone',[1,1,1]))
for k,g in enumerate(pick_):
    l,t=even(G[g],.004); n=on(l); f=np.gradient(l,axis=0); f/=np.linalg.norm(f,axis=1,keepdims=True); s=np.cross(n,f); v=np.linspace(0,1,SH)*t[-1]; u=np.linspace(-.5,.5,SW)*WID*1.1; c=np.stack([np.interp(v,t,l[:,j]) for j in range(3)],1); sv_=np.stack([np.interp(v,t,s[:,j]) for j in range(3)],1); q=(c[:,None]+sv_[:,None]*u[None,:,None]).reshape(-1,3)
    dd,fi,w=S.at(q,hairf); C=S.color(fi,w).reshape(SH,SW,3); ok=(dd.reshape(SH,SW)<.008).astype(np.float32); C=fill(C,ok) if ok.mean()>.05 else C; k0=int(.14*SH); C[:k0]=C[k0:2*k0][::-1]
    # level the strip along its length: the light of the studio is not hair colour
    L=C@np.array([.3,.59,.11],np.float32); lo=cv2.GaussianBlur(L,(0,0),60); C=C*(np.median(L)/np.maximum(lo,8))[...,None]**.75
    # strands
    a=np.zeros((SH,SW),np.float32); br=np.ones((SH,SW),np.float32); yy=np.arange(SH)
    N_=int(rng.integers(52,66)); fly=k%8==7; N_=11 if fly else N_
    for j in range(N_):
        x0=rng.uniform(3,SW-3) if fly else np.clip(rng.normal(SW/2,SW*.24),3,SW-4); dr=np.interp(yy,np.linspace(0,SH,7),np.cumsum(rng.normal(0,2.6,7))); dr-=dr.mean(); xs=np.clip(x0+dr,1.5,SW-2.5); wd=rng.uniform(.8,1.7); en=SH*(1-abs(rng.normal(0,.05 if not fly else .2))) if rng.random()<.8 else SH*rng.uniform(.6,.97); st=SH*(0 if rng.random()<.85 else rng.uniform(0,.12)); 
        lev=np.clip((yy-st)/60,0,1)*np.clip((en-yy)/200,0,1); lo_=np.floor(xs-3).astype(int); b_=rng.uniform(.80,1.2)
        for o in range(7):
            xi=lo_+o; ok_=(xi>=0)&(xi<SW); g_=np.clip(wd*np.clip(lev,.25,1)+.5-np.abs(xi-xs),0,1)*(lev>0)*np.clip(lev*1.5,0,1); r_=yy[ok_]; c_=xi[ok_]; up=g_[ok_]>a[r_,c_]*.7; br[r_[up],c_[up]]=b_; a[r_,c_]=np.maximum(a[r_,c_],g_[ok_])
    C=C*(cv2.GaussianBlur(br,(0,0),.6)[...,None])*tone; x_,y_=(k%(SZ//SW))*SW,(k//(SZ//SW))*SH; a[:,:1]=0; a[:,-1:]=0; atlas[y_:y_+SH,x_:x_+SW]=np.dstack([C.clip(0,255),a*255])
Image.fromarray(atlas.clip(0,255).astype(np.uint8)).save(R+'out/hair_albedo.png'); Image.fromarray(np.full((8,8,3),(0,128,255),np.uint8)).save(R+'out/hair_flow.png'); Image.fromarray(np.full((8,8,3),(50,0,255),np.uint8)).save(R+'out/hair_surface.png'); print('strips',len(pick_),'mean colour',np.average(atlas[...,:3].reshape(-1,3),axis=0,weights=atlas[...,3].ravel()).round())
flyk=[k for k in range(NS) if k%8==7]; full=[k for k in range(NS) if k%8!=7]
ed=np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); ue,ct=np.unique(ed,axis=0,return_counts=True); rim=np.unique(ue[ct==1]); fz=SK[:,2].max(); rim=H[rim]; rim=rim[(rim[:,1]>SK[:,1].max()-.13)&(rim[:,2]>fz-.10)]; rimT=cKDTree(rim); print('hairline points',len(rim)); extra=[]
for g_ in G:
    k=(rimT.query(g_)[0]<.011)
    if k.mean()>.08: extra+=[g_[:max(int(len(g_)*rng.uniform(.3,.8)),12)] for _ in range(5)]
G=list(G)+extra; layer=np.r_[layer,np.full(len(extra),9)]; print('hairline wisps',len(extra))
V=[];F=[];N=[];U=[];CO=[];o=0; drop={0:.0008,1:-.0012,2:-.0045,3:-.0025,9:.0006}
for g,(l0,la) in enumerate(zip(G,layer)):
    reps=[0]+([1] if la==3 and rng.random()<.5 else [])
    for rep in reps:
        l,t=even(l0,.017); n=on(l); f=np.gradient(l,axis=0); f/=np.linalg.norm(f,axis=1,keepdims=True); s=np.cross(n,f); s/=np.linalg.norm(s,axis=1,keepdims=True); k=len(l); fly=rep==1 or la==9; x=t/t[-1]
        off=(drop[la]+rng.normal(0,.0007))*np.clip(x*6,.25,1); 
        if la==9:      # fine hair spilling past the edge onto the skin
            c_=rimT.query(l)[1]; out_=SK[skull.query(rim[c_])[1]]-l; e_=rim[c_]-l; e_/=np.linalg.norm(e_,axis=1,keepdims=True)+1e-6; l=l+(s*rng.uniform(-.004,.004)+e_*rng.uniform(0,.007))*np.clip(np.linspace(0,3,k),0,1)[:,None]
        elif fly: off=.001+.0045*np.sin(np.pi*np.clip(x*rng.uniform(.7,1),0,1))*rng.uniform(.4,1)
        tw=np.interp(x,[0,.5,1],rng.normal(0,.16,3)); sw=np.interp(x,[0,.3,1],[0,0,1])*rng.normal(0,.004); s2=s*np.cos(tw)[:,None]+n*np.sin(tw)[:,None]; w=WID*rng.uniform(.95,1.35)*np.interp(x,[0,.08,.8,1],[.75,1,1,.8]); c=l+n*np.asarray(off).reshape(-1,1)*np.ones((k,1))+s*sw[:,None]
        
        dh,ih=skull.query(c); lie=np.clip(1-t/.035,0,1)[:,None]; lie=lie*lie*(c[:1,1:2]>1.55); c=c*(1-lie)+(SK[ih]+SN[ih]*(.0012+.0008*max(3-la,0)))*lie
        nn=n*np.cos(tw)[:,None]-s*np.sin(tw)[:,None]; tile=rng.choice(flyk if fly else full); x0,y0=(tile%(SZ//SW))*SW/SZ,(tile//(SZ//SW))*SH/SZ; flip=rng.random()<.5; e0,e1=(1-1/SW,1/SW) if flip else (1/SW,1-1/SW); en=min(1.,t[-1]/.45); v0=0 if t[-1]>.25 else 0; vv=(1-en*(1-v0)) *0+ (x*en+(1-en)); vv=np.where(True,1-(1-x)*max(en,.35),0)
        mid=c+nn*.0009; V+=[c-s2*w[:,None]/2,mid,c+s2*w[:,None]/2]; N+=[nn-s2*.35,nn,nn+s2*.35]; yv=1-(y0+vv*(SH-2)/SZ+1/SZ)
        op=np.full(3*k,{0:.92,1:.78,2:.5,3:.65,9:1.}[int(la)] if not fly else 1.); CO.append(op)
        for e in (e0,.5,e1): U.append(np.stack([np.full(k,x0+e*SW/SZ),yv],1))
        for a_,b_ in ((0,k),(k,2*k)):
            for i in range(k-1): F+=[[o+a_+i,o+b_+i,o+a_+i+1],[o+b_+i,o+b_+i+1,o+a_+i+1]]
        o+=3*k
V=np.vstack(V);N=np.vstack(N);N/=np.linalg.norm(N,axis=1,keepdims=True);U=np.vstack(U);F=np.array(F); print('ribbons tris',len(F))
def weights(V):
    y=V[:,1]; hd=JN.index('c_head'); nk=JN.index('c_neck'); sp_=[JN.index('c_spine3'),JN.index('c_spine2')]; a=np.interp(y,[J[nk][1]-.12,J[hd][1]+.01],[0,1]); a=a*a*(3-2*a); lowm=np.interp(y,[1.18,1.32],[.5,0]); w=np.stack([a,(1-a)*.25,(1-a)*.75*(1-lowm),(1-a)*.75*lowm],1); return np.tile([hd,nk]+sp_,(len(V),1)),w
j,w=weights(V); out={'hair/V':V,'hair/F':F,'hair/N':N,'hair/uv':U,'hair/J':j,'hair/W':w,'hair/C':np.concatenate(CO)}
# the base: the captured surface, drawn in, photographed colour in shade
sk=S.v[S.lab==0]; far=cKDTree(sk).query(H,workers=-1)[0]; keep=(far>.013)&(H[:,1]>mk['hair']['low']+.03); Vb=H-Hn*(.0065)[:None] if False else H-Hn*.0065; Tb=T[keep[T].all(1)]; u_,i_=np.unique(Tb,return_inverse=True); vb,tb=fs.simplify(Vb[u_].astype(np.float32),i_.reshape(-1,3).astype(np.int32),target_count=5000,agg=3); vb=vb.astype(float); tb=tb.astype(np.int64); vm,ix,uv=xatlas.parametrize(vb.astype(np.float32),tb.astype(np.uint32)); V2,T2=vb[vm],ix.astype(np.int64); n2=on(V2); sz=2048; tg=tangents(V2,n2,T2,uv,T2); P_,Nn,Tt,m=layout(V2,n2,tg[:,:3],T2,uv,T2,sz); idx=np.where(m); q=P_[idx]
dd,fi,ww=S.at(q+Nn[idx]*.0065,hairf); C=np.zeros((sz,sz,3),np.float32); C[idx]=S.color(fi,ww)*tone*.62; C=fill(C,m.astype(np.float32)); Image.fromarray(C.clip(0,255).astype(np.uint8)).save(R+'out/hairbase_albedo.png')
f3=d[tree.query(q,workers=-1)[1]]; sg=layout(V2,n2,np.repeat(tg[:,3:],3,1),T2,uv,T2,sz)[2][idx][:,0]; tt=Tt[idx]; nn=Nn[idx]; b=np.cross(nn,tt)*np.sign(sg)[:,None]; an=np.arctan2(-(f3*b).sum(1)*-1,(f3*tt).sum(1)); fl=np.zeros((sz,sz,3),np.float32); fl[idx]=np.stack([np.cos(2*an)*.5+.5,-np.sin(2*an)*.5+.5,np.ones(len(an))*.8],1); fl=fill(fl,m.astype(np.float32)); Image.fromarray((fl*255).clip(0,255).astype(np.uint8)).resize((1024,1024)).save(R+'out/hairbase_flow.png')
j,w=weights(V2); out.update({'hairbase/V':V2,'hairbase/F':T2,'hairbase/N':n2,'hairbase/uv':uv,'hairbase/J':j,'hairbase/W':w,'hairbase/C':np.full(len(V2),.35)}); print('base tris',len(T2)); np.savez(R+'hair.npz',**out)
Image.fromarray(atlas[:2048,:2048].clip(0,255).astype(np.uint8)).save('o3.png')
