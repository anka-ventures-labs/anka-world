import sys; sys.path.insert(0,'lab')
from scan import *; import cv2,scipy.sparse as sp
from scipy.sparse.csgraph import connected_components as cc
SKIN,HAIR,TOP,LEGS,SHOE,JUNK=range(6); NAMES='skin hair top legs shoe junk'.split()
def vcolor(key,v,f,t,g):
    im=np.asarray(Image.open(ROOT+key+'/color8k.jpg')); h,w=im.shape[:2]
    uv=np.zeros((len(v),2)); uv[f.ravel()]=t[g.ravel()]
    x=(uv[:,0]*w).astype(int).clip(1,w-2); y=((1-uv[:,1])*h).astype(int).clip(1,h-2)
    return np.mean([im[y+a,x+b] for a in(-1,0,1) for b in(-1,0,1)],0)/255
def adj(f,n):
    e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); a=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)).tocsr(); return ((a+a.T)>0).astype(np.float32)
def vote(l,A,k,n=6,keep=1.):
    H=np.eye(n,dtype=np.float32)[l]; U=H.copy()
    for _ in range(k): H=A@H; H/=H.sum(1,keepdims=True)+1e-9; H=(H+keep*U)/(1+keep)
    return H.argmax(1)
def islands(l,f,n,least):
    """Give small patches the label around them."""
    for _ in range(4):
        ok=(l[f[:,0]]==l[f[:,1]]),(l[f[:,1]]==l[f[:,2]]),(l[f[:,2]]==l[f[:,0]])
        e=np.vstack([f[o][:,p] for o,p in zip(ok,([0,1],[1,2],[2,0]))]); _,c=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)),False)
        small=np.bincount(c)[c]<least
        if not small.any(): break
        A=adj(f,n); H=np.eye(6,dtype=np.float32)[l]; H[small]=0
        for _ in range(60): 
            G=A@H; G/=G.sum(1,keepdims=True)+1e-9; H[small]=G[small]
        got=small&(H.sum(1)>0); l=l.copy(); l[got]=H[got].argmax(1)
    return l
def her(key,stem):
    v,f,t,g=load(key,stem); c=vcolor(key,v,f,t,g); hsv=cv2.cvtColor((c[None]*255).astype('uint8'),cv2.COLOR_RGB2HSV)[0].astype(float); h,s,val=hsv.T; h*=2; y=v[:,1]
    lum=c@[.3,.59,.11]; r,gg,b=c.T
    l=np.full(len(v),TOP)
    blue=(b>r*1.12)
    l[(y<1.03)&(y>.1)]=LEGS; l[(y<.96)&(y>.6)&(np.abs(v[:,0]+.06)>.19)]=TOP
    skin=(r>b*1.17)&(r>gg*1.04)&(lum>.36)&(h<45); l[skin&(y>1.2)]=SKIN; l[skin&(y>.6)&(y<.95)]=SKIN
    l[(y>1.12)&(lum<.36)&(r>=b*.98)&((v[:,2]<-.02)|(y>1.33))]=HAIR; l[(y>1.36)&(l==TOP)]=HAIR
    l[(y<.1)]=SHOE
    l[(y<.95)&(gg>r*1.12)&(gg>b*1.4)&(s>90)]=JUNK
    return v,f,t,g,c,l
if __name__=='__main__':
    import gl
    v,f,t,g,c,l=her('HSR0028-058','HSR0028-Body-058_LOD0'); A=adj(f,len(v)); l=vote(l,A,12); l=islands(l,f,len(v),1500)
    np.save(ROOT+'HSR0028-058/labels.npy',l); print(dict(zip(NAMES,np.bincount(l,minlength=6))))
    pal=np.array([[1,.7,.5],[.45,.2,.1],[.9,.9,.95],[.2,.4,.8],[.2,.8,.4],[1,0,1]])
    m=gl.mesh(v,f,c=pal[l]); gl.sheet([gl.draw([m],y,(0,.84,0),.88,(480,900)) for y in (0,1.57,3.14,-1.57)],'o1.png')
    gl.sheet([gl.draw([m],y,(0,1.45,0),.22,(640,640)) for y in (0,1.2,-1.2)],'o2.png')
