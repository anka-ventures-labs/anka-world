"""Fit the MHR body under a clothed scan. Skin is matched, clothes only bound it."""
import sys; sys.path.insert(0,'lab')
from scan import *; import torch,time; from scipy.spatial import cKDTree; from mhr import MHR
KEY=sys.argv[1]; marks=json.load(open(f'lab/{KEY}.json'))
v,f,_,_=load(KEY,marks['stem']); n=normals(v,f); lab=np.load(ROOT+KEY+'/labels.npy'); v=v*100
rig=np.load('mhr/assets/rig.npz'); J=[str(x) for x in rig['joint_names']]; PN=[str(x) for x in rig['parameter_names']][:204]
m=MHR.from_files(folder='mhr/assets',device=torch.device('cpu'),lod=1); F=m.character_torch.mesh.faces.numpy()
W=m.character_torch.linear_blend_skinning; si,sw=W.skin_indices.numpy(),W.skin_weights.numpy()
dom=si[np.arange(len(si)),sw.argmax(1)]
part=np.array([('head' if 'head' in J[i] or 'eye' in J[i] or 'jaw' in J[i] or 'tongue' in J[i] or 'teeth' in J[i] else 'neck' if 'neck' in J[i] else 'hand' if any(k in J[i] for k in('wrist','pinky','ring','middle','index','thumb')) else 'arm' if 'arm' in J[i] else 'foot' if any(k in J[i] for k in('foot','talo','subt','transv','ball')) else 'leg' if 'leg' in J[i] else 'trunk') for i in dom])
T=lambda a:torch.tensor(np.asarray(a),dtype=torch.float32)
jid=[J.index(k) for k in marks['joints']]; jt=T([marks['joints'][k] for k in marks['joints']])*100
pose=torch.zeros(1,204,requires_grad=True); idc=torch.zeros(1,45,requires_grad=True); ex=torch.zeros(1,72,requires_grad=True)
isscale=np.array(['scale' in k or 'length' in k or 'width' in k for k in PN]); hand=np.array([any(q in k for q in('thumb','index','middle','ring','pinky')) for k in PN]); flex=np.array(['flexible' in k for k in PN])
pr=np.where(isscale,8.,.15); pr[flex]=20.; pr[hand&~isscale]=.6; pr[:6]=0; pr[[i for i,k in enumerate(PN) if 'uparm_r' in k or 'upleg_r' in k or 'elbow' in k or 'knee' in k]]=.02
pr=T(pr); par=[pose,idc]
def vn(p):
    a=p[F]; q=torch.cross(a[:,1]-a[:,0],a[:,2]-a[:,0],dim=1); o=torch.zeros_like(p)
    for i in range(3): o=o.index_add(0,torch.as_tensor(F[:,i]),q)
    return o/(o.norm(dim=1,keepdim=True)+1e-9)
rng=np.random.default_rng(1); y=v[:,1]
def pick(k,c): i=np.where(k)[0]; return rng.choice(i,min(c,len(i)),replace=False)
face=marks['face']; fc=(lab==0)&(y>face['low']*100)&(v[:,2]>face['back']*100)
sets=dict(face=pick(fc,5000),neck=pick((lab==0)&(y>marks['chest']*100)&~fc,2500),hand=pick((lab==0)&(y<marks['chest']*100),2500),cloth=pick((lab==2)|(lab==3),14000),shoe=pick(lab==4,2000))
legs=T(lab[sets['cloth']]==3); 
bodyv={k:np.where(np.isin(part,p))[0] for k,p in dict(face=['head'],neck=['neck','trunk'],hand=['hand'],cloth=['trunk','arm','leg','neck'],shoe=['foot']).items()}
fmask=None
def near(P,k):  # scan points -> model points of the same part
    return bodyv[k][cKDTree(P[bodyv[k]]).query(v[sets[k]])[1]]
MK=None
if os.path.exists(ROOT+KEY+'/marks.npz'):
    q=np.load(ROOT+KEY+'/marks.npz'); b0=np.load(ROOT+KEY+'/body.npz',allow_pickle=True)['P'].astype(float); mm=np.load(ROOT+KEY+'/mhr_marks.npz'); tri=F[mm['face']]
    a,b,c=(b0[tri[:,i]] for i in range(3)); A=np.stack([a,b,c],2); bc=np.stack([np.linalg.lstsq(np.vstack([A[i],[1,1,1]]),np.r_[mm['point'][i],1],rcond=None)[0] for i in range(len(A))])
    sc=q['scan'][mm['ok']]*100; ok=~np.isnan(sc[:,0]); MK=(torch.as_tensor(tri[ok]),T(bc[ok]),T(sc[ok])); print('landmarks used',int(ok.sum()))
    np.savez(ROOT+KEY+'/mhr_landmarks.npz',tri=tri,bary=bc,index=np.where(mm['ok'])[0])
def step(stage,steps,lr,ps,wt):
    o=torch.optim.Adam(ps,lr=lr); sch=torch.optim.lr_scheduler.CosineAnnealingLR(o,steps,lr*.02); t0=time.time()
    for k in range(steps):
        p,s=m(idc,pose,ex,stage>1); p=p[0]; j=s[0,:,:3]
        L=((j[jid]-jt)**2).sum(1).mean()*wt['joint']+(pr*pose[0]**2).sum()*wt['prior']+(idc**2).sum()*wt['id']+(ex**2).sum()*wt['ex']
        if stage:
            if k%4==0: P=p.detach().numpy(); ix={q:near(P,q) for q in sets}
            N=vn(p)
            for q in sets:
                a=T(v[sets[q]]); i=ix[q]; d=((a-p[i])*N[i]).sum(1)
                if q in('face','neck','hand'):
                    e=torch.nn.functional.huber_loss(d,d*0,delta=.8 if q!='face' else 1.5); dd=(a-p[i]).norm(dim=1).clamp(max=6); L=L+wt[q]*(e+.05*(dd**2).mean())
                elif q=='shoe': L=L+wt[q]*((d-1.2)**2).clamp(max=20).mean()
                else:
                    gap=legs*.35+(1-legs)*.6; ins=torch.relu(gap-d)**2; out=torch.relu(d-gap).clamp(max=6)
                    L=L+wt[q]*(ins.clamp(max=60).mean()*3+(out*(legs*.6+(1-legs)*.10)).mean())
        if MK and stage: r=((p[MK[0]]*MK[1][...,None]).sum(1)-MK[2]).norm(dim=1); L=L+wt['mark']*torch.nn.functional.huber_loss(r,r*0,delta=.6)
        o.zero_grad(); L.backward(); o.step(); sch.step()
    print(stage,'loss %.3f joints %.1f cm'%(float(L),float((j[jid]-jt).norm(dim=1).mean())),round(time.time()-t0,1),'s',flush=True)
base=dict(joint=1.,prior=1.,id=.05,ex=1.,face=0,neck=0,hand=0,cloth=0,shoe=0,mark=30)
step(0,300,.05,[pose],base)
step(1,200,.03,par,{**base,'joint':.15,'face':6,'neck':2,'hand':1,'cloth':2,'shoe':.3})
step(1,300,.015,par,{**base,'joint':.01,'prior':.4,'id':.02,'face':10,'neck':4,'hand':2,'cloth':3,'shoe':.3})
step(2,300,.012,par+[ex],{**base,'joint':.0,'prior':.3,'id':.006,'ex':.02,'face':14,'neck':5,'hand':3,'cloth':3,'shoe':.3})
with torch.no_grad():
    p,s=m(idc,pose,ex,True); MK and print('landmark error mm',(((p[0][MK[0]]*MK[1][...,None]).sum(1)-MK[2]).norm(dim=1)*10).quantile(torch.tensor([.5,.9])).tolist()); P=p[0].numpy(); N=vn(p[0]).numpy(); rest,rs=m(idc,pose*T(isscale|flex),ex*0,False)
for q in sets:
    i=near(P,q); d=((v[sets[q]]-P[i])*N[i]).sum(1); print(q,'signed mm: median %.1f p5 %.1f p95 %.1f'%tuple(10*np.quantile(d,[.5,.05,.95])))
print('height cm',np.ptp(rest[0].numpy()[:,1]),'id max',float(idc.abs().max()),'scales',float(pose[0][isscale].abs().max()),'ex max',float(ex.abs().max()))
np.savez(ROOT+KEY+'/body'+('2' if MK else '')+'.npz',pose=pose.detach(),idc=idc.detach(),ex=ex.detach(),lm=0 if not MK else MK[2]/100,P=P/100,F=F,part=part,rest=rest[0].numpy()/100,state=s[0].numpy(),rstate=rs[0].numpy(),dom=dom)
import gl
a=gl.mesh(v/100,f,c=np.array([[.9,.65,.5],[.4,.25,.15],[.85,.85,.9],[.3,.45,.8],[.4,.8,.5],[1,0,1]])[lab]); b=gl.mesh(P/100,F)
gl.sheet([gl.draw([x],y,(0,.84,0),.88,(480,900)) for x,y in ((a,0),(b,0),(b,1.57),(a,1.57))],'o1.png')
at=(P[part=='head'].mean(0)/100); gl.sheet([gl.draw([x],y,at,.16,(480,640)) for x,y in ((a,0),(b,0),(a,.8),(b,.8))],'o2.png')
