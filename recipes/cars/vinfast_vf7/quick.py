"""A quick drawing of body.pkl through the photographs' cameras, without the engine: quick.py OUT key|+round ... Overcast street around it."""
import sys,ctypes,pickle,json,cv2,numpy as np
from ba import load
from crop import photo
from vehicles import look
from vehicles.photos import Camera
R_=ctypes.CDLL('./ras.so').ras
FIN=dict(piano=((.006,.006,.007),0,.0,1),paint=((.105,.115,.13),.55,.30,1),black=((.006,.006,.007),0,.0,1),trim=((.012,.012,.013),0,.6,.35),aero=((.010,.010,.011),0,.4,.5),rubber=((.017,.016,.016),0,.8,.2),alloy=((.55,.55,.53),1,.35,0),chrome=((.62,.63,.65),1,.05,0),rim=((.1,.1,.11),1,.4,0),metal=((.3,.3,.3),1,.4,0),caliper=((.05,.05,.05),0,.5,.4),mirror=((.9,.9,.9),1,0,0),drl=((.62,.64,.68),0,.2,1),beam=((.35,.37,.4),0,.1,1),tail=((.22,.01,.008),0,.1,1),brake=((.22,.01,.008),0,.1,1),reflector=((.2,.01,.008),0,.1,1),reverse=((.55,.56,.58),0,.2,1))
FIN["liner"] = ((.015,.016,.018), 0., .85, .08)
for k in('turn-fl','turn-fr','turn-rl','turn-rr'): FIN[k]=((.5,.5,.52),0,.2,1)
GL=dict(windscreen=.75,rearscreen=.24,roof=.05,tint=.24,lens=.9,smoke=.45); GL['pane-l']=GL['pane-r']=.69
def env(R,rough):
    y=R[...,1]; a=np.arctan2(R[...,0],-R[...,2]); s=lambda x,c,w:1/(1+np.exp(-(x-c)/w)); w=.02+rough*.5
    top=.30+.16*np.sin(a*3+1)+.08*np.sin(a*7); sky=1.15*s(y,top,w); bld=.20+.07*np.sin(a*5+2)
    v=np.where(y>0,1,0); g=.17; up=s(y,0,.01+rough*.3); L=g*(1-up)+up*(bld*(1-s(y,top,w))+sky); return L[...,None]*np.array([.96,1.,1.06])
def ras(P,cam,W,H,k):
    V=np.vstack([m[0] for _,m in P]); N=np.vstack([m[1] for _,m in P]); o=np.cumsum([0]+[len(m[0]) for _,m in P]); F=np.vstack([m[2]+a for (_,m),a in zip(P,o)]).astype(np.int32); fid=np.concatenate([np.full(len(m[2]),i) for i,(_,m) in enumerate(P)])
    q,z=cam.project(V); q=np.ascontiguousarray(q*k,dtype=np.float64); z=np.ascontiguousarray(z,dtype=np.float64); F=np.ascontiguousarray(F)
    zb=np.zeros(W*H,np.float32); idx=np.full(W*H,-1,np.int32); bu=np.zeros(W*H,np.float32); bv=np.zeros(W*H,np.float32); p=lambda a:a.ctypes.data_as(ctypes.c_void_p)
    R_(p(q),p(z),p(F),len(F),W,H,p(zb),p(idx),p(bu),p(bv)); m=idx>=0; f=F[idx[m]]; b=np.c_[1-bu[m]-bv[m],bu[m],bv[m]][:,:,None]; X=(V[f]*b).sum(1); n=(N[f]*b).sum(1); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; w=cam.place-X; w/=np.linalg.norm(w,axis=1)[:,None]; c=(w*n).sum(1); n=np.where(c[:,None]<0,-n,n); c=np.abs(c); return m,zb,fid[idx[m]],n,w,c
def draw(H,cam,wide=1100,ss=2):
    W0,H0=cam.size; k=wide*ss/W0; W,Hh=int(W0*k),int(H0*k); it=[(f,m) for (p,f),L in H.items() for m in L if len(m[2])]
    op=[a for a in it if a[0] not in GL]; gl=[a for a in it if a[0] in GL]
    im=np.full((W*Hh,3),.5); im[W*Hh//2:]=.35
    m,z0,fi,n,w,c=ras(op,cam,W,Hh,k); R=2*c[:,None]*n-w; col=np.array([FIN[f][0] for f,_ in op])[fi]; met=np.array([FIN[f][1] for f,_ in op])[fi]; ro=np.array([FIN[f][2] for f,_ in op])[fi]; ct=np.array([FIN[f][3] for f,_ in op])[fi]
    fr=(1-c)**5; dif=(.42+.45*n[:,1:2]); spec=env(R,ro[:,None][:,0]*1.); F0=col*met[:,None] if met.max()<2 else col; out=col*(1-met[:,None])*dif*1.3+(F0+(1-F0)*fr[:,None]*.5*met[:,None])*spec+ct[:,None]*(.04+.96*fr[:,None])*env(R,0*ro); im[m]=out
    if gl:
        m2,z1,fi,n,w,c=ras(gl,cam,W,Hh,k); near=z1[m2]>z0[m2]; R=2*c[:,None]*n-w; ps=np.array([GL[f] for f,_ in gl])[fi]; fr=.04+.96*(1-c)**5; g=im[m2]*ps[:,None]*(1-fr[:,None])+fr[:,None]*env(R,0*ps); t=im[m2]; t[near]=g[near]; im[m2]=t
    im=im.reshape(Hh,W,3); im=cv2.resize(im,(W//ss,Hh//ss),interpolation=cv2.INTER_AREA); im=np.clip(im*1.15,0,None); im=im/(1+im*.25)*1.1; return (np.clip(im,0,1)**(1/2.2)*255)[...,::-1].astype(np.uint8)
if __name__=='__main__':
    H=pickle.load(open('body.pkl','rb')); K=load('cam0.json'); rows=[]; out=sys.argv[1]; a=[q for q in sys.argv[2:] if '=' not in q]; o=dict(q.split('=') for q in sys.argv[2:] if '=' in q)
    if 'pigment' in o: FIN['paint']=(tuple(float(x) for x in o['pigment'].split(',')),.4,.3,1)
    w=int(o.get('wide',900))
    for v in a:
        if v[0]=='+': at,to=look.ROUND[v[1:]]; rows.append(draw(H,Camera.rough(at,to,1500,(1280,720)),w)); continue
        if v[0]=='@': n,x0,y0,x1,y1=v[1:].split(','); x0,y0,x1,y1=map(float,(x0,y0,x1,y1)); K_=K[n]
        else: n=v; K_=K[n]; x0,y0,(x1,y1)=0,0,K_.size
        class Sub: 
            size=(x1-x0,y1-y0); place=K_.place
            project=staticmethod(lambda P:(lambda q,z:(q-[x0,y0],z))(*K_.project(P)))
        d=draw(H,Sub,w); p=cv2.resize(photo(n)[int(y0):int(y1),int(x0):int(x1)],(d.shape[1],d.shape[0]),interpolation=cv2.INTER_AREA); rows.append(np.hstack([p,d]))
    W=max(r.shape[1] for r in rows); cv2.imwrite(out,np.vstack([np.hstack([r,np.zeros((r.shape[0],W-r.shape[1],3),np.uint8)]) for r in rows]),[1,88])
