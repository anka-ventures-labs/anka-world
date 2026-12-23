import numpy as np
def loft(G,closed=False,flip=False):   # a surface through rows of points; normals from the grid itself
    G=np.asarray(G,float); m,n=G.shape[:2]; du=np.gradient(G,axis=0); dv=(np.roll(G,-1,1)-np.roll(G,1,1)) if closed else np.gradient(G,axis=1); N=np.cross(du,dv); N/=np.linalg.norm(N,axis=2)[...,None]+1e-12
    c=n if closed else n-1; i,j=np.meshgrid(np.arange(m-1),np.arange(c),indexing='ij'); a=(i*n+j).ravel(); b=(i*n+(j+1)%n).ravel(); F=np.concatenate([np.stack([a,a+n,b],1),np.stack([b,a+n,b+n],1)]); V=G.reshape(-1,3); N=N.reshape(-1,3)
    g=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); 
    if np.einsum('ij,ij->i',g,N[F[:,0]]).sum()<0: F=F[:,::-1]
    return (V,-N,F[:,::-1]) if flip else (V,N,F)
def face_out(m,c):   # turn a mesh so that it faces away from the point c
    V,N,F=m; return (V,N,F) if ((V-c)*N).sum()>0 else (V,-N,F[:,::-1])
def bez(*p,n=8): 
    t=np.linspace(0,1,n)[:,None]; p=[np.asarray(q,float) for q in p]
    return (1-t)*p[0]+t*p[1] if len(p)==2 else (1-t)**2*p[0]+2*t*(1-t)*p[1]+t*t*p[2] if len(p)==3 else (1-t)**3*p[0]+3*t*(1-t)**2*p[1]+3*t*t*(1-t)*p[2]+t**3*p[3]
def box(c,s,r=.002,R=None):   # a small box with softened edges
    c,s=np.array(c,float),np.array(s,float)/2; r=min(r,*(s*.9)); out=[]; q=np.array([-1,-1,1,1]); V,N,F=[],[],[]
    for ax in range(3):
        for sg in (-1,1):
            a,b=[i for i in range(3) if i!=ax]; k=len(V)*1; base=sum(len(x) for x in V); P=[]; 
            for sa,sb in ((-1,-1),(1,-1),(1,1),(-1,1)): p=np.zeros(3); p[ax]=sg*s[ax]; p[a]=sa*(s[a]-r); p[b]=sb*(s[b]-r); P.append(p)
            P=np.array(P); n=np.zeros((4,3)); n[:,ax]=sg; V.append(P); N.append(n); f=np.array([[0,1,2],[0,2,3]]); g=np.cross(P[1]-P[0],P[2]-P[0])[ax]*sg; F.append((f if g>0 else f[:,::-1])+base)
    V,N,F=np.concatenate(V),np.concatenate(N),np.concatenate(F)
    # bevels between neighbouring faces
    key={}; 
    for i,(v,n) in enumerate(zip(V,N)): key.setdefault(tuple(np.sign(v).astype(int)),[]).append(i)
    ex=[]
    for a in range(24):
        for b in range(a+1,24):
            if (N[a]*N[b]).sum()!=0: continue
            if tuple(np.sign(V[a]).astype(int))!=tuple(np.sign(V[b]).astype(int)): continue
            e=[i for i in range(3) if N[a][i]==0 and N[b][i]==0][0]; ka=[i for i in range(24) if (N[i]==N[a]).all() and np.sign(V[i])[e]==-np.sign(V[a])[e] and all(np.sign(V[i])[q]==np.sign(V[a])[q] for q in range(3) if q!=e)][0]; kb=[i for i in range(24) if (N[i]==N[b]).all() and np.sign(V[i])[e]==-np.sign(V[b])[e] and all(np.sign(V[i])[q]==np.sign(V[b])[q] for q in range(3) if q!=e)][0]
            if a<ka:
                for t in ([a,b,kb],[a,kb,ka]): g=np.cross(V[t[1]]-V[t[0]],V[t[2]]-V[t[0]]); ex.append(t if g@(N[a]+N[b])>0 else t[::-1])
    for k in key.values():
        if len(k)==3: g=np.cross(V[k[1]]-V[k[0]],V[k[2]]-V[k[0]]); ex.append(k if g@N[k].sum(0)>0 else k[::-1])
    F=np.concatenate([F,np.array(ex)]); V=V@R.T if R is not None else V; N=N@R.T if R is not None else N; return V+c,N,F
