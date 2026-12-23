"""How the mirror swings: the turn about the upright and the move that bring the open mirror's outlines onto the folded shape."""
from mirfit import *
import mircam
O,N,S=planes(HEAD); S=np.array([v+('R' if o[0]*CT[0]<0 else '') for v,o in zip(S,O)]); S=np.array(['044' if v=='044R' else v for v in S])
Oo,No,So=planes(OPEN); P0=np.array([-.95,1.1,-.74]); mid={'102':(D,(620,300)),'101':(E,(250,250))}
for v,(t,q) in mid.items(): _,r_=rays(v,tile(v,*t)([q])); k=So==v; No[k]*=-np.sign(No[k]@r_[0])[:,None]
def hinge(phi,h,which=('101','102'),soft=.0001):
    k=np.isin(So,which); Q=R.from_euler('y',phi,degrees=True); o,n=Q.apply(Oo[k]-P0)+P0,Q.apply(No[k]); B_=bary(n)@h; T=np.zeros(3); w=np.ones(len(o))
    for _ in range(30): A_=np.vstack([n*w[:,None],np.eye(3)*soft/.1*30]); e0=B_-((o-CT)*n).sum(1); T=np.linalg.lstsq(A_,np.r_[e0*w,0,0,0],rcond=None)[0]; e=e0-n@T; w=1/np.maximum(1,np.abs(e)/.003)
    return e,T,So[k]
def joint(phi,h,along=.3,across=.008):
    """both open photos share one move; each may also be a little off, mostly in how far away it was"""
    Q=R.from_euler('y',phi,degrees=True); vs=['101','102']; n=Q.apply(No); o=Q.apply(Oo-P0)+P0; b=bary(n)@h-((o-CT)*n).sum(1); X=np.zeros((len(n),9)); X[:,:3]=n; reg=[]
    for i,v in enumerate(vs):
        k=So==v; X[k,3+3*i:6+3*i]=n[k]; ax=P0-o[k][0]; ax/=np.linalg.norm(ax); M=(np.eye(3)-np.outer(ax,ax))/across+np.outer(ax,ax)/along; Z=np.zeros((3,9)); Z[:,3+3*i:6+3*i]=M*.0015; reg.append(Z)
    Z=np.zeros((3,9)); Z[:,:3]=np.diag([1/.1,1/.004,1/.1])*.0015; reg=np.vstack(reg+[Z]); w=np.ones(len(n))
    for _ in range(40): x=np.linalg.lstsq(np.vstack([X*w[:,None],reg]),np.r_[b*w,np.zeros(9)],rcond=None)[0]; e=b-X@x; w=1/np.maximum(1,np.abs(e)/.0015)
    return e,x,(np.minimum(np.abs(e),.006)**2).sum()/.0015**2+((reg@x)**2).sum()/.0015**2
if __name__=='__main__':
    h,r,w,t=fit(O,N,S,1e-3)
    for phi in range(0,100,5): e,x,c=joint(phi,h); print(phi,round(c,1),{v:round(1e3*np.sqrt((e[So==v]**2).mean()),1) for v in('101','102')},(x*1e3).round(0).tolist())
