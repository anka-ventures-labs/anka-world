import sys
from space import *
for n in sys.argv[1:]:
    P=np.array(json.load(open(OUT/'lines.json'))[n]); print(n)
    for v,t in traces(n).items():
        q,_=VIEW[v].project(P*[side_of(v),1,1]); q=VIEW[v].pix(q,True)
        d=np.linalg.norm(t[:,None]-q[None],axis=2); i=d.argmin(1)
        print(' ',v,[(int(a),int(b),*(q[k]-(a,b)).round(0).astype(int).tolist()) for (a,b),k in zip(t,i)])
