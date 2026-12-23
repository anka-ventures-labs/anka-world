# single points from photos: where two sight lines cross, or where one meets a surface z=f(x)
from track import CAM,project; import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
def tri(o,x0=(-1.0,1.0,-.7)): r=least_squares(lambda X:np.concatenate([(project(v,X[None])[0]-p) for v,p in o.items()]),x0); return r.x,np.sqrt(np.mean(r.fun**2))
def sight(px,v='104'): c=CAM[v]; q=(np.array(px)-c[7:9])/np.exp(c[6]); q=q/(1+c[9]*(q@q)); return c[3:6],R.from_rotvec(c[:3]).inv().apply(np.r_[q,1.])
def at(px,zf,v='104'):
    o,d=sight(px,v); t=5.
    for _ in range(40): X=o+t*d; t+=.8*(zf(X[0])-X[2])/d[2]
    return X
