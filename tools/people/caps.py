"""Template facts, found once: eye cap faces and lid loops of the MHR mesh."""
import sys; sys.path.insert(0,'lab')
from scan import *; from collections import defaultdict,Counter
d=np.load('mhr/assets/lod1.npz'); P,F=d['base_shape']/100.,d['faces']; L=np.load(ROOT+KEY+'/mhr_landmarks.npz'); B=(P[L['tri']]*L['bary'][...,None]).sum(1); ix=list(L['index'])
fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); fn/=np.linalg.norm(fn,axis=1,keepdims=True); E=defaultdict(list)
for i,t in enumerate(F):
    for a,b in((0,1),(1,2),(2,0)): E[tuple(sorted((t[a],t[b])))].append(i)
nb=defaultdict(list)
for e,(a,*r) in E.items():
    for b in r: nb[a].append((b,e)); nb[b].append((a,e))
out={}; LIM=float(sys.argv[1])
for name,(o,i) in dict(r=(33,133),l=(263,362)).items():
    c=(B[ix.index(o)]+B[ix.index(i)])/2; near=np.where((np.linalg.norm(P[F].mean(1)-c,axis=1)<.012)&(fn[:,2]>.75))[0]
    el=np.array([max(np.linalg.norm(P[F[k][a]]-P[F[k][b]]) for a,b in((0,1),(1,2),(2,0))) for k in near]); seed=near[el.argmax()]; got={seed}; vs=set(F[seed]); import heapq
    st=[(-(fn[seed]@fn[b_]),b_,e_,seed) for b_,e_ in nb[seed]]; heapq.heapify(st)
    while st:      # a capped polygon: every added face brings exactly one new corner
        k,b,e,a=heapq.heappop(st)
        if b in got or -k<np.cos(np.radians(LIM)): continue
        w=P[e[0]]-P[e[1]]; l=np.linalg.norm(w)      # only step across edges that run from lid to lid
        if l<.0012 or abs(w[1])/l<.6: continue
        new=[x for x in F[b] if x not in e][0]
        if new in vs: continue
        got.add(b); vs.add(new); [heapq.heappush(st,(-(fn[b]@fn[c_]),c_,e_,b)) for c_,e_ in nb[b]]
    g=np.array(sorted(got)); ed=Counter(tuple(sorted((t[a],t[b]))) for t in F[g] for a,b in((0,1),(1,2),(2,0))); lp=[e for e,n in ed.items() if n==1]
    nx=defaultdict(list); [ (nx[a].append(b),nx[b].append(a)) for a,b in lp]; s=[lp[0][0]]; 
    while True:
        q=[k for k in nx[s[-1]] if k not in s[-2:] ]; 
        if not q or q[0]==s[0]: break
        s.append(q[0])
        if len(s)>300: break
    print(name,'faces',len(g),'loop',len(lp),'ordered',len(s),'interior',len(set(F[g].ravel())-set(s)),'size mm',np.ptp(P[s],axis=0)*1000); out['cap_'+name]=g; out['loop_'+name]=np.array(s)
np.savez('lab/mhr_eyes.npz',**out)
import gl; from PIL import ImageDraw
ims=[]
for n in 'rl':
    s=out['loop_'+n]; at=P[s].mean(0); col=np.full((len(F)*3,3),.7); G=F.reshape(-1); cc=np.repeat(np.isin(np.arange(len(F)),out['cap_'+n]),3); col[cc]=[1,.3,.3]
    ims.append(gl.draw([gl.mesh(P[G],np.arange(len(G)).reshape(-1,3),c=col)],0,at,.02,(900,700)))
gl.sheet(ims,'o1.png')
