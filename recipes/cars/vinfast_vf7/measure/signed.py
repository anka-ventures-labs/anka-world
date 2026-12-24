import json,sys,numpy as np
from ba import load
K=load('cam0.json'); X=json.load(open('cam0_pts.json')); M=json.load(open('marks.json'))
for n in sys.argv[1:]:
    print(n,np.round(X[n],3),{v:[round(float(q)) for q in (np.array(p)-K[v].project(np.array([X[n]]))[0][0])] for v,p in M[n]['seen'].items()})
