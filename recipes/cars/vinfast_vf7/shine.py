"""The car in black among the houses that look.gd puts round it: shine.py ASSET OUT.jpg . Reflections must run in long calm lines."""
import kit
import sys,os,json,shutil,cv2,numpy as np
from vehicles import look
from vehicles.photos import Camera
import subprocess; run_=subprocess.run; look.subprocess.run=lambda *a,**k:run_(*a,**{**k,'timeout':6000})  # the renderer is shared, one may wait long
a,out=sys.argv[1:3]; t='shine_asset'; shutil.rmtree(t,ignore_errors=True); shutil.copytree(a,t); s=json.load(open(t+'/sheet.json')); s['finishes']['paint'].update(pigment='#0b0c0e',metal=.05,flake=.1); json.dump(s,open(t+'/sheet.json','w'))
V=dict(side=((-5.2,1.5,.3),(0,.75,.1)),front=((-3.0,1.6,-4.6),(0,.75,-.6)),tail=((-2.6,1.6,4.7),(0,.8,.5)),bonnet=((.9,1.9,-4.1),(0,.85,-1.2)))
look.draw(t,'shine',[look.view(n,Camera.rough(p,q,1150,(1280,720)),960) for n,(p,q) in V.items()])
I=[cv2.imread(f'shine/{n}.png') for n in V]; cv2.imwrite(out,np.vstack([np.hstack(I[:2]),np.hstack(I[2:])]),[1,92])
