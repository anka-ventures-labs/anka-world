"""Curl the fingers like the captured relaxed hand, and give the other hand the same pose."""
import sys; sys.path.insert(0,'lab')
from scan import *; import gl,mediapipe as mp,torch,itertools; from mhr import MHR; from scipy.spatial import cKDTree
from mediapipe.tasks.python import vision,BaseOptions
D=vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(base_options=BaseOptions('lab/hand.task'),num_hands=1,min_hand_detection_confidence=.2,min_hand_presence_confidence=.2))
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); side=mk['hand']; other={'l':'r','r':'l'}[side]
v,f,t,g=load(KEY,mk['stem']); lab=np.load(ROOT+KEY+'/labels2.npy'); b=dict(np.load(ROOT+KEY+'/body2.npz',allow_pickle=True)); part=b['part']
sg=1 if side=='l' else -1; k=(lab==0)&(v[:,1]<1.)&(v[:,0]*sg>0); at=v[k].mean(0); S=900; h=.11
near=np.linalg.norm(v-at,axis=1)<.16; only=near&(lab!=3); fk=f[only[f].all(1)]; gk=g[only[f].all(1)]
tx=gl.tex(Image.open(ROOT+KEY+'/color8k.jpg')); m=gl.mesh(v,fk,t=t,g=gk,tx=tx,lit=.25)
A=[[] for _ in range(21)]; ims=[]
for yaw,pit in itertools.product(np.linspace(-.9,2.4,12)*sg,(-.25,.1,.4)):
    im=gl.draw([m],yaw,at,h,(S,S),pit); r=D.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.asarray(im).copy()))
    if not r.hand_landmarks: continue
    cy,sy,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pit),np.sin(pit); R=np.array([cy,0,-sy]); fw=np.array([sy*cp,sp,cy*cp]); U=np.cross(fw,R); a=np.asarray(im).copy()
    for i,q in enumerate(r.hand_landmarks[0]):
        A[i]+=[(R,R@at+(q.x*2-1)*h),(U,U@at-(q.y*2-1)*h)]; a[int(q.y*S)%S-4:int(q.y*S)%S+4,int(q.x*S)%S-4:int(q.x*S)%S+4]=[0,255,0]
    ims.append(Image.fromarray(a).resize((300,300)))
print('views with a hand',len(ims)); K=[]
for a in A:
    M=np.array([x[0] for x in a]); y=np.array([x[1] for x in a]); w=np.ones(len(y))
    for _ in range(30):
        p=np.linalg.lstsq(M*w[:,None],y*w,rcond=None)[0]; e=np.abs(M@p-y).reshape(-1,2).max(1).repeat(2); w=1/(1+(e/.004)**2)
    K.append(np.r_[p,np.median(e)])
K=np.array(K); print('joint spread mm',(K[:,3]*1000).round(1)); gl.sheet(ims[:8],'o1.png')
rig=np.load('mhr/assets/rig.npz'); J=[str(x) for x in rig['joint_names']]; PN=[str(x) for x in rig['parameter_names']][:204]
names=[f'{side}_wrist']+[f'{side}_thumb{i}' for i in('0','2','3','_null')]+[f'{side}_{q}{i}' for q in('index','middle','ring','pinky') for i in('1','2','3','_null')]; names=[n for n in names]
ji=[J.index(n) for n in names]; T=lambda a:torch.tensor(np.asarray(a),dtype=torch.float32); tgt=T(K[:,:3]*100); wj=T(np.r_[3.,np.ones(20)]/(1+(K[:,3]/.006)**2))
mo=MHR.from_files(folder='mhr/assets',device=torch.device('cpu'),lod=1); F=b['F']; p0=T(b['pose']); idc,ex=T(b['idc']),T(b['ex'])
free=np.array([n.startswith(side+'_') and any(q in n for q in('clavicle','uparm','elbow','lowarm','wrist','thumb','index','middle','ring','pinky')) or n.startswith(f'scale_{side}_') for n in PN]); soft=np.array(['arm' in n or 'elbow' in n for n in PN]); sc=np.array(['scale' in n for n in PN])
pr=T(np.where(free,np.where(soft,.05,np.where(sc,30,.25)),0)); fm=T(free*1.); keepj=[J.index(f'{side}_uparm'),J.index(f'{side}_lowarm')]; kj=T(b['state'])[keepj,:3]; kw=T([3.,.35]); START=[torch.zeros(1,204)]; d=torch.zeros(1,204,requires_grad=True); o=torch.optim.Adam([d],lr=.04); sch=torch.optim.lr_scheduler.CosineAnnealingLR(o,500,.001)
pts=T(v[k&near][::3]*100); hv=np.where((part=='hand')&(b['P'][:,0]*sg>0))[0]; hvs=set(hv); Fh=torch.as_tensor(F[np.isin(F,hv).all(1)])
lim=rig['limit_parameter_index']; keep=lim<204; lo,hi,li=T(rig['limit_min'][keep]),T(rig['limit_max'][keep]),torch.as_tensor(lim[keep].astype(np.int64))
def vn(p):
    a=p[Fh]; q=torch.cross(a[:,1]-a[:,0],a[:,2]-a[:,0],dim=1); n=torch.zeros_like(p)
    for i in range(3): n=n.index_add(0,Fh[:,i],q)
    return n/(n.norm(dim=1,keepdim=True)+1e-9)
# the forearm can start half a turn out: try several twists, keep the best
best=(1e9,None)
for tw in (-2.4,-1.6,-.8,0,.8,1.6,2.4):
    d0=torch.zeros(1,204); d0[0,PN.index(f'{side}_lowarm_twist')]=tw; e_=d0.clone().requires_grad_(True); o_=torch.optim.Adam([e_],lr=.06)
    for _ in range(120):
        po=p0+e_*fm; s=mo(idc,po,ex,False)[1]; r=(s[0,ji,:3]-tgt).norm(dim=1); q=po[0][li]; L=(wj*torch.nn.functional.huber_loss(r,r*0,delta=2.,reduction='none')).sum()+(pr*e_[0]**2).sum()*.3+(kw*((s[0,keepj,:3]-kj)**2).sum(1)).sum()+20*(torch.relu(q-hi)**2+torch.relu(lo-q)**2).sum(); o_.zero_grad(); L.backward(); o_.step()
    print('twist',tw,'loss %.2f'%float(L)); best=min(best,(float(L),e_.detach().clone()),key=lambda x:x[0])
d.data[:]=best[1]
for it in range(500):
    po=p0+d*fm; p,s=mo(idc,po,ex,True); p=p[0]; r=(s[0,ji,:3]-tgt).norm(dim=1); L=(wj*torch.nn.functional.huber_loss(r,r*0,delta=.6,reduction='none')).sum()*2+(pr*d[0]**2).sum()+(kw*((s[0,keepj,:3]-kj)**2).sum(1)).sum()
    q=po[0][li]; L=L+20*(torch.relu(q-hi)**2+torch.relu(lo-q)**2).sum()
    if it>=200:
        if it%5==0: ix=hv[cKDTree(p.detach().numpy()[hv]).query(pts.numpy())[1]]
        n=vn(p); e=((pts-p[ix])*n[ix]).sum(1); L=L+8*torch.nn.functional.huber_loss(e,e*0,delta=.3)+.6*(pts-p[ix]).norm(dim=1).clamp(max=1.5).mean()
    o.zero_grad(); L.backward(); o.step(); sch.step()
print('elbow moved cm',(s[0,keepj,:3]-kj).norm(dim=1).detach().numpy().round(1),'arm change',{PN[i]:round(float(d[0,i]),2) for i in np.where(free&soft)[0]})
print('joints mm',(r.detach().numpy()*10).round(1),'surface mm p50 p90',np.quantile(np.abs(e.detach().numpy())*10,[.5,.9]).round(2))
po=(p0+d*fm).detach().numpy()[0]
for i,n in enumerate(PN):
    if (n.startswith(side+'_') and any(q in n for q in('thumb','index','middle','ring','pinky'))) or n.startswith(f'scale_{side}_'): po[PN.index(n.replace(side+'_',other+'_',1) if not n.startswith('scale') else n.replace(f'scale_{side}_',f'scale_{other}_'))]=po[i]
with torch.no_grad(): p,s=mo(idc,T(po)[None],ex,True)
b.update(P=p[0].numpy()/100,state=s[0].numpy(),pose=po[None]); np.savez(ROOT+KEY+'/body3.npz',**b)
c=gl.mesh(b['P'],F); a=gl.mesh(v,f,t=t,g=g,tx=tx,lit=.0); at2=b['P'][(part=='hand')&(b['P'][:,0]*sg<0)].mean(0)
gl.sheet([gl.draw([x],y,at,h,(420,480)) for y in (0,1.57*sg) for x in (a,c)]+[gl.draw([x],-1.57*sg,at2,h,(420,480)) for x in (a,c)],'o2.png')
