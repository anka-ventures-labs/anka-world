"""Where the open mirror sits: width across the mirrors from Tesla's figures through photo 113, the rest from 101 and 102."""
from mirhinge import *
TIP,INN=-1.0645+.0015,-.8815
def place(phi,h,which=('102',)):
    Q=R.from_euler('y',phi,degrees=True); u=np.array([[-1.,0,0],[1.,0,0]]); H=(bary(Q.apply(u))@h)+Q.apply(u)@(CT-P0)+u@P0   # reach before the move
    # reach(u) - Q u . T = wanted
    a=np.vstack([Q.apply(u)*[[1],[1]]]); b=H-np.array([-TIP,INN]); k=np.isin(So,which); n=Q.apply(No[k]); o=Q.apply(Oo[k]-P0)+P0; e0=bary(n)@h-((o-CT)*n).sum(1); vs=list(which); X=np.zeros((len(n),3+3*len(vs))); X[:,:3]=n; reg=[]
    for i,v in enumerate(vs):
        kk=So[k]==v; X[kk,3+3*i:6+3*i]=n[kk]; ax=P0-o[kk][0]; ax/=np.linalg.norm(ax); M=(np.eye(3)-np.outer(ax,ax))/.004+np.outer(ax,ax)/.4; Z=np.zeros((3,X.shape[1])); Z[:,3+3*i:6+3*i]=M*.0015; reg.append(Z)
    Z=np.zeros((2,X.shape[1])); Z[:,:3]=a; A_=np.vstack([Z*30]+reg+[np.eye(X.shape[1])[1:2]*.5]); bb=np.r_[b*30,np.zeros(3*len(vs)+1)]; w=np.ones(len(n))
    for _ in range(40): x=np.linalg.lstsq(np.vstack([X*w[:,None],A_]),np.r_[e0*w,bb],rcond=None)[0]; e=e0-X@x; w=1/np.maximum(1,np.abs(e)/.0015)
    return x,e,(a@x[:3]-b)
if __name__=='__main__':
    h,r,w,t=fit(O,N,S,1e-3)
    for which in (('102',),('101',),('101','102')):
        for phi in range(30,48,2):
            x,e,m=place(phi,h,which); Q=R.from_euler('y',phi,degrees=True); T=x[:3]; k=[0,2]; cc=np.linalg.solve((np.eye(3)-Q.as_matrix())[np.ix_(k,k)],T[k])+P0[k]; print(which,phi,'rms',round(1e3*np.sqrt((e**2).mean()),2),'width miss mm',(1e3*m).round(1),'T',(1e3*T).round(0),'pivot',cc.round(3),'photo shifts',(1e3*x[3:]).round(0).tolist())
