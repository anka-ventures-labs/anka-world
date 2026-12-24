"""Where the middle of the screen's upper edge is: height from the front photographs for each depth, depth and bow from the two side views."""
import skins as Z, json
from band import *
O_=json.load(open('outlines.json')); Z.O.update(O_)
T=json.load(open('traces.json'))['wsT']['tr']
def front(S):
    r={}; top=S.P.reshape(*S.shape,3)[:,-1]
    for v in('g4','high','mias'):
        t=resamp(A(T[v]),30); c=K[v]; q=np.vstack([c.project(top*[s,1,1])[0] for s in(1,-1)]); d=np.linalg.norm(t[:,None]-q[None],axis=2); i=d.argmin(1); r[v]=float(np.median(t[:,1]-q[i,1]))*4.0/K[v].focal*1000
    return r
best=[]
for z in(-.60,-.54,-.48,-.42,-.36):
    for y in(1.480,1.490,1.500):
        for bow in(0,.012,.024):
            S=Z.screen(False,z,y,bow); f=front(S); s={v:skim.touch(S,skim.planes(Mir(K[v]),A(O_['wsR']['tr'][v])[:4],(1500,1300) if v=='g7' else (1450,1330),n=20))[0]*1000 for v in('g7','g6')}
            e=np.sqrt(np.mean([x*x for x in f.values()]+[np.mean(q**2) for q in s.values()])); best.append((e,z,y,bow,{k:round(x) for k,x in f.items()},{k:(round(float(q.min())),round(float(q.max()))) for k,q in s.items()}))
for b in sorted(best,key=lambda a:a[0])[:7]: print(round(b[0],1),*b[1:])
