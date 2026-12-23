"""Sewn upholstery. A cover is a flat pattern (roughly in metres) mapped onto a body; seams cut it into panels,
each panel is puffed up from its seams, and thread follows the seams that carry it."""
from geo import *
from scipy.spatial import cKDTree
from shapely.ops import polygonize, unary_union
def curve(P,n=160): return even(A(P,float),n)
def side(C,d):   # a line in the pattern moved sideways
    t=nrm(np.gradient(C,axis=0)); return C+np.c_[-t[:,1],t[:,0]]*d
class Cover:
    def __init__(s,outline,place,seams,puff=.004,width=.016,groove=.0025,h=.007):
        """seams: list of dict(line=[k,2], twin=offset of thread rows or 0, soft=scale of the groove)"""
        s.place,s.puff,s.width,s.groove,s.h=place,puff,width,groove,h; s.outline=outline; s.seams=seams
        P=[];K=[]
        for q in seams: L=place(even(q['line'],400,False)); P.append(L); K.append(np.full(len(L),q.get('soft',1.)))
        s.tree=cKDTree(np.vstack(P)); s.k=np.concatenate(K); s.flip=1.
    def raw_n(s,p,e=.0015):
        a=s.place(p+[e,0])-s.place(p-[e,0]); b=s.place(p+[0,e])-s.place(p-[0,e]); return nrm(np.cross(a,b))*s.flip
    def at(s,p):
        q=s.place(p); d,i=s.tree.query(q,k=6); w=1/(d+1e-5)**3; k=(s.k[i]*w).sum(1)/w.sum(1); d=d[:,0]
        up=s.puff*(1-np.exp(-(d/s.width)**1.3))-s.groove*np.exp(-(d/.0032)**2)*k-s.puff*(1-k)*0; return q+s.raw_n(p)*up[:,None]
    def n(s,p,e=.0012):
        a=s.at(p+[e,0])-s.at(p-[e,0]); b=s.at(p+[0,e])-s.at(p-[0,e]); return nrm(np.cross(a,b))*s.flip
    def face(s,p,toward): s.flip=1.; s.flip=1. if ((A(toward,float)-s.place(p))*s.raw_n(p)).sum()>0 else -1.; return s
    def panels(s):
        L=[sg.LineString(q['line']) for q in s.seams]; L=[l.intersection(s.outline.buffer(1e-6)) for l in L]
        return [p for p in polygonize(unary_union([s.outline.exterior]+L)) if p.area>2e-5]
    def mesh(s,poly):
        big=shapely.segmentize(poly,s.h); R=A(big.exterior.coords)[:-1]
        # a finer row beside every edge so the seam reads as a tuck, then the lattice
        rows=[R]
        for d in(.0022,.005,.0095):
            g=poly.buffer(-d)
            for q in (g.geoms if hasattr(g,'geoms') else [g]):
                if q.is_empty: continue
                n=max(8,int(q.exterior.length/s.h)); rows.append(A([q.exterior.interpolate(i/n,normalized=True).coords[0] for i in range(n)]))
        x0,y0,x1,y1=poly.bounds; h=s.h*1.25; g=np.stack(np.meshgrid(np.arange(x0,x1,h),np.arange(y0,y1,h*.87)),-1); g[1::2,:,0]+=h/2; g=g.reshape(-1,2); inn=poly.buffer(-.0095-h*.5); g=g[shapely.contains_xy(inn,g[:,0],g[:,1])] if not inn.is_empty else g[:0]
        from scipy.spatial import Delaunay
        v=np.vstack(rows+[g]); t=Delaunay(v).simplices; c=v[t].mean(1); t=t[shapely.contains_xy(big.buffer(1e-7),c[:,0],c[:,1])]
        P=s.at(v); N=s.n(v); fn=np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]]); bad=(fn*N[t].mean(1)).sum(1)<0; t[bad]=t[bad][:,::-1]; ar=np.linalg.norm(fn,axis=1); t=t[ar>1e-11]; return P,N,t,v
    def thread(s,**k):
        M=[]
        for q in s.seams:
            for d in ([] if not q.get('twin') else q['twin'] if np.iterable(q['twin']) else (q['twin'],-q['twin'])):
                L=side(even(q['line'],500,False),d); L=L[shapely.contains_xy(s.outline.buffer(-.002),L[:,0],L[:,1])]
                if len(L)>20: M.append(stitches(s.at(L),s.n(L),**k))
        return join(*M) if M else None
