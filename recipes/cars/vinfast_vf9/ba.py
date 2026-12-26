"""Cameras and marks together; the car is its own mirror image. Writes cams.json and pts.json."""
import sys,json,numpy as np
from tools_path import MEASURED
from tools.vehicles.photos import Camera
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
import marks as K, crop
G={"b2":((-7,1.6,-1.2),(0,.8,-.1),27),"t5":((3.0,1.5,-6.0),(.2,.75,-.6),26),"a4":((-.35,1.9,-5.0),(.1,.75,0),16),"a2":((-.3,1.7,5.0),(0,.8,0),16),"a3":((-4.6,1.6,2.6),(-.3,.7,.4),16),"h3":((-4.4,1.7,4.6),(-.3,.8,.6),25),
"t2":((-2.4,1.7,-4.6),(0,.7,-.6),26),"cr":((2.8,1.6,-5.4),(.2,.7,-.6),29),"m2":((1.9,1.8,5.6),(.2,.8,.6),45),"h1":((1.9,1.7,6.0),(.3,.8,0),25),"b3":((-6,1.6,6.5),(0,.8,.5),27),"b1":((-6,1.6,-2.2),(0,.8,-.3),27),"b4":((-7.5,1.6,-1.5),(0,.8,.2),27),"m1":((2.6,1.7,-5.4),(.2,.8,-.6),45),"gf":((2,1.8,-5.4),(.1,.8,-.5),29),
"a1":((3.6,1.7,-4.4),(.2,.7,-.6),16),"g1":((-3,1.6,-5.4),(0,.8,-.3),22),"g2":((2.6,1.7,5.6),(.2,.8,.5),22),"do":((6,1.5,-4),(.2,.8,-.2),40),"k1":((4,1.6,-5.2),(0,.8,0),22),"h2":((-5,1.7,-4),(0,.8,0),24),"t7":((-4,1.8,6),(0,.8,0),28),"t8":((-2.5,2.6,7),(0,.8,0),30),"t4":((9,2.2,2),(0,.8,0),45),"sv":((3,1.6,-6),(0,.8,0),35)}
WIDE_FREE={"h1":.03,"h2":.03,"h3":.03,"cr":.03,"gf":.03,"a1":.6,"a2":.6,"a3":.6,"a4":.6,"m1":.5,"m2":.5,"do":.5,"t4":1,"t7":.5,"t8":.6}
def key(n): return (n[:-1],1 if n[-1]=='+' else -1) if n[-1] in '+-' else (n,0)
def run(views=None,drop=K.DROP,lens=K.LENS,verbose=True,init=None,weights={}):
    raw={v:q for v,q in K.RAW.items() if views is None or v in views}
    order=list(raw); names=sorted({key(n)[0] for q in raw.values() for n in q}); at={n:i for i,n in enumerate(names)}
    cen=np.array([K.R[n][0]==0 for n in names])
    size={v:crop.load(v).size for v in order}
    obs={v:[(at[key(n)[0]],key(n)[1],p,n) for n,p in raw[v].items() if (v,n) not in drop] for v in order}
    I={v:np.array([o[0] for o in q]) for v,q in obs.items()}; Sg={v:np.array([o[1] for o in q],float) for v,q in obs.items()}; Px={v:np.array([o[2] for o in q],float) for v,q in obs.items()}
    c0=[]
    for v in order:
        if init and v in init: c0.append(np.array(init[v]['c'])); continue
        a,t,f=G[v]; c0.append(Camera.rough(a,t,size[v][0]*f/36,size[v]).c)
    F0=np.array([np.log(size[v][0]*G[v][2]/36) for v in order]); 
    X0=np.array([K.R[n] for n in names],float)
    if init and '_pts' in init: X0=np.array([init['_pts'].get(n,K.R[n]) for n in names],float)
    n=9*len(order); s=[1.6*size[v][0]/1500 for v in order]
    def calm(r): return np.sign(r)*np.sqrt(np.log1p(r**2/6)*6)
    def res(p,only=None):
        X=p[n:].reshape(-1,3); r=[]
        for k,v in enumerate(order):
            c=Camera(p[9*k:9*k+9],size[v]); Q=X[I[v]].copy(); Q[:,0]*=np.where(Sg[v]==0,1,Sg[v])
            q,d=c.project(Q); r.append(calm((q-Px[v])/s[k]).ravel()); r.append(np.minimum(d-.05,0)*100)
            r.append([(p[9*k+6]-F0[k])/WIDE_FREE.get(v,.08),p[9*k+7]/.04,p[9*k+8]/.015])
        r.append(X[cen,0]/.002)
        g=lambda a:X[at[a]]
        if 'wf' in at and 'wr' in at:
            r+= [[(g('wr')[2]-g('wf')[2]-K.WB)/.001,(g('wr')[2]+g('wf')[2])/.001,(g('wf')[1]-.372)/.002,(g('wr')[1]-.372)/.002]]
        if 'wf' in at and 'wr' in at: r.append([(g('wr')[0]-g('wf')[0])/.012])
        for a,ax,val,sd in lens:
            if a in at: r.append([(g(a)[ax]-val)/sd])
        r.append(((X-np.array([K.R[q] for q in names]))/.6).ravel())
        return np.concatenate([np.ravel(q) for q in r])
    p=np.r_[np.concatenate(c0),X0.ravel()]
    from scipy.optimize._numdiff import approx_derivative,group_columns
    def jac(f):
        box=[]
        def J(x):
            if not box:
                rng=np.random.default_rng(1); b=f(x); 
                pat=(approx_derivative(f,x+rng.normal(0,1e-4,len(x)),method='2-point')!=0)
                import scipy.sparse as sp; pat=sp.csr_matrix(pat); box.append((pat,group_columns(pat)))
            return approx_derivative(f,x,method='2-point',sparsity=box[0]).toarray()
        return J
    if not init: g0=lambda c:res(np.r_[c,p[n:]]); p[:n]=least_squares(g0,p[:n],jac=jac(g0),x_scale='jac',max_nfev=80).x
    for _ in range(2): p=least_squares(res,p,jac=jac(res),x_scale='jac',max_nfev=80).x
    X=p[n:].reshape(-1,3); cams={v:Camera(p[9*k:9*k+9],size[v]) for k,v in enumerate(order)}
    miss={}
    for v in order:
        Q=X[I[v]].copy(); Q[:,0]*=np.where(Sg[v]==0,1,Sg[v]); e=(cams[v].project(Q)[0]-Px[v])/(size[v][0]/1500)
        miss[v]={o[3]:(round(float(a),1),round(float(b),1)) for o,(a,b) in zip(obs[v],e)}
        if verbose:
            h=np.hypot(*e.T); print(v,'med %.1f rms %.1f'%(np.median(h),np.sqrt((h**2).mean())),'f35 %.1f'%(cams[v].focal/size[v][0]*36),'at',cams[v].place.round(2),'k',p[9*order.index(v)+7:9*order.index(v)+9].round(3),{k:q for k,q in miss[v].items() if np.hypot(*q)>4})
    pts={m:X[i].round(4).tolist() for m,i in at.items()}
    return cams,pts,miss
if __name__=='__main__':
    cams,pts,miss=run(views=[v for v in K.RAW if v!="a4"])
    for k,v in pts.items(): print(k,v)
    json.dump({v:dict(c=c.c.tolist(),size=c.size,photo=v+'.jpg') for v,c in cams.items()},open(MEASURED/'cams.json','w'),indent=1); json.dump(pts,open(MEASURED/'pts.json','w'),indent=0); json.dump(miss,open(MEASURED/'miss.json','w'))
