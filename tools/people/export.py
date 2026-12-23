"""One skinned character: head, limbs, eyes and garments on the MHR joints, bound in the captured pose."""
import sys; sys.path.insert(0,'lab')
from bake import *; from seg import adj; from scipy.spatial import cKDTree; from scipy.spatial.transform import Rotation as Ro; import scipy.sparse as sp,pygltflib as G
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); R=ROOT+KEY+'/'; W=dict(np.load(R+'wrap.npz',allow_pickle=True)); X,F,part=W['X'].copy(),W['F'],W['part']; rig=np.load('mhr/assets/rig.npz'); JN=[str(x) for x in rig['joint_names']]; PA=rig['joint_parents']; q=np.load('mhr/assets/lod1.npz'); uv,uf=q['texcoords'].astype(float),q['texcoord_faces']; si,sw=q['skin_indices'].astype(int),q['skin_weights'].astype(float)
nj=len(JN); J=W['state'][:,:3]/100; B=np.zeros((len(X),nj)); np.add.at(B,(np.arange(len(X))[:,None],si),sw); B/=B.sum(1,keepdims=True); E=np.load(R+'eyes.npz'); caps=np.load('lab/mhr_eyes.npz')
# lids rest on the ball
for s in 'rl':
    c=E['c_'+s]; L=caps['loop_'+s]; near=np.where(np.linalg.norm(X-c,axis=1)<.03)[0]; d=X[near]-c; r=np.linalg.norm(d,axis=1); lo=.0121+.00035; k=(r<lo)&(d[:,2]>0); X[near[k]]=c+d[k]/r[k,None]*lo; print('lid points lifted',k.sum())
N=normals(X,F); Z=np.load(R+'head_raw.npz'); cap=np.r_[caps['cap_r'],caps['cap_l']]; Dg={}
for g in ('top','legs','shoe'): Dg[g]=dict(np.load(R+g+'.npz'))
def body_weights(V,parts,it,T,src):
    f=F[np.isin(part[F],parts).all(1)]; d,i,c=igl.point_mesh_squared_distance(V,X,f.astype(np.int64))[:3]; a,b,e=(X[f[i][:,k]] for k in range(3)); w=1/(np.stack([np.linalg.norm(c-z,axis=1) for z in (a,b,e)],1)+1e-5); w/=w.sum(1,keepdims=True); M=sum(B[f[i][:,k]]*w[:,k:k+1] for k in range(3))
    # corners split for texture must keep moving together
    u,inv=np.unique(V.round(6),axis=0,return_inverse=True); inv=inv.ravel(); n=len(u); m=np.zeros((n,nj)); np.add.at(m,inv,M); m/=np.bincount(inv)[:,None]; A=adj(inv[T],n); D=np.asarray(A.sum(1)).ravel()[:,None]+1e-9
    for _ in range(it): m=.5*m+.5*(A@m)/D
    return m[inv]
fk=[i for i,n in enumerate(JN) if n.startswith(('r_foot','r_talo','r_subt','r_trans','r_ball'))]
surf={}
hf=np.setdiff1d(Z['ff'],cap); ab=Z['ab']; surf['head']=(X,F[hf],N,(uv-ab[:2])/(ab[2:]-ab[:2]),uf[hf],B)
rest=np.setdiff1d(np.arange(len(F)),np.r_[Z['ff'],cap]); cover=np.zeros(len(X),bool)
gl_=np.vstack([Dg[g]['V'] for g in Dg]); 
for g in Dg:
    V,T=Dg[g]['V'],Dg[g]['F']; d,i,c=igl.point_mesh_squared_distance(X,V,T.astype(np.int64))[:3]; e=c-X; r=np.sqrt(d); cover|=(r<.05)&(((e*N).sum(1)>.55*r)|(r<.004))
for s in 'lr':
    e,w_=J[JN.index(s+'_lowarm')],J[JN.index(s+'_wrist')]; L_=np.linalg.norm(w_-e); cover|=(part=='arm')&(X[:,0]*(1 if s=='l' else -1)>0)&(((X-e)@((w_-e)/L_))<L_*.72)
cover|=(part=='foot'); cover[part=='hand']&=False
A=adj(F,len(X)); D=np.asarray(A.sum(1)).ravel(); full=cover.copy()
for _ in range(5): full&=(A@full.astype(np.float32))>=D-.5
gone=full[F].all(1); X2=X-N*(.005*cover)[:,None]; surf['body']=(X2,F[rest[~gone[rest]]],N,uv,uf[rest[~gone[rest]]],B); print('body faces kept',(~gone[rest]).sum(),'of',len(rest))
surf['head']=(np.where((cover&(part!='head'))[:,None],X2,X),)+surf['head'][1:]
for g,parts,it in (('top',['trunk','arm'],6),('legs',['trunk','leg'],5)): 
    d=Dg[g]; surf[g]=(d['V'],d['F'],d['N'],d['uv'],d['F'],body_weights(d['V'],parts,it,d['F'],None))
d=Dg['shoe']; wt=body_weights(d['V'],['foot'],3,d['F'],None); surf['shoe_r']=(d['V'],d['F'],d['N'],d['uv'],d['F'],wt)
def glob(st,j): return Ro.from_quat(st[j,3:7]),st[j,:3]/100
V=np.zeros_like(d['V']); Nn=np.zeros_like(V); wl=np.zeros_like(wt); mir=np.array([-1.,1,1])
fj=[j for j in range(nj) if wt[:,j].max()>0]
for j in fj:
    l=JN.index(JN[j].replace('r_','l_',1)) if JN[j].startswith('r_') else j; wl[:,l]+=wt[:,j]; (Rr,tr),(Rr0,_),(Rl,tl),(Rl0,_)=glob(W['state'],j),glob(W['rstate'],j),glob(W['state'],l),glob(W['rstate'],l)
    f_=lambda p: (Rl*Rl0.inv()).apply((Rr*Rr0.inv()).inv().apply(p)*mir); V+=wt[:,j:j+1]*(f_(d['V']-tr)+tl); Nn+=wt[:,j:j+1]*f_(d['N'])
surf['shoe_l']=(V,d['F'][:,::-1],Nn/np.linalg.norm(Nn,axis=1,keepdims=True),d['uv'],d['F'][:,::-1],wl); print('left shoe lowest',V[:,1].min().round(4),'right',d['V'][:,1].min().round(4))
for s in 'rl':
    w=np.zeros((len(E['V_'+s]),nj)); w[:,JN.index(s+'_eye')]=1; surf['eye_'+s]=(E['V_'+s],E['F_'+s],E['N_'+s],E['uv_'+s],E['F_'+s],w)
J[JN.index('r_eye')]=E['c_r']; J[JN.index('l_eye')]=E['c_l']
LV=[];LF=[];LU=[];LN=[];o_=0; rng=np.random.default_rng(2)
for s in 'rl':
    L=X[caps['loop_'+s]]; c=E['c_'+s]; a,b=L[:,0].argmin(),L[:,0].argmax(); n_=len(L); k=(b-a)%n_; r1=np.arange(a,a+k+1)%n_; r2=np.arange(b,b+n_-k+1)%n_; up,lo=(r1,r2[::-1]) if L[r1][:,1].mean()>L[r2][:,1].mean() else (r2[::-1],r1)
    for run,ln_,row,sgy in ((up,.0075,0,1),(lo,.0038,1,-1)):
        p=L[run]; t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; t/=t[-1]; q_=np.linspace(.06,.97,26) if s=='r' else np.linspace(.03,.94,26); p=np.stack([np.interp(q_,t,p[:,j]) for j in range(3)],1); outer=(q_ if s=='l' else 1-q_)[:,None]; d_=p-c; d_/=np.linalg.norm(d_,axis=1,keepdims=True); side_=np.array([1. if s=='l' else -1,0,0]); ln2=ln_*np.interp(outer[:,0],[0,.35,.85,1],[.45,.8,1.1,.9])[:,None]
        dir1=d_*1.+np.array([0,-.35*sgy,0])+side_*(outer-.45)*.7; dir2=d_*.45+np.array([0,1.0*sgy,0])+side_*(outer-.45)*.9; dir1/=np.linalg.norm(dir1,axis=1,keepdims=True); dir2/=np.linalg.norm(dir2,axis=1,keepdims=True); p0=p+d_*.0002; p1=p0+dir1*ln2*.5; p2=p1+(dir1*.45+dir2*.55)*ln2*.35; p3=p2+dir2*ln2*.3
        for g_,vv in zip((p0,p1,p2,p3),(0,.45,.75,1)): LV.append(g_); LN.append(d_); LU.append(np.stack([np.linspace(0,1,26),np.full(26,1-(row+.02+vv*.96)/2)],1))
        for a_ in range(3):
            for i in range(25): A0=o_+a_*26+i; LF+=[[A0,A0+26,A0+1],[A0+1,A0+26,A0+27]]
        o_+=4*26
LV,LN,LU=np.vstack(LV),np.vstack(LN),np.vstack(LU); w=np.zeros((len(LV),nj)); w[:,JN.index('c_head')]=1; surf['lash']=(LV,np.array(LF),LN,LU,np.array(LF),w,np.full(len(LV),.8))
im=np.zeros((512,1024,4),np.float32); im[...,:3]=(22,16,14); sub=4; al=np.zeros((512,1024*1),np.float32)
for row,num in ((0,95),(1,55)):
    for j in range(num):
        x0=rng.uniform(4,1020); ln_=rng.uniform(.6,1.)*245; bend=rng.normal(0,14)+ (-1)**j*8; yy=np.arange(0,ln_,.5); xs=x0+bend*(yy/ln_)**1.6; wd=(2.6 if row==0 else 1.8)*(1-yy/ln_)**.7+.35
        for y_,x_,w_ in zip(yy,xs,wd):
            for xi in range(int(x_-4),int(x_+5)):
                if 0<=xi<1024: Y=int(row*256+4+y_); al[min(Y,511),xi]=max(al[min(Y,511),xi],np.clip(w_+.5-abs(xi-x_),0,1))
im[...,3]=al*255; Image.fromarray(im.astype(np.uint8)).save(R+'out/lash_albedo.png'); Image.fromarray(np.full((8,8,3),(0,128,200),np.uint8)).save(R+'out/lash_flow.png')
if os.path.exists(R+'hair.npz'):
    h=np.load(R+'hair.npz')
    for k in sorted({a.split('/')[0] for a in h.files}):
        w=np.zeros((len(h[k+'/V']),nj)); np.add.at(w,(np.arange(len(w))[:,None],h[k+'/J']),h[k+'/W']); surf[k]=(h[k+'/V'],h[k+'/F'],h[k+'/N'],h[k+'/uv'],h[k+'/F'],w,h[k+'/C'])
def pack(V,Fv,N,uv_,Fu,w,C=None):
    """Split corners by texture coordinate, y down for glTF."""
    c=np.stack([Fv.ravel(),Fu.ravel()],1); u,i=np.unique(c,axis=0,return_inverse=True); i=i.reshape(-1,3); a,b=u.T; tg=tangents(V,N,Fv,uv_,Fu)[b]; o=np.argsort(-w[a],1)[:,:8]; ww=np.take_along_axis(w[a],o,1); ww[ww<.004]=0; ww/=ww.sum(1,keepdims=True); o[ww==0]=0
    t=np.stack([uv_[b,0],1-uv_[b,1]],1); return V[a],N[a],tg,t,i,o,ww,(None if C is None else np.stack([C[a],np.full(len(a),.06),np.zeros(len(a)),np.zeros(len(a))],1))
g=G.GLTF2(); g.scene=0; g.asset=G.Asset(version='2.0',copyright='Derived from HSRD-100 by Digital Reality Lab (www.digitalrealitylab.com), CC BY 4.0, modified. Body: Meta MHR, Apache 2.0.'); blob=bytearray()
def acc(a,ty,ct,mm=False,target=34962):
    while len(blob)%4: blob.append(0)
    b=a.tobytes(); g.bufferViews.append(G.BufferView(buffer=0,byteOffset=len(blob),byteLength=len(b),target=target)); blob.extend(b); g.accessors.append(G.Accessor(bufferView=len(g.bufferViews)-1,componentType=ct,count=len(a),type=ty,min=a.min(0).tolist() if mm else None,max=a.max(0).tolist() if mm else None)); return len(g.accessors)-1
for j in range(nj):
    p=PA[j]; t=J[j]-(J[p] if p>=0 else 0); g.nodes.append(G.Node(name=JN[j],translation=[float(k) for k in t],children=[int(k) for k in np.where(PA==j)[0]]))
ib=np.tile(np.eye(4,dtype=np.float32),(nj,1,1)); ib[:,3,:3]=-J; g.skins.append(G.Skin(joints=list(range(nj)),skeleton=0,inverseBindMatrices=acc(ib.reshape(nj,16),'MAT4',5126,target=None)))
tot=0; roots=[0]
for name,s in surf.items():
    V,n,tg,t,i,o,w,co=pack(*s); tot+=len(i); at=G.Attributes(POSITION=acc(V.astype(np.float32),'VEC3',5126,True),NORMAL=acc(n.astype(np.float32),'VEC3',5126),TANGENT=acc(tg.astype(np.float32),'VEC4',5126),TEXCOORD_0=acc(t.astype(np.float32),'VEC2',5126),JOINTS_0=acc(o[:,:4].astype(np.uint16),'VEC4',5123),WEIGHTS_0=acc(w[:,:4].astype(np.float32),'VEC4',5126))
    if co is not None: at.COLOR_0=acc(co.astype(np.float32),'VEC4',5126)
    if o.shape[1]>4: at.JOINTS_1=acc(o[:,4:].astype(np.uint16),'VEC4',5123); at.WEIGHTS_1=acc(w[:,4:].astype(np.float32),'VEC4',5126)
    g.meshes.append(G.Mesh(name=name,primitives=[G.Primitive(attributes=at,indices=acc(i.astype(np.uint32).reshape(-1,1),'SCALAR',5125,target=34963),material=None)])); g.nodes.append(G.Node(name=name,mesh=len(g.meshes)-1,skin=0)); roots.append(len(g.nodes)-1); print(name,'verts',len(V),'tris',len(i))
if os.path.exists(R+'motion.npz'):
    m=np.load(R+'motion.npz')
    for a in ('idle','walk'):
        r=m[a+'/root']; ti=acc((np.arange(len(r))/30).astype(np.float32)[:,None],'SCALAR',5126,True,None); an=G.Animation(name=a,samplers=[G.AnimationSampler(input=ti,output=acc((r-J[0]).astype(np.float32),'VEC3',5126,target=None))],channels=[G.AnimationChannel(sampler=0,target=G.AnimationChannelTarget(node=1,path='translation'))])
        for k in m.files:
            if k.startswith(a+'/q/'): an.samplers.append(G.AnimationSampler(input=ti,output=acc(m[k].astype(np.float32),'VEC4',5126,target=None))); an.channels.append(G.AnimationChannel(sampler=len(an.samplers)-1,target=G.AnimationChannelTarget(node=JN.index(k.split('/')[-1]),path='rotation')))
        g.animations.append(an)
g.scenes.append(G.Scene(nodes=roots)); g.buffers.append(G.Buffer(byteLength=len(blob))); g.set_binary_blob(bytes(blob)); g.save(R+'out/person.glb'); print('total tris',tot,'MB',round(len(blob)/1e6,1))
json.dump(dict(names=JN,parents=PA.tolist(),pos=J.tolist()),open(R+'out/joints.json','w'))
for a in ('top','legs','shoe'):
    m=np.load(R+a+'_maps.npz'); r=m['r'].astype(np.float32); nz=np.sqrt(np.clip(1-(r**2).sum(-1),.1,1)); n_=np.dstack([r,nz]); n_/=np.linalg.norm(n_,axis=-1,keepdims=True); Image.fromarray(m['C']).save(R+f'out/{a}_albedo.png'); Image.fromarray(((n_*.5+.5)*255).round().astype(np.uint8)).save(R+f'out/{a}_normal.png')
