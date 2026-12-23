"""Load a captured scan: metres, y up, facing +z. Cached as npz."""
import numpy as np,os,sys,json
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
ROOT=os.path.join(os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans'),'')
HERE=os.path.dirname(os.path.abspath(__file__)); WORK=ROOT+'work/'
if os.path.isdir(WORK): os.chdir(WORK)          # models, pictures of progress and downloaded files live here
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
def normals(v,f):
    n=np.zeros((len(v),3)); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for i in range(3): np.add.at(n,f[:,i],fn)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
