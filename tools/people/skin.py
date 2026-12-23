"""Head and hand textures from the scan: hair taken off the skin, covered parts filled from the other side."""
import sys; sys.path.insert(0,'lab')
from bake import *; from seg import adj; import scipy.sparse as sp
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); S=Source(KEY,mk); W=dict(np.load(ROOT+KEY+'/wrap.npz',allow_pickle=True)); X,F,part=W['X'],W['F'],W['part']; N=normals(X,F)
q=np.load('mhr/assets/lod1.npz'); base=q['base_shape']/100.; uv,uf=q['texcoords'].astype(float),q['texcoord_faces']; fine=np.load(ROOT+KEY+'/fine.npz')['scan']
# where the scan shows clean skin, 0..1, per scan vertex: away from hair, cloth and the eyeballs
A=adj(S.f,len(S.v)); D=np.asarray(A.sum(1)).ravel()+1e-9; ok=(S.lab==0).astype(np.float32)
hc=X[part=='head'].mean(0)+[0,-.01,0]
for r,ids in (('lids_r',0),('lids_l',5)):
    L=W[r].astype(float); c=L.mean(0); e=(S.v-c)[:,:2]; pol=np.arctan2(L[:,1]-c[1],L[:,0]-c[0]); o=np.argsort(pol); rad=np.interp(np.arctan2(e[:,1],e[:,0]),np.r_[pol[o]-2*np.pi,pol[o],pol[o]+2*np.pi],np.tile(np.linalg.norm((L-c)[o,:2],axis=1),3)); ok[(np.linalg.norm(e,axis=1)<rad*1.0)&(np.abs(S.v[:,2]-c[2])<.02)]=0
hairn=(S.lab==1).astype(np.float32)
for _ in range(9): hairn=np.maximum(hairn,(A@hairn)/D*1.02).clip(0,1)
ok[(hairn>.25)]=0
def bake(sel,ab,size,name,mirror_only=None):
    ff=np.where(sel)[0]; u2=(uv-ab[:2])/(ab[2:]-ab[:2]); P,n,B,m=layout(X,N,base,F[ff],u2,uf[ff],size); idx=np.where(m); print(name,'texels',len(idx[0]))
    d,fi,w=S.at(P[idx],ok[S.f].min(1)>.5); col=S.color(fi,w); sn=S.normal(fi,w); good=np.clip((.004-d)/.002,0,1) if name=='head' else np.clip((.014-d)/.004,0,1); good*=np.clip(((sn*n[idx]).sum(1)-.35)/.3,0,1)
    # the rim of the known area is where strands and shadow sit
    C=np.zeros((size,size,3),np.float32); G=np.zeros((size,size),np.float32); C[idx]=col; G[idx]=good; rel=np.zeros((size,size,3),np.float32); rel[idx]=sn
    return P,n,B,m,C,G,rel,ff,u2
def erode(G,m,px): k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*px+1,)*2); G2=cv2.erode(np.where(m,G,1).astype(np.float32),k); return np.minimum(G,cv2.GaussianBlur(G2,(0,0),px/2.5))
if __name__=='__main__':
    hs=np.isin(part,['head','neck'])[F].any(1)&(uv[uf][:,:,1].max(1)<.47)&(uv[uf][:,:,0].max(1)<.505); 
    b=uv[uf[hs]].reshape(-1,2); print('head island',b.min(0),b.max(0)); ab=np.r_[b.min(0)-.003,b.max(0)+.003]; ab[2:]=ab[:2]+(ab[2:]-ab[:2]).max(); SZ=4096
    P,n,B,m,C,G,rel,ff,u2=bake(hs,ab,SZ,'head')
    np.savez(ROOT+KEY+'/head_raw.npz',ab=ab,ff=ff); np.save(ROOT+KEY+'/head_C.npy',C.astype(np.uint8)); np.save(ROOT+KEY+'/head_G.npy',G.astype(np.float16)); np.save(ROOT+KEY+'/head_B.npy',B.astype(np.float32)); np.save(ROOT+KEY+'/head_rel.npy',rel.astype(np.float16)); 
    Image.fromarray(np.hstack([C,np.where(G[...,None]>.5,C,[255,0,255]).astype(np.float32)]).astype(np.uint8)).resize((2000,1000)).save('o1.png')
