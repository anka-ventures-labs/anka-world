import sys,json; sys.path.insert(0,'.')
import numpy as np, cv2
from pathlib import Path
from tools.planting import grow
sheets=json.loads(Path('recipes/plants/street/plants.json').read_text())['plants']
for name in ('coconut','royal'):
    page=cv2.imdecode(np.fromfile(f'assets/plants/street/{name}.leaf.bin',np.uint8),cv2.IMREAD_UNCHANGED)[...,3]/255.
    for seed in (1,2):
        pl=grow.palm(sheets[name],seed); out=[]
        for part in (pl.near,pl.mid):
            m=part[grow.LEAF]; a=m.arrays(); P=np.asarray(a[0]); T=np.asarray(a[-1]).reshape(-1,3); UV=np.concatenate(m.uv)
            im=np.zeros((1400,1400),np.uint8); q=np.column_stack([P[:,0]*110+700,1350-P[:,1]*110])
            for t in T:
                x0,y0=np.floor(q[t].min(0)).astype(int); x1,y1=np.ceil(q[t].max(0)).astype(int)+1
                X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); A=np.column_stack([q[t],np.ones(3)])
                if abs(np.linalg.det(A))<1e-6: continue
                w=np.stack([X.ravel(),Y.ravel(),np.ones(X.size)],1)@np.linalg.inv(A); ok=(w>=0).all(1)
                uv=w[ok]@UV[t]; u=np.clip((uv[:,0]*1024).astype(int),0,1023); v=np.clip((uv[:,1]*1024).astype(int),0,1023)
                k=page[v,u]>0.4; im[np.clip(Y.ravel()[ok][k],0,1399),np.clip(X.ravel()[ok][k],0,1399)]=1
            out.append(float(im.mean()))
        print(name,seed,'near %.4f middle %.4f share %.2f'%(*out,out[1]/out[0]))
