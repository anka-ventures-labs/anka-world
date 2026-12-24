"""Eyeballs behind the captured lids: 12 mm balls, gaze through the captured irises, iris read from the scan."""
import sys
from bake import *; from scipy.optimize import least_squares
KEY=sys.argv[1]; mk=settings(KEY); R=ROOT+KEY+'/'; S=Source(KEY,mk); W=dict(np.load(R+'wrap.npz',allow_pickle=True)); X=W['X']; E=np.load('data/mhr_eyes.npz'); fine=np.load(R+'fine.npz')['scan']
RAD=.0121; out={}; pol=[]
for s,i in (('r',468),('l',473)):
    L=X[E['loop_'+s]]; ir=np.nanmean(fine[i:i+5],0); c0=L.mean(0)-[0,0,.009]
    f=lambda c: np.r_[(lambda e:np.where(e<0,e*5,e))(np.linalg.norm(L-c,axis=1)-RAD-.0002),.25*(c[0]-ir[0]),.25*(c[1]-ir[1])]
    c=least_squares(f,c0,loss='soft_l1',f_scale=.0004).x; e=np.linalg.norm(L-c,axis=1)-RAD; g=ir-c; g[2]=max(g[2],.008); g/=np.linalg.norm(g); r=np.nanmean(np.linalg.norm(fine[i+1:i+5]-fine[i],axis=1))
    print(s,'centre',c.round(4),'lid to ball mm',(e*1000).round(1).min(),(e*1000).round(1).max(),'gaze deg',np.degrees(np.arcsin(g[:2])).round(1),'iris mm',(r*1000).round(2)); out['c_'+s]=c; out['g_'+s]=g
    # polar picture of the iris, seen along the gaze from the scan's front
    a=np.linspace(0,2*np.pi,720,endpoint=False); rr=np.linspace(0,.0095,240); x=np.array([1,0,0])-g*g[0]; x/=np.linalg.norm(x); y=np.cross(g,x); Q=ir+(rr[:,None,None]*(np.cos(a)[None,:,None]*x+np.sin(a)[None,:,None]*y)); q=Q.reshape(-1,3)
    nz=(S.n[S.f].mean(1)[:,2]>.2)&(np.abs(S.v[S.f[:,0]]-ir)<.02).all(1); d,fi,w=S.at(q,nz); pol.append(S.color(fi,w).reshape(240,720,3))
Image.fromarray(np.vstack(pol).astype(np.uint8)).save('o1.png')
# iris: the unlit, unglazed sectors of both eyes, by radius; fibres from noise that follows the radius
half=np.concatenate([p[:,(a>np.radians(200))&(a<np.radians(340))] for p in pol],1); mid=np.median(half,1); lum=mid@[.3,.59,.11]; pr=np.linspace(0,.0095,240); lim=pr[np.argmax(np.gradient(cv2.GaussianBlur(lum[None].astype(np.float32),(0,0),4)[0])*(pr>.004)*(pr<.0078))]; print('limbus mm',lim*1000,'profile',mid[::24].round().tolist())
import iris as drawn; ext=.0135; Image.fromarray(drawn.picture(mk.get('iris',[80,51,34]))).save(R+'out/eye_albedo.png')
# one ball: rings about the gaze, front to 100 degrees, planar picture coordinates; the cornea stands 0.6 mm proud
def ball(c,g,sx):
    x=np.array([1,0,0])-g*g[0]; x/=np.linalg.norm(x); y=np.cross(g,x); th=np.radians(np.r_[0,np.linspace(4,30,8),np.linspace(35,100,10)]); n=40; V=[c+g*(RAD+.0006)];U=[[.5,.5]];Nn=[g]
    for t_ in th[1:]:
        for j in range(n):
            p=2*np.pi*j/n; d=g*np.cos(t_)+np.sin(t_)*(np.cos(p)*x+np.sin(p)*y); bump=.0006*np.clip(1-(t_/np.radians(31))**2,0,1); V.append(c+d*(RAD+bump)); rad=RAD*np.sin(min(t_,np.pi/2)) if t_<=np.pi/2 else RAD*(1+(t_-np.pi/2)*.3); U.append([.5+rad*np.cos(p)/ext/2,.5+rad*np.sin(p)/ext/2]); Nn.append(d)
    F=[[0,1+j,1+(j+1)%n] for j in range(n)]
    for i in range(len(th)-2):
        for j in range(n): a=1+i*n+j; b=1+i*n+(j+1)%n; F+=[[a,a+n,b],[b,a+n,b+n]]
    return np.array(V),np.array(F),np.array(U),np.array(Nn)
g=out['g_r']+out['g_l']; g/=np.linalg.norm(g); print('gaze used',np.degrees(np.arcsin(g[:2])).round(1)); out['g_r']=out['g_l']=g
for s in 'rl': V,Fc,U,Nn=ball(out['c_'+s],out['g_'+s],1); out.update({'V_'+s:V,'F_'+s:Fc,'uv_'+s:U,'N_'+s:Nn})
np.savez(R+'eyes.npz',**out)
