"""Lines in space from their traces: a depth for each point of one trace, so that the point falls on the trace of the same line in the other photographs.
Points whose sight line runs along the line get their depth from their neighbours."""
import json,sys,numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import RBFInterpolator
from trace import K,Lines,resamp
X=json.load(open('cam0_pts.json'))
RIGHT=lambda v:v.endswith("'") or v in('blue','red','green')
M=np.array([-1,1,1.])
def cam(v): return K[v.rstrip("'")]
def proj(v,P): return cam(v).project(P*M if RIGHT(v) else P)[0]
def rays(v,p):
    c=cam(v); o,d=c.place.copy(),c.sight(np.asarray(p,float))
    return (o*M,d*M) if RIGHT(v) else (o,d)
def depth0(v,p):
    c=cam(v); Q=[];D=[]
    for n,x in X.items():
        if n.endswith('_r'): continue
        x=np.array(x); q=proj(v,x[None])[0]; o=rays(v,[q])[0]; Q.append(q); D.append(np.linalg.norm(x-o))
        
    f=RBFInterpolator(np.array(Q)/1000,np.array(D),kernel='linear',neighbors=8,smoothing=.02); return f(np.asarray(p)/1000)
ROUGH=dict(stripT=[(-.12,.79,-2.235),(-.174,.794,-2.224),(-.555,.817,-2.075),(-.816,.854,-1.847)],stripB=[(-.06,.64,-2.235),(-.17,.755,-2.255),(-.6,.788,-2.08),(-.86,.85,-1.80)],wsT=[(0,1.53,-.46),(-.3,1.525,-.43),(-.6,1.488,-.34)],wsB=[(0,1.092,-1.28),(-.36,1.084,-1.22),(-.745,1.10,-1.09)],doorR=[(-.74,1.205,1.26),(-.86,1.08,1.42),(-.90,.95,1.40),(-.92,.88,1.36)],stripRT=[(-.836,1.055,1.80),(-.79,1.062,1.99),(-.72,1.068,2.09),(-.617,1.072,2.149)],stripRB=[(-.84,1.02,1.85),(-.78,1.0,1.98),(-.70,1.0,2.08),(-.615,1.0,2.13)],
 stripRC=[(-.60,1.030,2.17),(-.3,1.035,2.25),(-.226,1.030,2.262),(-.10,.94,2.262),(-.04,.915,2.257),(.03,.915,2.257)],clamp=[(-.78,.98,2.03),(-.70,.9,2.07),(-.72,.78,2.07),(-.79,.62,2.05)],rglass=[(-.60,1.187,1.94),(-.5,1.165,2.02),(-.4,1.155,2.06),(0,1.145,2.11),(.5,1.165,2.02)],
 seamR=[(-.86,1.04,1.76),(-.90,.97,1.70),(-.92,.87,1.62)],bumpG=[(-.93,.485,1.88),(-.87,.475,2.0),(-.70,.46,2.13),(-.5,.45,2.2),(0,.44,2.27)],bumpB=[(-.7,.28,2.1),(-.35,.26,2.2),(0,.25,2.22)],seamF=[(-.857,.857,-1.76),(-.875,.84,-1.72),(-.89,.80,-1.68)],archF=[(-.93,.75,-1.2),(-.92,.82,-1.45),(-.90,.7,-1.75),(-.87,.4,-1.93)],panelB=[(-.55,.7,2.15),(-.45,.66,2.2),(0,.65,2.24),(.4,.655,2.2)],chrT=[(-.75,.585,2.08),(-.5,.56,2.19),(0,.56,2.25)],
 refl=[(-.72,.42,2.08),(-.48,.43,2.17),(-.6,.41,2.14),(-.72,.42,2.08)],sillB=[(-.86,.2,-1.0),(-.85,.2,0),(-.86,.2,1.0)],apil=[(-.80,1.10,-.86),(-.64,1.48,-.22)],rgS=[(-.55,1.40,1.80),(-.60,1.19,1.93)],winRc=[(-.68,1.42,1.0),(-.74,1.21,1.1)],chinB=[(0,.25,-2.265),(-.3,.255,-2.235),(-.65,.262,-2.10)])
FIRST=dict(stripT='far',stripB='far',lampO='far',intake='far',hook='far',chinT='g5',wsS='g5',wsT='far',wsB='far',chinB='far',doorR='rear',archF='g5',seamF='g5',hatchS='g8',bumpG='g8',rail='g7',apil='g5')
def start(v,p,name):
    q=resamp(np.array(ROUGH[name],float),.01); o=rays(v,[p[0]])[0]; z=proj(v,q); D=np.linalg.norm(q-o,axis=1); d=np.linalg.norm(z[None]-np.asarray(p)[:,None],axis=2); w=np.exp(-(d-d.min(1)[:,None])/40); return (w*D).sum(1)/w.sum(1)
def solve(tr,first=None,n=36,stiff=1.0,name=None):
    views=list(tr); L={v:np.linalg.norm(np.diff(np.array(p),axis=0),axis=1).sum() for v,p in tr.items()}
    if first is None: first=max((v for v in views if not v.startswith('rear')),key=L.get,default=views[0])
    p=resamp(tr[first],1); p=p[np.linspace(0,len(p)-1,n).astype(int)]
    o,d=rays(first,p); t0=depth0(first,p) if name not in ROUGH else start(first,p,name)
    others={v:np.array(q,float) for v,q in tr.items() if v!=first}
    step=np.linalg.norm(np.gradient(p,axis=0),axis=1).mean()
    def miss(v,P):
        q=others[v]; c=proj(v,P); a=q[:-1]; e=np.diff(q,axis=0); w=c[:,None]-a; k=(w*e).sum(2)/((e*e).sum(1)+1e-9); kk=np.clip(k,0,1); r=w-e*kk[...,None]; f=(r**2).sum(2); i=f.argmin(1); r=r[np.arange(n),i]
        nr=np.c_[e[i][:,1],-e[i][:,0]]; nr/=np.linalg.norm(nr,axis=1)[:,None]; s=(w[np.arange(n),i]*nr).sum(1)
        out=((i==0)&(k[np.arange(n),i]<0))|((i==len(a)-1)&(k[np.arange(n),i]>1)); far=np.sqrt(f.min(1))
        s=np.where(out,0,s); return s*(3.0 if v.startswith('rear') else 1),out,far
    def res(t,lam):
        P=o+d*t[:,None]; r=[]
        for v in others:
            s,_,_=miss(v,P); r.append(np.sign(s)*np.sqrt(np.log1p(s**2/400)*400)/3)
        r.append(np.diff(t,2)*lam*3000); r.append((np.diff(t)/np.maximum(np.linalg.norm(np.diff(P,axis=0),axis=1),1e-4))*.15*lam**.5); r.append((t-t0)*(25 if name in ROUGH else 2))
        return np.concatenate(r)
    t=t0.copy()
    if others:
        # whole line first: one shift, then bends
        best=min((np.sum(res(t0+s,1.)**2),s) for s in np.linspace(-.25,.25,41)); t=t0+best[1]
        for lam in(3,1,.3*stiff): t=least_squares(res,t,args=(lam,),max_nfev=80).x
    P=o+d*t[:,None]; rep={v:(round(float(np.sqrt(np.mean(miss(v,P)[0][~miss(v,P)[1]]**2))),1) if (~miss(v,P)[1]).any() else None,int((~miss(v,P)[1]).sum())) for v in others}
    return P,first,rep
if __name__=='__main__':
    L=Lines(); out={}
    for n,q in L.items():
        
        P,f,r=solve(q['tr'],name=n,first=FIRST.get(n)); out[n]=P.round(4).tolist(); print(n,f,r,'|',P[0].round(3),P[len(P)//2].round(3),P[-1].round(3))
    json.dump(out,open('lines3.json','w'))
