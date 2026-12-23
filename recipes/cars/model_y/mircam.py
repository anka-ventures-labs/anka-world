"""Photo 102 set again on the lines round the mirror, where its first camera was 13 mm out."""
from mirfit import *
C_=json.load(open('corner.json')); v='102'; c0=np.array(J['cams'][v]); X0=np.array([-.85,1.08,-.75])
def proj(c,X): Y=R.from_rotvec(c[:3]).apply(X-c[3:6]); u=Y[:,:2]/Y[:,2:]; return u*(1+c[9]*(u**2).sum(1))[:,None]*np.exp(c[6])+c[7:9]
g=proj(c0,X0[None])[0]; a=.3*np.exp(c0[6])/np.linalg.norm(c0[3:6]-X0); px=lambda q:(np.array(q,float)-[859,0])*1.1647*(2*a/1000)+g-[a,a*.75]
L={'glass_edge':[(918,320),(960,290),(1000,250),(1060,180),(1130,105),(1200,25)],'foot':[(960,337),(980,345),(1030,365),(1070,371)],'dlo_up':[(1172,330),(1200,280),(1250,200),(1300,125),(1345,60),(1380,8)],'door_a':[(1138,440),(1150,465),(1170,485),(1185,500),(1190,540),(1200,580),(1212,640)]}
def res(x):
    c=c0.copy(); c[:7]+=x*np.array([.01]*3+[.1]*3+[.05]); r=[]
    for n,q in L.items():
        P_=proj(c,np.array(C_[n]).reshape(-1,3)); q=px(q); s=P_[1:]-P_[:-1]; t=np.clip(((q[:,None]-P_[:-1])*s).sum(2)/np.maximum((s**2).sum(1),1e-9),0,1); d=q[:,None]-(P_[:-1]+t[...,None]*s); k=np.linalg.norm(d,axis=2).argmin(1); i=np.arange(len(q)); r.append((d[i,k]).ravel()*(.6/(2*a))*1e3)
    return np.concatenate(r)
sol=least_squares(lambda x:np.r_[res(x),x*np.r_[1.,1,1,3,3,3,1]],np.zeros(7),loss='soft_l1',f_scale=3); c=c0.copy(); c[:7]+=sol.x*np.array([.01]*3+[.1]*3+[.05])
if __name__=='__main__': print('mm before',np.abs(res(np.zeros(7))).max().round(1),'after',res(sol.x).round(0).astype(int).tolist()); print(c0[:7].round(3),c[:7].round(3))
J['cams']['102']=c.tolist(); mm=proj(c,X0[None])
