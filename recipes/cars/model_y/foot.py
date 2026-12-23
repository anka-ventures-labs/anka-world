"""The windscreen pillar runs into the wing and bonnet corner in one curve (photos 045, 058-062, 103): the seam between them is only a gap."""
from build1 import *
sys.path.insert(0,os.path.expanduser('~/anka-world/tools'))
from vehicles.blend import Blend,steps
from scipy.ndimage import map_coordinates
RB,RU=.065,.050
_ub=np.linspace(0,ub,6000); _top=band.eval(*B.back(np.c_[_ub,0*_ub+vb])); _k=(_top[:,2]>-1.17)&(_top[:,2]<-.90)&(_top[:,0]<0); _tu,_tp=_ub[_k],_top[_k]
_s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(_tp,axis=0),axis=1))]; TU=np.interp(np.arange(0,_s[-1],.002),_s,_tu); SEAM=np.stack([np.interp(np.arange(0,_s[-1],.002),_s,_tp[:,i]) for i in range(3)],1); NT=len(TU); Z=SEAM[:,2]
if Z[0]>Z[-1]: TU,SEAM=TU[::-1],SEAM[::-1]; Z=SEAM[:,2]
VB=B.back(np.c_[0*np.linspace(0,.14,90),vb-np.linspace(0,.14,90)])[1]; VU=np.linspace(0,.16,110)
UB=B.back(np.c_[TU,0*TU])[0]
def edge(s,F):   # the sheet's own parameter at each place along the seam
    u=np.linspace(0,F.pu[-1],8000); a=F.back(np.c_[u,0*u])[0]; E=s.eval(a,0*a+s.gv[0]); d,i=cKDTree(E).query(SEAM); return a[i],d
UT,dt_=edge(tent,A); UH,dh=edge(hood,H); front=Z<-1.0376; print('seam misses mm',(np.where(front,dh,dt_)*1000).max().round(1))
VT=A.back(np.c_[0*VU,VU])[1]; VH=H.back(np.c_[0*VU,VU])[1]
sec=lambda s,U_,V_:np.array([s.eval(np.full(len(V_),q),V_) for q in U_])
SB=sec(band,UB,VB); ST=sec(tent,UT,VT); SH_=sec(hood,UH,VH); SU=np.where(front[:,None,None],SH_,ST); SU=SU+(SB[:,:1]-SU[:,:1])*np.clip(1-VU/RU,0,1)[None,:,None]
arc_=lambda S:np.concatenate([np.zeros((NT,1)),np.cumsum(np.linalg.norm(np.diff(S,axis=1),axis=2),1)],1); AB,AT,AH=arc_(SB),arc_(ST),arc_(SH_)
ssm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); W_=ssm((Z+1.15)/.08)*ssm((-.915-Z)/.05)
BL=Blend(steps(SB,34,RB),steps(SU,26,RU),W_)
print('moves at most mm',(np.linalg.norm(BL.new-BL.old,axis=2).max()*1000).round(1))
def flow(name,s,side,U_,V_,AR):
    L=PARTS[name]
    for j in range(0,len(L),2):
        v,n,f=L[j]; n=np.nan_to_num(n); near=np.nonzero((v[:,2]>-1.25)&(v[:,2]<-.85)&(v[:,1]>.93)&(v[:,0]<0))[0]
        if not len(near): continue
        u,w,_=s.foot(v[near]); o=np.argsort(U_); t=np.interp(u,U_[o],np.arange(NT)[o],left=-1,right=NT); k=np.interp(w,*((V_,np.arange(len(V_))) if V_[0]<V_[-1] else (V_[::-1],np.arange(len(V_))[::-1])))
        d=map_coordinates(AR,[np.clip(t,0,NT-1),k],order=1); d[k>=len(V_)-1.01]=np.nan; m=s.frame(u,w)[2]; q=v.copy(),n.copy(); q[0][near],q[1][near]=BL.carry(v[near],n[near],side,t,d,m); L[j]=(q[0],q[1],f); L[j+1]=(q[0]*[-1,1,1],q[1]*[-1,1,1],f[:,::-1]); print(name,j,'moved',(np.linalg.norm(q[0]-v,axis=1)>1e-5).sum(),'most mm',(np.linalg.norm(q[0]-v,axis=1).max()*1000).round(1))
def foot():
    for n in('paint.fender','black.linera'): flow(n,band,-1,UB,VB,AB)
    i=~front; flow('paint.rail',tent,1,np.where(i,UT,-9-np.arange(NT)[::-1]),VT,AT); flow('paint.hood',hood,1,np.where(front,UH,9+np.arange(NT)),VH,AH)
if __name__=='__main__': foot(); save('/tmp/foot.npz')
