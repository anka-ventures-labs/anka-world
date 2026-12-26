import json,sys,numpy as np
from tools_path import MEASURED
from tools.vehicles.photos import Camera,line
import traces
cams={v:Camera(q['c'],q['size']) for v,q in json.load(open(MEASURED/'cams.json')).items()}
try: out=json.load(open(MEASURED/'lines.json'))
except Exception: out={}
for k in (sys.argv[1:] or traces.T):
    t={v:p for v,p in traces.T[k].items() if v in cams}
    kn=12 if k in('ra','fa','fo','ro') else 9
    L,m=line(t,cams,traces.R[k],knots=traces.KN.get(k,kn) if hasattr(traces,'KN') else kn,mirrored=k not in traces.UN,stiff=getattr(traces,'ST',{}).get(k,.2 if kn==12 else .15),ends=.06)
    print(k,{v:round(e/cams[v].size[0]*1500,1) for v,e in m.items()},L[::40].round(3).tolist(),flush=True); out[k]=L[::4].round(4).tolist()
    json.dump(out,open(MEASURED/'lines.json','w'))
