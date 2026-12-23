"""Captured motion (BVH, T-pose rest) onto a character bound in its own captured pose."""
import sys; sys.path.insert(0,'lab')
from scan import *; from scipy.spatial.transform import Rotation as Ro
KEY=sys.argv[1]; R=ROOT+KEY+'/'; M=ROOT+'motion/'; W=dict(np.load(R+'wrap.npz',allow_pickle=True)); rig=np.load('mhr/assets/rig.npz'); JN=[str(x) for x in rig['joint_names']]; PA=rig['joint_parents']; S,R0=W['state'],W['rstate']; J=S[:,:3]/100; ix=JN.index
def bvh(p):
    L=open(p).read().split('\n'); names=[];par=[];off=[];ch=[];st=[]; i=0
    while not L[i].startswith('MOTION'):
        t=L[i].split()
        if t and t[0] in('ROOT','JOINT'): names.append(t[1]); par.append(st[-1] if st else -1); st.append(len(names)-1); off.append(None); ch.append(None)
        elif t and t[0]=='End': st.append(-2)
        elif t and t[0]=='OFFSET' and st[-1]!=-2: off[st[-1]]=[float(x) for x in t[1:]]
        elif t and t[0]=='OFFSET': tip.setdefault(st[-2],[float(x) for x in t[1:]]) if (tip:=globals().setdefault('TIP',{})) is not None else 0
        elif t and t[0]=='CHANNELS': ch[st[-1]]=t[2:]
        elif t and t[0]=='}': st.pop()
        i+=1
    D=np.array([[float(x) for x in l.split()] for l in L[i+3:] if l.strip()]); k=0; loc=[]; pos=None
    for c in ch:
        d=D[:,k:k+len(c)]; k+=len(c)
        if len(c)==6: pos=d[:,:3]; d=d[:,3:]; c=c[3:]
        loc.append(Ro.from_euler(''.join(x[0] for x in c).upper(),d,degrees=True))
    G=[]
    for j,p in enumerate(par): G.append(loc[j] if p<0 else G[p]*loc[j])
    return names,par,np.array(off),G,pos/100
MAP=dict(root='Hips',c_spine0='Chest',c_spine1='Chest2',c_spine2='Chest3',c_spine3='Chest4',c_neck='Neck',c_head='Head')
for s,S_ in (('r','Right'),('l','Left')): MAP.update({s+'_clavicle':S_+'Collar',s+'_uparm':S_+'Shoulder',s+'_lowarm':S_+'Elbow',s+'_wrist':S_+'Wrist',s+'_upleg':S_+'Hip',s+'_lowleg':S_+'Knee',s+'_foot':S_+'Ankle',s+'_ball':S_+'Toe'})
def unit(a): return a/np.linalg.norm(a)
def arc(a,b): v=np.cross(a,b); return Ro.from_rotvec(v/ (np.linalg.norm(v)+1e-12)*np.arctan2(np.linalg.norm(v),a@b))
NEXT={s+a:s+b for s in('r','l') for a,b in (('_uparm','_lowarm'),('_lowarm','_wrist'),('_wrist','_middle1'),('_upleg','_lowleg'),('_lowleg','_foot'))}
REST={'uparm':[1,0,0],'lowarm':[1,0,0],'wrist':[1,0,0],'upleg':[0,-1,0],'lowleg':[0,-1,0]}
def retarget(clip,a,b,loop,inplace):
    n,par,off,G,pos=bvh(M+clip+'.bvh'); sl=slice(a,b,2); T=len(range(a,b,2)); leg=lambda p:np.linalg.norm(p[ix('l_lowleg')]-p[ix('l_upleg')])+np.linalg.norm(p[ix('l_foot')]-p[ix('l_lowleg')]); ratio=leg(J)/((43.744+43.214)/100)
    # heading out, so the clip runs along +z
    h=G[0][sl].apply([0,0,1]); yaw=np.unwrap(np.arctan2(h[:,0],h[:,2])); yaw0=np.convolve(np.pad(yaw,30,mode='edge'),np.ones(61)/61,'valid') if inplace else np.full(T,yaw.mean()); U=Ro.from_euler('Y',-yaw0[:,None])
    out={}
    for j,name in enumerate(JN):
        p=PA[j]
        if name in MAP:
            g=U*G[n.index(MAP[name])][sl]; k=name[2:]
            if k in REST or name.endswith(('_foot','_ball')):
                D=Ro.from_quat(S[j,3:7])*Ro.from_quat(R0[j,3:7]).inv()
                if name in NEXT: q=ix(NEXT[name]); d=np.array(REST[k],float); d[0]*=1 if name[0]=='l' else -1; A=arc(unit(R0[q,:3]-R0[j,:3]),d)
                else: A=Ro.identity()
                C=A*D.inv(); g=g*C
            elif k=='clavicle' or name in('c_neck','c_head'):
                l=(G[par[n.index(MAP[name])]][sl].inv()*G[n.index(MAP[name])][sl]); g=out[JN[p]]*(l*l.mean().inv())
            out[name]=g
        else: out[name]=out[JN[p]] if p>=0 else Ro.identity(T)
    # forearm: spread the turn of the wrist along it
    for s in 'rl':
        e,w=ix(s+'_lowarm'),ix(s+'_wrist'); ax=unit(J[w]-J[e]); rel=out[s+'_lowarm'].inv()*out[s+'_wrist']; q=rel.as_quat(); tw=2*np.arctan2(q[:,:3]@ax,q[:,3]); tw=(tw+np.pi)%(2*np.pi)-np.pi
        for i in range(1,5): out[f'{s}_lowarm_twist{i}_proc']=out[s+'_lowarm']*Ro.from_rotvec(ax*(tw*(i/5.))[:,None])
        out[s+'_wrist_twist']=out[s+'_lowarm']
        for k in JN:
            if k.startswith(s+'_') and any(x in k for x in('pinky','ring','middle','index','thumb')): out[k]=out[s+'_wrist']
        print(s,'wrist turn deg',np.degrees(tw).min().round(),np.degrees(tw).max().round(),'bend',np.degrees(rel.magnitude()).max().round())
    r=pos[sl]*ratio; r=r-r[0]*[1,0,1]; sp=0.
    if inplace: d=np.linalg.norm(np.diff(r[:,[0,2]],axis=0),axis=1).sum(); sp=d/(T/30); r=np.c_[np.zeros(T),r[:,1],np.zeros(T)]; lat=pos[sl]; f=U.apply(lat*ratio-lat[0]*ratio)
    else: r=np.c_[r[:,0]-r[:,0].mean(),r[:,1],r[:,2]-r[:,2].mean()]
    r[:,0]+=J[1,0]; r[:,2]+=J[1,2]
    # feet on the floor: lowest sole over the clip
    fk=np.zeros((T,len(JN),3)); fk[:,1]=r
    for j in range(2,len(JN)): fk[:,j]=fk[:,PA[j]]+out[JN[PA[j]]].apply(J[j]-J[PA[j]])
    low=np.minimum(fk[:,ix('l_ball'),1],fk[:,ix('r_ball'),1]); r[:,1]-=np.quantile(low,.3 if inplace else .5)-min(J[ix('r_ball'),1],J[ix('l_ball'),1]*9)
    loc={}
    for j,name in enumerate(JN):
        if j==0: continue
        l=(out[JN[PA[j]]].inv() if PA[j]>=0 else Ro.identity(T))*out[name]
        if l.magnitude().max()>.003 or name in MAP: loc[name]=l.as_quat()
    if loop:       # close the loop by easing the end into the start
        k=min(20,T//5); w=np.linspace(0,1,k)[:,None]
        for a_ in loc: q=loc[a_]; s_=np.sign((q[-k:]*q[:1]).sum(1))[:,None]; z=q[-k:]*s_*(1-w)+q[:1]*w; q[-k:]=z/np.linalg.norm(z,axis=1,keepdims=True)
        r[-k:]=r[-k:]*(1-w)+r[:1]*w
    for a_ in loc:
        q=loc[a_]
        for i in range(1,T):
            if q[i]@q[i-1]<0: q[i]*=-1
    print(clip,T,'frames','speed %.2f m/s'%sp,'root height',r[:,1].mean().round(3),'bind',J[1,1].round(3)); return loc,r,sp
def cycle(clip,a,b):
    """Two whole strides: where the right thigh repeats itself."""
    n,_,_,G,_=bvh(M+clip+'.bvh'); g=(G[0].inv()*G[n.index('RightHip')])[a:b]; x=g.apply([0,-1,0])[:,2]; best=min(range(45,95),key=lambda k:np.abs(x[:-k]-x[k:])[:400].mean()); return best
if __name__=='__main__':
    c=cycle('Neutral_FW',1000,2200); print('stride s',c/60); out={}
    for name,args in dict(idle=('Neutral_ID',700,1300,True,False),walk=('Neutral_FW',1000,1000+4*c,True,True)).items():
        l,r,sp=retarget(*args); out[name+'/root']=r; out[name+'/speed']=sp; [out.__setitem__(name+'/q/'+k,v) for k,v in l.items()]
    np.savez(R+'motion.npz',**out)
