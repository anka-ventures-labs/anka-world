"""strip.npz -> corner.json: the car's measured lines again, with the bonnet gap, the crease beside it, the pillar's foot and the window corner as nine photos show them."""
import os; os.environ['NOCORNER']='1'
from sheets import *
np.set_printoptions(suppress=True,linewidth=200)
def smooth3(P,k=3):
    P=resample(P,200); q=np.stack([gaussian_filter1d(P[:,i],k,mode='nearest') for i in range(3)],1); w=np.clip(np.minimum(np.arange(200),np.arange(200)[::-1])/10,0,1)[:,None]; return P*(1-w)+q*w

z8=np.load('strip.npz'); K,C,G,F,U,W,D,BC0=[z8[k] for k in('K','C','G','F','U','W','D','bonnet')]
i=lambda P,z:np.stack([np.interp(z,P[np.argsort(P[:,2]),2],P[np.argsort(P[:,2]),j]) for j in range(3)],-1); h=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
N=lambda P:resample(np.asarray(P),120).tolist(); O={}
d,j=cKDTree(C).query(F); a=d.argmin(); X0=F[a]; print('wing gap meets crease at',X0.round(4))
z=np.r_[np.linspace(K[0,2],-1.1,260)]; off=i(C,np.maximum(z,-1.97))-i(K,np.maximum(z,-1.97)); off[:,2]=0; E=i(K,z)+off*h((z+2.0)/.22)[:,None]; c=C[(C[:,2]>-1.1)&(C[:,2]<X0[2]-.004)]; E=np.vstack([E,c,X0]); O['hood_seam']=N(E)
O['foot']=N(np.vstack([F[a:-1],W])); O['bonnet_gap']=N(np.vstack([K[K[:,2]<BC0[2]-.002],BC0])); O['pillar_gap']=N(F[:a+1]); O['crease']=N(C); O['glass_edge']=N(G)
cc=T['cowl_c']; cc=cc if cc[0,0]<cc[-1,0] else cc[::-1]; c2=cc[cc[:,0]>BC0[0]+.012]; O['cowl_h']=N(np.vstack([BC0,c2])); O['cowl_c']=N(np.vstack([X0,BC0,c2])); print('cowl line beside the corner',c2[0].round(4),BC0.round(4))
w=T['ws_side']; w=w[np.argsort(w[:,2])]; g=G[G[:,2]<-.18]; of=g[-1]-i(w,g[-1,2]); t=w[w[:,2]>-.17]; t=t+of*(1-h((t[:,2]+.18)/.35))[:,None]; O['ws_side']=N(np.vstack([g,t])); print('glass edge joins the old line within mm',(of*1000).round(1))
u=T['dlo_up']; r=u[0,2]>u[-1,2]; u=u[np.argsort(u[:,2])]; g=U[(U[:,2]<-.64)&(U[:,2]>W[2]+.003)]; t=u[u[:,2]>-.62]; print('window line joins within mm',((g[-1]-i(u,g[-1,2]))*1000).round(1)); t=t+(g[-1]-i(u,g[-1,2]))*(1-h((t[:,2]+.63)/.25))[:,None]; Q=smooth3(np.vstack([W,g,t]),2); Q[0]=W; O['dlo_up']=N(Q[::-1] if r else Q)
l=T['dlo_low']; o0=W-i(l,W[2]); L=l[l[:,2]>W[2]+.003]; L=L+o0*(1-h((L[:,2]-W[2])/.42))[:,None]; O['dlo_low']=N(np.vstack([W,L])); print('low',np.array(O['dlo_low'])[:40:8].round(3).tolist())
da=T['door_a']; y=da[:,1]; k=D[40:]; k=k[np.argsort(-k[:,1])]; s=np.r_[W[None]-[0,.005,0],k[(k[:,1]<1.05)&(k[:,1]>.985)],da[y<.955]]; s=smooth3(s,2); O['door_a']=N(s); print('door',np.array(O['door_a'])[:30:4].round(3).tolist())
json.dump(O,open('corner.json','w')) if 'json' in globals() else __import__('json').dump(O,open('corner.json','w'))
