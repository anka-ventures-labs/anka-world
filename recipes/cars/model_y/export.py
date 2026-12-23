# export.py: the finished meshes -> one GLB, grouped by what moves together
# and by finish. Thins only what the eye cannot find: error in millimetres.
import numpy as np, sys
z=np.load(sys.argv[1]); out=sys.argv[2]
S={}
for k in z.files:
    if k.endswith('_f'): n=k[:-2]; S[n]=(z[n+'_v'].astype(np.float64),z[n+'_n'].astype(np.float64),z[k].astype(np.uint32))
def group(n):
    m,p=n.split('.',1); side='r' if p[-1] in '13579' else 'l'; b=p.rstrip('0123456789')
    if b in('fl','wpfl') : return 'wheel-f'+side
    if b in('rl','wprl') : return 'wheel-r'+side
    if b=='calfl': return 'hub-f'+side
    if b in('fdoor','fdoorw','fskin','handlef','gfront','gfix','gpost') or b.startswith('mir') or m=='mirror': return 'door-f'+side
    return 'body'
FIN={'glass.ws':'windscreen','glass.hatch':'rearscreen','glass.roof':'roof','guide.bar':'drl','guide.drl':'beam','guide.fog':'beam','lens.drl':'smoke','lens.fog':'smoke','trim.wpfl':'aero','trim.wprl':'aero','red.drlc':'tail','red.arm':'tail','reflex.fogr':'reflector','red.calfl':'caliper','red.calrl':'caliper','red.cal':'caliper'}
def finish(n):
    m,p=n.split('.',1); side='r' if p[-1] in '13579' else 'l'; b=p.rstrip('0123456789')
    if b=='gfront': return 'pane-'+side
    if n.startswith('guide.head'): return 'turn-f'+side
    if n.startswith('reflex.tail'): return 'turn-r'+side
    return FIN.get(m+'.'+b,m)
# how far a surface may move, in metres
TOL=dict(paint=.00012,rubber=.0006,rim=.00025,trim=.0003,black=.0003,metal=.0004)
for sd in '01':
    v,nn,f=S['black.linera'+sd]; d,_,_=S['paint.fdoor'+sd]; import shapely, shapely.geometry as sg
    pts=shapely.concave_hull(sg.MultiPoint(d[:,[2,1]]),ratio=.03).buffer(.004); c=v[f.astype(int)].mean(1); inn=shapely.contains_xy(pts,c[:,2],c[:,1])&(np.abs(c[:,0])>.6)
    S['black.linera'+sd]=(v,nn,f[~inn]); S['black.fskin'+sd]=(v,nn,f[inn]); print('door backing',inn.sum(),'of',len(f))
# the strip under the side glass belongs to the front door as far as its rear edge; the frame round the glass stays on the body
import os; sys.path.insert(0,os.environ['ATUM_WORLD']+'/tools'); from vehicles import carve
from scipy.ndimage import minimum_filter1d,uniform_filter1d
for sd in '01':
    m=S['trim.dlo'+sd]; low=lambda v:np.minimum(1.10+.06*np.maximum(v[:,2],0),1.062+.4*(v[:,2]+.875))-v[:,1]; cut=lambda m,s:carve.split(*m,s(m[0])); belt=cut(m,low); up=cut(m,lambda v:-low(v))
    # its own upper edge, without the small teeth left between two panes
    v=belt[0]; side=np.sign(v[:,0].mean()); zz=np.arange(-.80,1.62,.01); zz=zz[[(np.abs(v[:,2]-z)<.012).any() for z in zz]]; zz=zz[:np.argmax(np.r_[np.diff(zz)>.03,True])+1]; pick=[v[np.abs(v[:,2]-z)<.012] for z in zz]
    fl=lambda f:uniform_filter1d(np.array([f(p) for p in pick]),7,mode='nearest'); top=uniform_filter1d(minimum_filter1d(np.array([p[:,1].max() for p in pick]),15,mode='nearest'),7,mode='nearest'); bot=fl(lambda p:p[:,1].min()); out_=fl(lambda p:np.abs(p[:,0]).max())
    belt=cut(belt,lambda v:np.where(v[:,2]>-.55,np.interp(v[:,2],zz,top)+.0012-v[:,1],1.))
    # the rubber behind it closes the door's top from the paint to the glass
    k=zz>-.70; row=lambda dx,y:np.c_[side*(out_-dx),y,zz][k]; P=np.stack([row(.010,bot-.022),row(.0145,bot+.002),row(.0145,top-.006),row(.0105,top+.0135),row(.0135,top+.0150)]); a_,b_=P.shape[:2]; ix=np.arange(a_*b_).reshape(a_,b_); f=np.vstack([np.c_[ix[:-1,:-1].ravel(),ix[1:,:-1].ravel(),ix[:-1,1:].ravel()],np.c_[ix[:-1,1:].ravel(),ix[1:,:-1].ravel(),ix[1:,1:].ravel()]]); q=P.reshape(-1,3); n=carve.normals(q,f)
    if (n[:,0]*side).mean()<0: f=f[:,::-1]; n=carve.normals(q,f)
    seal=(q,n,f); front=lambda v:.2968-v[:,2]; back=lambda v:v[:,2]-.3003
    S['trim.gpost9'+sd]=tuple(np.asarray(q) for q in cut(belt,front)); S['black.gpost8'+sd]=cut(seal,front); S['black.beltseal'+sd]=cut(seal,back); r=cut(belt,back); n0=len(up[0]); S['trim.dlo'+sd]=(np.vstack([up[0],r[0]]),np.vstack([up[1],r[1]]),np.vstack([up[2],r[2]+n0]).astype(np.uint32)); print('belt strip',len(S['trim.gpost9'+sd][2]),'rest',len(S['trim.dlo'+sd][2]),'of',len(m[2]))
# wheel wells end where the bumpers and sills hide them
for n in [n for n in S if n.startswith('trim.well')]:
    v,nn,f=S[n]; c=v[f.astype(int)].mean(1); S[n]=(v,nn,f[c[:,1]>.30])
G={}
for n,(v,nn,f) in S.items(): G.setdefault((group(n),finish(n)),[]).append((n,v,nn,f))
from vehicles.pack import write
write({k:[(v,nn,f) for _,v,nn,f in L] for k,L in G.items()},out,error=TOL,turn=dict.fromkeys(('paint','black','tint','trim','lens','smoke','roof','windscreen','rearscreen','pane-l','pane-r','mirror'),.02),tone={'paint':.003,'black':.0015,'trim':.001},rounded=('rim','rubber','metal','caliper','aero','beam','drl','reflector','tail','turn-fl','turn-fr','turn-rl','turn-rr'),shade=dict(clear=['windscreen','rearscreen','roof','tint','lens','smoke','pane-l','pane-r'],ground=[-.95,-2.3,.95,2.35],alone=['wheel-fl','wheel-fr','wheel-rl','wheel-rr']),kept='--kept' in sys.argv,tmp='bake-body')
