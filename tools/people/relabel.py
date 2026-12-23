"""Second labelling pass, once the body is known: sleeves by nearest body part, waistband by colour."""
import sys; sys.path.insert(0,'lab')
from scan import *; from seg import *; from scipy.spatial import cKDTree
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); v,f,t,g=load(KEY,mk['stem']); l=np.load(ROOT+KEY+'/labels.npy').copy()
w=np.load(ROOT+KEY+'/wrap.npz',allow_pickle=True); X,part=w['X'],w['part']; near=part[cKDTree(X).query(v,workers=-1)[1]]
c=vcolor(KEY,v,f,t,g); A=adj(f,len(v)); lum=(c@[.3,.59,.11]).astype(np.float32); D=np.asarray(A.sum(1)).ravel()+1e-9
sat=(c.max(1)-c.min(1)).astype(np.float32)
for _ in range(60): lum=.5*lum+.5*(A@lum)/D; sat=.5*sat+.5*(A@sat)/D
q=c.astype(np.float32); y=v[:,1]
for _ in range(80): q=.5*q+.5*(A@q)/D[:,None]
ft=np.c_[q,q[:,2]/(q[:,0]+.03),q[:,0]/(q.sum(1)+.03)]; a_=(l==LEGS)&(y>.3)&(y<.8); b_=(l==TOP)&(y>1.12); mu=(ft[a_].mean(0)+ft[b_].mean(0))/2; cv=np.cov(ft[a_].T)+np.cov(ft[b_].T); wv=np.linalg.solve(cv+1e-6*np.eye(5),ft[a_].mean(0)-ft[b_].mean(0)); sc_=(ft-mu)@wv; denim=sc_>0; print('denim right on thighs %.3f, wrong on chest %.3f'%(denim[a_].mean(),denim[b_].mean()))
cloth=(l==TOP)|(l==LEGS); lo,hi=mk['waist']; y=v[:,1]; arm=near=='arm'
d2=cKDTree(X[part=='arm']).query(v,workers=-1)[0]       # a cuff can hang nearer the hip than the wrist
bright=~denim
if 'rib' in mk: raw=vcolor(KEY,v,f,t,g)@[.3,.59,.11]; r_=raw.astype(np.float32)
if 'rib' in mk:
    for _ in range(8): r_=.5*r_+.5*(A@r_)/D
    bright=r_<mk['rib']          # a dark knitted band against lighter denim
n=l.copy(); n[cloth]=np.where(arm,TOP,np.where(y>hi,TOP,np.where(y<lo,np.where(bright&(d2<.07),TOP,LEGS),np.where(bright,TOP,LEGS))))[cloth]
nb=normals(X,w['F']); low=np.isin(part,['leg','trunk']); dl,il=cKDTree(X[low]).query(v,workers=-1)
stray=cloth&(n==LEGS)&(d2<.08)&(dl>.022)&(y>.7)&~denim; n[stray]=TOP; n[(n==LEGS)&(y<.125)&(lum>.45)&bool(mk.get('pale_shoe'))]=SHOE; print('moved to cuff',stray.sum())
n=vote(n,A,25); n=islands(n,f,len(v),3000); np.save(ROOT+KEY+'/labels2.npy',n); print(dict(zip(NAMES,np.bincount(n,minlength=6))))
b=cloth&~arm&(y>lo)&(y<hi); print('waist lum quantiles',np.quantile(lum[b],[.05,.25,.5,.75,.95]).round(2))
if __name__=='__main__':
    import gl; pal=np.array([[1,.7,.5],[.45,.2,.1],[.9,.9,.95],[.2,.4,.8],[.2,.8,.4],[1,0,1]]); m=gl.mesh(v,f,c=pal[n])
    gl.sheet([gl.draw([m],y_,(0,.84,0),.88,(480,900)) for y_ in (0,1.57,3.14,-1.57)],'o1.png')
