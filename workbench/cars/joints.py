"""joints.py CAR SHAPE.npz ...: millimetres between the hull and the surface that begins there (bonnet, roof, hatch, screen), along each shared line. A hull made stiffer must not open steps."""
import sys,os,numpy as np; from pathlib import Path
car=sys.argv[1]; here=Path(os.environ['ENGINE'])/'recipes/cars'/car; sys.path[:0]=[str(here),str(here/'measure')]; import shape as Sh
for f in sys.argv[2:]:
    z=np.load(f); r=[]
    for n,other in (('bonnet','bonnet'),('ditch','roof'),('gate_hi','hatch'),('rg_low','hatch'),('ws_side','screen'),('bon_side','bonnet'),('glass_lo','hatch'),('glass_up','hatch'),('dlo_top','roof')):
        if n not in Sh.L or other+'_h' not in z: continue
        S={}
        for k in('hull',other): s=getattr(Sh,k)(False); s.h=z[k+'_h']; s.grid(); S[k]=s
        p=Sh.put(n,120); d=[S[k].foot(p)[2]*1000 for k in S]; a=S['hull']; u,v,_=a.foot(p); q=a.eval(u,v); step=S[other].foot(q)[2]*1000; r.append((n,'hull off',np.percentile(d[0],[50,90]).round(1).tolist(),'step to '+other,np.percentile(step,[50,90]).round(1).tolist()))
    print(Path(f).name,*r,sep='\n   ')
