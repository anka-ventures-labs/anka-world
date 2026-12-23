# Follow each body line through every photo that can see it. The line's 3D shape predicts where to look; the photo's own edge decides.
import numpy as np,json,sys
from PIL import Image
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter
from scipy.interpolate import BSpline
from scipy.spatial import cKDTree
from cams import proj,size
import curves as K
Image.MAX_IMAGE_PIXELS=None
J=json.load(open('joint.json')); CAM={v:np.array(c) for v,c in J['cams'].items()}; PT=J['points']
N=120
# outward direction (left side), what the photo shows there, and photos of the right shape (the two bumper versions differ)
U=lambda *a:np.array(a,float)/np.linalg.norm(a)
INFO=dict(dlo_up=(U(-1,.5,0),'edge'),dlo_low=(U(-1,.3,0),'edge'),rocker=(U(-1,.1,0),'edge'),arch_f=(U(-1,0,-.1),'edge'),arch_r=(U(-1,0,.1),'edge'),hood_seam=(U(-.4,1,-.4),'gap'),bar_top=(U(0,.5,-1),'gap'),bar_bot=(U(0,.1,-1),'edge'),
 lamp_top=(U(-.5,.7,-.7),'edge'),lamp_bot=(U(-.6,.1,-.8),'edge'),hatch_gap=(U(-.7,.6,.5),'gap'),tl_top=(U(-.2,.4,1),'edge'),tl_bot=(U(-.4,0,1),'edge'),panel_low=(U(0,0,1),'edge'),gate_bot=(U(-.2,0,1),'edge'),gate_side=(U(-.3,.1,1),'gap'),
 hg_side=(U(-.3,.8,.6),'gap'),hg_low=(U(0,.7,.7),'edge'),roof_seam=(U(0,1,.3),'gap'),door_a=(U(-1,.1,-.1),'gap'),door_b=(U(-1,.1,0),'gap'),door_c=(U(-1,.1,.1),'gap'),seam_f=(U(-.8,.4,-.4),'gap'),ws_side=(U(-.6,.6,-.5),'edge'),cowl_c=(U(0,.8,-.6),'edge'),roof_side=(U(-.5,1,0),'edge'),seam_q=(U(-.9,0,.4),'gap'),lamp_split=(U(-.8,.1,.6),'gap'),step=(U(0,0,1),'edge'),archf_in=(U(-1,0,-.1),'gap'),archr_in=(U(-1,0,.1),'gap'),sill=(U(-1,0,0),'edge'),shoulder=(U(-1,.2,0),'edge'),fas=(U(-.2,0,-1),'edge'),drl_top=(U(-.6,0,-.8),'edge'),drl_bot=(U(-.6,0,-.8),'edge'),strip_out=(U(-.7,0,-.7),'edge'),vent_low=(U(-.6,0,-.8),'edge'),vent_top=(U(-.6,0,-.8),'edge'),clad_d=(U(-.3,0,1),'edge'),flick=(U(-.6,0,.8),'edge'),fl_front=(U(-.8,0,.6),'edge'),clad_b=(U(-1,0,.3),'edge'))
ONLY=dict(fas=['102','103'],vent_low=['102','103'],vent_top=['102','103'],strip_out=['102','103'],drl_top=['102','103','044','055','056','057','058','059','060','061','062','045'],drl_bot=['102','103','044','055','056','057','058','059','060','061','062','045'],clad_d=['101','104'],flick=['101','104'],fl_front=['101','104'],clad_b=['101','104'],arch_f=['103','045','058','059','060','061','062'],roof_side=['104','042','046','047','048','049','050','051'],seam_f=['103','045','057','058','059','060','061','062'],shoulder=['103','104','045','062','061','060','050','051','048'],sill=['103','104','045','062','061','060','050','051','048','046'],bar_top=['103','044','055','056','057','058','059','102'],step=['104','101','042','046','047','048','049','050','051','053'],gate_bot=['104','101','042','046','047','048','049','050','051','053'])
IM={}; INFOM={}; OBS={}
def grey(v):
    if v not in IM:
        import os; f=f'../ref/full/{v}.jpg'; im=Image.open(f if os.path.exists(f) else f'../ref/big/{v}.jpg').convert('L'); im=im.resize((im.width//2,im.height//2),Image.BOX) if im.width>6000 else im; IM[v]=np.asarray(im,np.float32)
    return IM[v]
def sample(v,p):
    g=grey(v); s=g.shape[1]/size_(v)[0]; x=p[...,0]*s-.5; y=p[...,1]*s-.5; ok=(x>2)&(y>2)&(x<g.shape[1]-4)&(y<g.shape[0]-4); x=np.clip(x,1,g.shape[1]-3); y=np.clip(y,1,g.shape[0]-3); i=x.astype(int); j=y.astype(int); a=x-i; b=y-j
    return (g[j,i]*(1-a)+g[j,i+1]*a)*(1-b)+(g[j+1,i]*(1-a)+g[j+1,i+1]*a)*b,ok
SZ={}
def size_(v):
    if v not in SZ: SZ[v]=size(v)
    return SZ[v]
def project(v,X): return proj(np.tile(CAM[v],(len(X),1)),X)
def basis(k,n):
    t=np.r_[[0]*3,np.linspace(0,1,k-2),[1]*3]; return BSpline.design_matrix(np.clip(np.linspace(0,1,n),0,1-1e-9),t,3).toarray()
def viterbi(U,lam):  # U cost [n,m]
    n,m=U.shape; d=np.abs(np.arange(m)[:,None]-np.arange(m)[None]); T=lam*np.minimum(d,6)**1.; c=U[0].copy(); bk=np.zeros((n,m),int)
    for i in range(1,n): q=c[None]+T; bk[i]=q.argmin(1); c=q.min(1)+U[i]
    o=np.zeros(n,int); o[-1]=c.argmin()
    for i in range(n-1,0,-1): o[i-1]=bk[i,o[i]]
    return o
def look(v,P,kind,reach):   # P curve points on the side this view sees. returns pixel targets, weights
    p=project(v,P); T=np.gradient(p,axis=0); L=np.linalg.norm(T,axis=1)[:,None]+1e-9; n=np.stack([-T[:,1],T[:,0]],1)/L
    o=np.arange(-reach-6,reach+6.01,1.); pr,ok=sample(v,p[:,None]+n[:,None]*o[None,:,None]); pr=gaussian_filter(pr,(1.2,1.0))
    if kind=='edge': r=np.abs(pr[:,4:]-pr[:,:-4]); r=np.pad(r,((0,0),(2,2)))
    else: r=np.abs(pr[:,8:]+pr[:,:-8]-2*pr[:,4:-4])*.6; r=np.pad(r,((0,0),(4,4)))
    r=r[:,6:-6]; o=o[6:-6]; noise=np.median(r,axis=1)[:,None]+3; s=np.minimum(r/noise,8)/8
    k=viterbi(-s+.18*(o/reach)**2,.05); g=s[np.arange(len(k)),k]; amp=r[np.arange(len(k)),k]
    # sub-pixel peak
    a=np.clip(k,1,r.shape[1]-2); i=np.arange(len(k)); l,c,rr=r[i,a-1],r[i,a],r[i,a+1]; sub=np.where(np.abs(l-2*c+rr)>1e-3,.5*(l-rr)/(l-2*c+rr+1e-9),0); off=o[a]+np.clip(sub,-1,1)
    w=np.where((amp>10)&(g>.35)&ok[:,6:-6].all(1),g,0); return p+n*off[:,None],n,w
def fit(name,spec,P,views=None,rounds=((26,2),(14,2),(7,2)),stiff=4,report=False):
    nrm,kind=INFO[name]; stiff=.5 if name.startswith('door') else stiff; k=max(4,spec['k']+(2 if spec['k']>5 else 0)); M=basis(k,N); x=np.linalg.lstsq(M,P,rcond=None)[0]; stat={}; E0,E1=P[0].copy(),P[-1].copy(); PRI=P.copy()
    for reach,times in rounds:
        for _ in range(times):
            P=M@x; D=[]
            for v in (views or [w for w in ONLY.get(name,CAM) if w in CAM]):
                for sg in (-1,1):
                    q=P*[-sg,1,1] if sg==1 else P; nn=nrm*[-sg,1,1] if sg==1 else nrm; d=CAM[v][3:6]-q; ct=(d@nn)/np.linalg.norm(d,axis=1); vis=ct>.22
                    if vis.sum()<12: continue
                    t,n,w=look(v,q,kind,reach*size_(v)[0]/4000); w=w*vis*np.clip((ct-.2)*3,0,1); 
                    if (w>0).sum()<10: continue
                    D.append((v,sg,t,n,w*4000/size_(v)[0]))
            if not D: return P,{}
            x0=x.copy()
            pin=K.PIN.get(name,(1,1))
            def res(z,full=False):
                c=z.reshape(-1,3); P=M@c; out=[]
                for v,sg,t,n,w in D:
                    q=P*[-1,1,1] if sg==1 else P; out.append(((project(v,q)-t)*n).sum(1)*(1 if full else w/2.5))
                if full: return out
                return np.concatenate(out+[(np.diff(c,3,axis=0)*stiff*60).ravel() if len(c)>3 else [],((c-x0)*30).ravel(),((P-PRI)[::8]*8).ravel(),np.diff(c,2,axis=0).ravel()*10,(P[0]-E0)*(300 if pin[0] else 40),(P[-1]-E1)*(300 if pin[1] else 40)]+([np.r_[P[-1,0]*3000,(P[-1,1:]-P[-2,1:])*8000]] if spec['sym'] else []))
            x=least_squares(res,x.ravel(),loss='soft_l1',f_scale=1.,max_nfev=12).x.reshape(-1,3)
    e=res(x,True); 
    for (v,sg,t,n,w),r in zip(D,e): stat[(v,'LR'[sg==1])]=(round(float(np.median(np.abs(r[w>0]))*4000/size_(v)[0]),1),int((w>0).sum()))
    P=M@x; H=np.zeros((N,3,3)); 
    for v,sg,tt,n,w in D:
        q=P*[-1,1,1] if sg==1 else P; J=np.stack([((project(v,q+np.eye(3)[i]*1e-4)-project(v,q))/1e-4*n).sum(1) for i in range(3)],1)*([-1,1,1] if sg==1 else [1,1,1]); r=((project(v,q)-tt)*n).sum(1); ww=w/(1.8*size_(v)[0]/4000)/(1+(r/(4*size_(v)[0]/4000))**2)**.5; H+=(ww**2)[:,None,None]*J[:,:,None]*J[:,None,:]
    INFOM[name]=H/4.   # neighbouring samples and photos share errors
    OBS[name]=[(v,sg,tt,n,w) for v,sg,tt,n,w in D]
    return P,stat
if __name__=='__main__':
    from multiprocessing import Pool
    S=json.load(open('curves.json')); S['roof_side']=[[-.64,1.535,-.076],[-.645,1.56,.2],[-.62,1.55,.6],[-.585,1.52,1.0],[-.547,1.468,1.316]]; sel=sys.argv[1:] or list(K.C)
    def job(n):
        P=np.array(S[n]); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; P=np.stack([np.interp(np.linspace(0,u[-1],N),u,P[:,i]) for i in range(3)],1)
        return n,*fit(n,K.C[n],P)
    import multiprocessing as mp
    out={}
    if True:
        for n,P,s in map(job,sel):
            out[n]=P.round(5).tolist(); a=[b[0] for b in s.values()]; print(f'{n:10s} {len(s):2d} photos, median {np.median(a) if a else 0:.1f}px |',' '.join(f'{v}{q}:{r[0]}/{r[1]}' for (v,q),r in s.items()),'|',P[0].round(3),P[60].round(3),P[-1].round(3),flush=True)
    if sys.argv[1:]:
        old=json.load(open('tracked.json')); old.update(out); out=old; h=dict(np.load('info.npz')); h.update(INFOM); INFOM=h
    json.dump(out,open('tracked.json','w')); np.savez('info.npz',**INFOM)
