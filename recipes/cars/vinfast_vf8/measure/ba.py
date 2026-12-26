import os
for _k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS"): os.environ[_k]="1"
"""Cameras and marks together: photos.solve with a lens axis that may lie off the middle of a cropped picture, drawings without perspective
(taken as seen from 600 m) among the views, and published sizes. Run: ba.py marks.json cameras.json [old cameras.json]"""
import json,sys,os
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import csr_matrix
from scipy.optimize._numdiff import group_columns
from scipy.spatial.transform import Rotation
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'tools'))
from vehicles.photos import Camera,_calm
SIZE=dict(g1=(1920,1080),g2=(1920,1080),g3=(1920,1080),g5=(1920,1080),g7=(1920,1080),n1=(1920,1283),n2=(1920,1284),n3=(1920,1132),n4=(1920,1081),ofq=(2259,1226),os=(1240,506),of=(679,558),cs=(1491,565),ct=(2021,1134))
SIZE['or']=(590,506)
FOC=dict(n1=3262,n2=4044,n3=3950,n4=4100,ofq=4000,os=2600,of=2300,cs=301.7*600,ct=394*600); FOC['or']=2300
LOOSE=dict(n1=.3,n2=.3,n3=.3,n4=.3,cs=.02,ct=.02)
CROPPED={'os','or','of','ofq','cs','ct','n1','n2','n3','n4'}
START=dict(g1=((.1,1.5,4.8),(0,.8,0)),g2=((5,1.5,.7),(0,.8,.2)),g3=((3.2,1.6,-4.2),(.4,.8,0)),g5=((.1,1.6,-4.6),(0,.8,0)),g7=((2,1.6,4.6),(.4,.8,0)),n1=((2.3,1.7,-6),(.2,.8,0)),n2=((3.0,1.7,7),(.4,.8,0)),n3=((4.5,1.7,-7),(.3,.8,0)),n4=((4.5,1.7,7.3),(.3,.8,0)),ofq=((-4,1.3,-7),(-.2,.8,0)),os=((-10,1,0),(0,.8,0)),of=((0,1.2,-8),(0,.8,0)),cs=((-600,.9,0),(0,.9,0)))
START['or']=((0,1.2,8),(0,.8,0))
for g in 'g1 g2 g3 g5 g7'.split(): FOC[g]=1560; LOOSE[g]=.25
SAME=[('g1','g2','g3','g5','g7')]
LEN=[('wf_l','wr_l',2.950),('wf_r','wr_r',2.950)]
for a,w,h in (('pf',.520,.110),('pr',.520,.110),('qf',.330,.165),('qr',.330,.165)): LEN+=[(a+'1',a+'2',w),(a+'4',a+'3',w),(a+'1',a+'4',h),(a+'2',a+'3',h)]
class Cam(Camera):
    def __init__(s,c,size,mid=(0,0)): super().__init__(c,size); s.mid=np.array(mid,float)
    def project(s,p): q,z=super().project(p); return q+s.mid,z
    def sight(s,p): return super().sight(np.atleast_2d(p)-s.mid)
    def save(s): return dict(c=s.c.tolist(),size=s.size,mid=s.mid.tolist())
def load(path): return {k:Cam(r['c'],r['size'],r.get('mid',(0,0))) for k,r in json.load(open(path)).items()}
def begin(v):
    if v=='ct':
        R=np.array([[0,0,1],[-1,0,0],[0,-1,0.]]); return np.r_[Rotation.from_matrix(R).as_rotvec(),0,600,0,np.log(FOC[v]),0,0]
    return Camera.rough(*START[v],FOC[v],SIZE[v]).c
def solve(marks,old=None,sigma=2.0,even=.004):
    names=list(marks); at={n:i for i,n in enumerate(names)}
    order=[v for v in SIZE if sum(v in m['seen'] for m in marks.values())>=5]
    X0=np.array([m['at'] for m in marks.values()],float)
    seen={v:[(at[n],m['seen'][v]) for n,m in marks.items() if v in m['seen']] for v in order}
    idx={v:np.array([i for i,_ in s]) for v,s in seen.items()}; px={v:np.array([p for _,p in s],float) for v,s in seen.items()}
    C0=np.array([np.r_[old[v].c,old[v].mid/1000] if old and v in old else np.r_[begin(v),0,0] for v in order]); nc=len(order)
    pairs=[(at[n],at[n[:-1]+'r']) for n in names if n.endswith('_l') and n[:-1]+'r' in at]
    mid=[at[n] for n in ('vf','vb','fin','sp') if n in at]
    lens_=[(at[a],at[b],d) for a,b,d in LEN if a in at and b in at]
    unit={v:(SIZE[v][0]/1500*sigma if v[0] in 'gn' or v=='ofq' else 1.0) for v in order}
    soft=[1.0]; P0=[None]
    def res(p):
        X=p[11*nc:].reshape(-1,3); r=[]
        for v,c in zip(order,p[:11*nc].reshape(-1,11)):
            cam=Cam(c[:9],SIZE[v],c[9:]*1000); q,z=cam.project(X[idx[v]]); r.append(_calm((q-px[v])/unit[v]/soft[0]).ravel()*soft[0]**.5); r.append(np.minimum(z-.05,0)*100)
            r.append([(c[6]-np.log(FOC[v]))/LOOSE.get(v,.4)]); k=(.05,.02) if v[0]=='g' else (.01,.004)
            r.append([c[7]/k[0],c[8]/k[1]]); r.append(c[9:]/(.4 if v in CROPPED else .012))
            r.append((c[3:6]-P0[0][order.index(v)])/([.3,.1,.3] if v=='ct' else [.1,.03,.03] if v=='cs' else 3))
        for g in SAME:
            k=[order.index(v) for v in g if v in order]
            A=p[:11*nc].reshape(-1,11)[k][:,[6,7,8]]; r.append(((A-A.mean(0))/[.006,.01,.01]).ravel())
        for a,b in pairs: r.append((X[a]*[-1,1,1]-X[b])/even)
        for a in mid: r.append([X[a,0]/.003])
        for a,b,d in lens_: r.append([(np.linalg.norm(X[a]-X[b])-d)/(.002 if d>2 else .004)])
        for n in('wf_l','wr_l'): r.append([(X[at[n],1]-.357)/.015,(abs(X[at[n],2])-1.475)/.001])
        r.append(((X-X0)/.5).ravel())
        return np.concatenate([np.ravel(q) for q in r])
    p=np.r_[C0.ravel(),X0.ravel()]; n=11*nc
    if not old:
        for i,v in enumerate(order):   # each camera by itself on the rough places first
            g=lambda c,i=i,v=v: (lambda q: np.r_[_calm((q[0]-px[v])/unit[v]/6).ravel(),np.minimum(q[1]-.05,0)*100,[(c[6]-np.log(FOC[v]))/LOOSE.get(v,.4)],(c[3:6]-C0[i][3:6])/3,c[9:]/(.1 if v in CROPPED else .012)])(Cam(np.r_[c[:7],0,0],SIZE[v],c[9:]*1000).project(X0[idx[v]]))
            p[11*i:11*i+11]=least_squares(g,C0[i],x_scale=np.r_[[.1]*3,[1]*3,.1,1,1,.05,.05],max_nfev=200).x
            p[11*i+7:11*i+9]=0; c=p[11*i:11*i+11]; q,z=Cam(np.r_[c[:7],0,0],SIZE[v],c[9:]*1000).project(X0[idx[v]]); print('start',v,c[3:6].round(2),round(float(np.exp(c[6]))),'median px',np.median(np.linalg.norm(q-px[v],axis=1)).round(1))
    P0[0]=p[:n].reshape(-1,11)[:,3:6].copy(); P0[0][order.index('cs')]=(-600,.9,0); P0[0][order.index('ct')]=(0,600,0)
    base=res(p); m=len(base); hit=np.zeros((m,len(p)),bool)
    for j in range(len(p)):
        q=p.copy(); q[j]+=1e-4; hit[:,j]=res(q)!=base
    zrow=np.zeros(m,bool)
    o=np.argsort(-np.abs(base))[:12]; print('at the start',base@base,[(int(i),round(float(base[i]),1),[names[(j-n)//3] if j>=n else order[j//11]+str(j%11) for j in np.nonzero(hit[i])[0][-4:]]) for i in o])
    groups=group_columns(csr_matrix(hit),0); cols=[np.nonzero(groups==k)[0] for k in range(groups.max()+1)]
    def jac(p):
        f=res(p); J=np.zeros((m,len(p)))
        for g in cols:
            q=p.copy(); q[g]+=1e-7; d=(res(q)-f)/1e-7; J[:,g]=d[:,None]*hit[:,g]
        return J
    scale=np.r_[np.tile([.05,.05,.05,.5,.5,.5,.05,.02,.01,.03,.03],nc),np.full(3*len(names),.1)]
    for k in ((1,) if old else (10,4,2,1,1)):
        soft[0]=k; mu=1e-2; f=res(p); c0=f@f
        for turn in range(60):   # Levenberg and Marquardt, by the normal equations: the sheet of unknowns is small
            J=jac(p)*scale; H=J.T@J; g=J.T@f; done=False
            for _ in range(8):
                d=np.linalg.solve(H+mu*np.diag(np.diag(H)+1e-3),-g); q=p+d*scale; fq=res(q); cq=fq@fq
                if cq<c0: done=c0-cq<1e-5*c0; p,f,c0=q,fq,cq; mu=max(mu/5,1e-9); break
                mu*=6
            else: done=True
            if done: break
        o=np.argsort(-np.abs(f))[:6]; print([(int(i),round(float(f[i]),1),[names[(j-n)//3] if j>=n else order[j//11]+str(j%11) for j in np.nonzero(hit[i])[0][-4:]]) for i in o])
        print('soft',k,'cost',round(c0,1),'turns',turn,flush=True)
    X=p[n:].reshape(-1,3); K={v:Cam(c[:9],SIZE[v],c[9:]*1000) for v,c in zip(order,p[:n].reshape(-1,11))}; miss={}
    for v in order:
        q,z=K[v].project(X[idx[v]]); e=np.linalg.norm(q-px[v],axis=1); mm=e/K[v].focal*z*1000
        miss[v]={names[i]:(round(float(d),1),round(float(m))) for i,d,m in zip(idx[v],e,mm)}
    return K,dict(zip(names,X)),miss
if __name__=='__main__':
    marks=json.load(open(sys.argv[1])); old=load(sys.argv[3]) if len(sys.argv)>3 else None
    K,X,miss=solve(marks,old)
    for v,m in miss.items():
        s=sorted(m.items(),key=lambda a:-a[1][1]); a=np.array([q[1] for q in m.values()]); print(v,'at',K[v].place.round(2),'f',round(K[v].focal),'k',K[v].c[7:9].round(3),'mid',K[v].mid.round(),'median mm',np.median(a),'worst (px,mm)',s[:7])
    for n,x in X.items():
        if not n.endswith('_l') or n[:-1]+'r' not in X: print(n,x.round(3).tolist(),end='; ')
    json.dump({k:c.save() for k,c in K.items()},open(sys.argv[2],'w')); json.dump({n:x.tolist() for n,x in X.items()},open(sys.argv[2].replace('cameras','points'),'w'))
