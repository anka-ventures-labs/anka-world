"""seams_seen.py CAR SHAPE.npz OUT.json (REC names the folder of recipes) : each traced line as it runs on the surface, seen in each photograph: how far from where it was traced there, millimetres at the car."""
import sys,os,json,numpy as np
from pathlib import Path; from scipy.spatial import cKDTree
car=sys.argv[1]; here=Path(os.environ.get('REC',os.environ['ENGINE']))/'recipes/cars'/car; sys.path[:0]=[str(here),str(here/'measure')]; import shape as Sh; from vehicles.panels import Flat
T=json.loads((here/'measured/traces.json').read_text()); K=Sh.K
z=np.load(sys.argv[2]); s=Sh.hull(False); s.h=z['hull_h']; s.grid(); s.F0=Flat(s); s=Sh.press(s); out={}
for n in Sh.L:
    if n not in T: continue
    p=Sh.put(n,160); p=p[p[:,0]>-.004]; u,v,d=s.foot(p)
    if np.median(d)>.03: continue
    q=s.eval(u,v)
    for view,t in T[n].items():
        c=K[view]; side=-1. if c.place[0]<0 else 1.; full=np.vstack([(q*[-side,1,1])[::-1],q*[side,1,1]]) if q[:,0].min()<.03 else q*[side,1,1]; a,b=c.project(full); ok=b>.1; a=a[ok]; t=np.array(t,float); i=np.clip(cKDTree(a).query(t)[1],1,len(a)-2); w=a[i+1]-a[i-1]; w/=np.linalg.norm(w,axis=1)[:,None]+1e-9; e=np.abs(w[:,0]*(t-a[i])[:,1]-w[:,1]*(t-a[i])[:,0])*np.linalg.norm(c.place-full[ok][i],axis=1)/c.focal*1000; out[n+' '+view]=(float(np.median(e)),float(np.percentile(e,90)))
json.dump(out,open(sys.argv[3],'w'))
