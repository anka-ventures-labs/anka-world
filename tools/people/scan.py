"""Load a captured scan: metres, y up, facing +z. Cached as npz."""
import numpy as np,os,sys,json
from PIL import Image
from trimath import normals
Image.MAX_IMAGE_PIXELS=None
ROOT=os.path.join(os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans'),'')
HERE=os.path.dirname(os.path.abspath(__file__)); WORK=ROOT+'work/'
if os.path.isdir(WORK): os.chdir(WORK)          # models, pictures of progress and downloaded files live here
def noted(key, **what):
    """Keeps in KEY/fitted.json how close a step came: proof.py holds everybody to it."""
    p=ROOT+key+'/fitted.json'; d=json.load(open(p)) if os.path.exists(p) else {}; d.update({k.replace('__',', ').replace('_',' '):round(float(v),3) for k,v in what.items()}); json.dump(d,open(p,'w'),indent=1)
def settings(key): return json.load(open(f'{HERE}/{key}.json'))
def load(key,stem):
    c=ROOT+key+'/scan.npz'
    if not os.path.exists(c):
        v=[];t=[];f=[];g=[]
        for l in open(ROOT+f'{key}/{stem}.obj'):
            if l[:2]=='v ': v.append(l.split()[1:4])
            elif l[:3]=='vt ': t.append(l.split()[1:3])
            elif l[:2]=='f ':
                q=[a.split('/') for a in l.split()[1:]]; assert len(q)==3; f.append([a[0] for a in q]); g.append([a[1] for a in q])
        v=np.array(v,np.float64); v=np.stack([-v[:,0],v[:,2],v[:,1]],1)   # z up, facing +y -> y up, facing +z
        np.savez(c,v=v.astype(np.float32),t=np.array(t,np.float32),f=np.array(f,np.int32)-1,g=np.array(g,np.int32)-1)
    d=np.load(c); return d['v'],d['f'],d['t'],d['g']
def whom(people):
    """Of the people in library.json those that ATUM_ONLY names (theo,mara), or all: a new person need not wait for everybody else to be dressed again."""
    only=[k for k in os.environ.get('ATUM_ONLY','').split(',') if k]; return {k:v for k,v in people.items() if not only or k in only}
