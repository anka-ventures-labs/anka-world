"""Carry colour and relief from a scan onto another mesh's UV layout."""
import sys
from scan import *; import gl,cv2,igl,moderngl
UVP=gl.ctx.program(vertex_shader='''#version 330
in vec2 u; in vec3 p; in vec3 n; in vec3 a; out vec3 P,N,A; void main(){gl_Position=vec4(u*2-1,0,1);P=p;N=n;A=a;}''',fragment_shader='''#version 330
in vec3 P,N,A; layout(location=0) out vec4 o; layout(location=1) out vec4 n; layout(location=2) out vec4 a; void main(){o=vec4(P,1);n=vec4(N,1);a=vec4(A,1);}''')
def layout(V,N,A,F,uv,uf,size):
    """Per texel: position, normal and one more vertex attribute, and whether anything is there. Row 0 is the top."""
    t=[gl.ctx.texture((size,size),4,dtype='f4') for _ in range(3)]; fb=gl.ctx.framebuffer(t); fb.use(); fb.clear(0,0,0,0)
    a=np.concatenate([uv[uf],V[F],N[F],A[F]],2).astype('f4'); b=gl.ctx.buffer(a.tobytes()); va=gl.ctx.vertex_array(UVP,[(b,'2f 3f 3f 3f','u','p','n','a')]); gl.ctx.disable(moderngl.DEPTH_TEST); va.render(); gl.ctx.enable(moderngl.DEPTH_TEST)
    o=[np.frombuffer(x.read(),'f4').reshape(size,size,4)[::-1].copy() for x in t]; [x.release() for x in t]; fb.release(); b.release()
    return o[0][...,:3],o[1][...,:3],o[2][...,:3],o[0][...,3]>0
class Source:
    def __init__(s,key,mk):
        s.v,s.f,s.t,s.g=load(key,mk['stem']); s.v=s.v.astype(float); s.n=normals(s.v,s.f); s.lab=np.load(ROOT+key+'/labels2.npy')
        s.img=np.asarray(Image.open(ROOT+f"{key}/{mk['stem']}_u0_v0_diffuse.png").convert('RGB'))
        if mk.get('donor') and s.img.shape[0]>8192: s.img=cv2.resize(s.img,(8192,8192),interpolation=cv2.INTER_AREA)      # cloth alone does not need every pore, and memory is short
    def at(s,P,keep):
        """Nearest point of the faces `keep`: distance, face, weights."""
        fi=np.where(keep)[0]; sub=s.f[fi]; d,i,c=igl.point_mesh_squared_distance(P.astype(float),s.v,sub.astype(np.int64))[:3]; T=s.v[sub[i]]
        a,b=T[:,1]-T[:,0],T[:,2]-T[:,0]; e=c-T[:,0]; aa,ab,bb,ea,eb=(a*a).sum(1),(a*b).sum(1),(b*b).sum(1),(e*a).sum(1),(e*b).sum(1); D=np.maximum(aa*bb-ab*ab,1e-20); y=(bb*ea-ab*eb)/D; z=(aa*eb-ab*ea)/D
        return np.sqrt(d),fi[i],np.stack([1-y-z,y,z],1).clip(0,1)
    def aside(s,P,fi,w,n):
        """How far beside its nearest point each point lies, along the surface: beyond an edge the nearest point stays on the edge, and its colour would be smeared outwards."""
        out=np.zeros(len(P),np.float32)
        for a in range(0,len(P),1000000): o=slice(a,a+1000000); e=P[o]-(s.v[s.f[fi[o]]]*w[o][...,None]).sum(1); out[o]=np.linalg.norm(e-n[o]*(e*n[o]).sum(1,keepdims=True),axis=1)
        return out
    def color(s,fi,w):
        uv=(s.t[s.g[fi]]*w[...,None]).sum(1); h,W=s.img.shape[:2]; n=len(uv); k=4096; m=np.zeros((-(-n//k)*k,2),np.float32); m[:n]=np.stack([uv[:,0]*W-.5,(1-uv[:,1])*h-.5],1); m=m.reshape(-1,k,2); out=np.zeros(m.shape[:2]+(3,),np.float32)
        # cv2.remap cannot address more than 32767 texels, 16384 is fine
        return cv2.remap(s.img,m[...,0],m[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).reshape(-1,3)[:n].astype(np.float32)
    def normal(s,fi,w):
        n=(s.n[s.f[fi]]*w[...,None]).sum(1); return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def fill(im,w):
    """Smoothly carry known texels (w 0..1) across unknown ones."""
    im=im.astype(np.float32); w=w.astype(np.float32); sh=im.ndim==2
    if sh: im=im[...,None]
    pyr=[(im*w[...,None],w)]
    while min(pyr[-1][1].shape)>2: 
        c,a=pyr[-1]; pyr.append((cv2.resize(c,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA).reshape(c.shape[0]//2,c.shape[1]//2,-1),cv2.resize(a,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)))
    c,a=pyr[-1]; up=c/np.maximum(a,1e-6)[...,None]
    for c,a in pyr[-2::-1]:
        u=cv2.resize(up,(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR).reshape(c.shape); k=np.clip(a*4,0,1)[...,None]; up=np.where(a[...,None]>1e-6,c/np.maximum(a,1e-6)[...,None]*k+u*(1-k),u)
    out=im*w[...,None]+up*(1-w[...,None]); return out[...,0] if sh else out
def tangents(V,N,F,uv,uf):
    """One frame per corner-vertex of the split mesh (glTF: tangent along +u, bitangent sign w)."""
    e1,e2=V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]; d1,d2=uv[uf[:,1]]-uv[uf[:,0]],uv[uf[:,2]]-uv[uf[:,0]]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; r=np.where(np.abs(r)<1e-14,1e-14,r)[:,None]
    t=(e1*d2[:,1:]-e2*d1[:,1:])/r; b=(e2*d1[:,:1]-e1*d2[:,:1])/r; ar=np.linalg.norm(np.cross(e1,e2),axis=1,keepdims=True); t=t/(np.linalg.norm(t,axis=1,keepdims=True)+1e-12)*ar; b=b/(np.linalg.norm(b,axis=1,keepdims=True)+1e-12)*ar
    T=np.zeros((len(uv),3)); B=T.copy(); n=T.copy(); n[uf.ravel()]=N[F.ravel()]
    for i in range(3): np.add.at(T,uf[:,i],t); np.add.at(B,uf[:,i],b)
    T-=n*(T*n).sum(1,keepdims=True); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12; s=np.sign((np.cross(n,T)*B).sum(1)); s[s==0]=1
    return np.c_[T,s]
