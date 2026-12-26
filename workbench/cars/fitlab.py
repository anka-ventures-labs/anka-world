"""fitlab.py CAR OUT.png "name:end,su,sv[,quiet...]" ... : fits the hull with other stiffness and draws it from the side and behind; says what it misses."""
import sys,os,io,re,contextlib,time,numpy as np,cv2
from pathlib import Path
car,out=sys.argv[1:3]; here=Path(os.environ['ENGINE'])/'recipes/cars'/car; sys.path[:0]=[str(here),str(here/'measure')]; import gloss; from tools.vehicles.photos import Camera; from tools.vehicles.wrap import unit
src=(here/'shape.py').read_text(); edits=dict(e.split('=>') for e in os.environ.get('EDIT','').split('||') if e)
def make(end,su,sv,door=1.):
    s=src
    if end: s,n=re.subn(r'return \(\.0\d \+ \.9\d \*','return (%g + %g *'%(end,1-end),s); s,m=re.subn(r'\(np\.where\(z > 0, \.06, \.02\) \+ \.94 \*','(%g + %g *'%(end,1-end),s); assert n+m==1,(n,m)
    if door!=1:
        i=s.index('def soft(u, y)'); j=s.index('return ',i); k=s.index('\n',j); s=s[:j]+'return ('+s[j+7:k]+') * (1 + %g * np.clip((1.25 - np.abs(z)) / .35, 0, 1) * np.clip((1.02 - y) / .12, 0, 1))'%(door-1)+s[k:]
    if su: s,n=re.subn(r'(FORCE, STIFF = [^,]+, [^,]+, )\([^)]*\)',r'\g<1>(%g, %g)'%(su,sv),s); assert n==1
    ns=dict(__name__='x',__file__=str(here/'shape.py')); exec(compile(s,'shape.py','exec'),ns); b=io.StringIO(); keep={}
    with contextlib.redirect_stdout(b): h=ns['hull'](); h=ns['press'](h) if os.environ.get('PRESS') else h
    return h,ns,b.getvalue()
rows=[]
for a in sys.argv[3:]:
    tag,v=a.split(':'); end,su,sv,door=([float(x) for x in v.split(',')]+[1.])[:4]; t=time.time(); h,ns,said=make(end,su,sv,door); L=ns['L']; put=ns['put']; miss={}
    for n in L:
        try: p=put(n,60); p=p[p[:,0]>0]; d=h.foot(p)[2]*1000
        except Exception: continue
        if np.median(d)<25: miss[n]=(round(float(np.median(d)),1),round(float(np.percentile(d,95)),1))
    m=np.array([q[0] for q in miss.values()]); P=h.P.reshape(*h.shape,3); N=h.N.reshape(*h.shape,3); nu,nv=h.shape; i=np.arange(nu*nv).reshape(nu,nv); f=np.concatenate([np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:]],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,3)]); 
    # fine enough to see the surface, not its grid
    gu,gv=np.linspace(h.gu[0],h.gu[-1],900),np.linspace(h.gv[0],h.gv[-1],420); NU,NV=len(gu),len(gv); U,V=np.meshgrid(gu,gv,indexing='ij'); X=h.eval(U.ravel(),V.ravel()); NN=h.frame(U.ravel(),V.ravel())[2]; i=np.arange(900*420).reshape(900,420); f=np.concatenate([np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:]],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,3)]); g=np.cross(X[f[:,1]]-X[f[:,0]],X[f[:,2]]-X[f[:,0]]); f=np.where(((g*NN[f[:,0]]).sum(1)<0)[:,None],f[:,::-1],f); f=f[X[f][:,:,1].min(1)>.3]
    from scipy.spatial import cKDTree
    def waver(where,axis,far=.12):
        k=np.flatnonzero(where(X))[::23]; T=cKDTree(X); q=X[k]; m=NN[k]; t=np.cross(axis,m); t/=np.linalg.norm(t,axis=1)[:,None]; a=T.query(q+t*far)[1]; b=T.query(q-t*far)[1]; x=np.degrees(np.linalg.norm(NN[a]+NN[b]-2*m,axis=1)); return [round(float(np.percentile(x,p)),2) for p in(50,90)]
    up=np.array([0,1.,0]); W_=dict(doors=waver(lambda X:(np.abs(X[:,2])<1.0)&(X[:,1]>.45)&(X[:,1]<.95),up),tail=waver(lambda X:(X[:,2]>X[:,2].max()-.38)&(X[:,1]>.45)&(X[:,1]<1.1)&(X[:,0]>.12),up))
    H={('b','paint'):[(X,NN,f),(X*[-1,1,1],NN*[-1,1,1],f[:,::-1])]}; r=[]
    for at,to,foc in(((6.2,1.35,.1),(0,.8,.15),1180),((1.9,1.35,float(h.P[:,2].max())+3.3),(.15,.8,float(h.P[:,2].max())-.4),1250)):
        c=Camera.rough(np.array(at),np.array(to),foc,(960,520)); im=gloss.shine(gloss.buffers(H,c,(960,520)),c,'stripes'); r.append(im)
    cv2.putText(r[0],f'{tag}  ends {end} stiff {su} {sv} doors x{door} {W_} lines missed: median {np.median(m):.1f} mm, worst line {m.max():.1f}',(8,22),0,.6,255,1); rows.append(np.hstack(r)); print(tag,v,'WAVER',W_,'median of lines',round(float(np.median(m)),1),'worst',sorted(miss.items(),key=lambda q:-q[1][0])[:7],'| points',re.findall(r'points \[([^\]]*)\]',said)[-1],'outlines',(re.findall(r'outlines \[([^\]]*)\]',said) or [''])[-1],round(time.time()-t),'s',flush=True)
cv2.imwrite(out,np.vstack(rows))
