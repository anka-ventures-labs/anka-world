"""How much of a closed sky level ground gets under and beside a vehicle, traced with embreex: python3 dark_true.py ASSETS OUT KIND/NAME...

Writes OUT/under_NAME.npz with E over xs and zs, a tenth of a metre apart, for dark_traced.py and dark_fit.py."""
import io,json,numpy as np,trimesh,sys
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
A=sys.argv[1].rstrip('/')+'/' if __name__=='__main__' else ''
R=np.random.default_rng(4)
def mesh(c):
    s=trimesh.load(io.BytesIO(open(f'{A}{c}/far.glb.bin','rb').read()),file_type='glb'); V=[];F=[];n=0
    for name in s.graph.nodes_geometry:
        t,g=s.graph[name]; m=s.geometry[g]; v=trimesh.transform_points(m.vertices,t); V.append(v); F.append(m.faces+n); n+=len(v)
    return np.vstack(V),np.vstack(F)
def light(c,xs,zs,N=1024):
    """share of an overcast sky that level ground gets at each x (rows of zs) beside and below the vehicle"""
    V,F=mesh(c); sc=rs.EmbreeScene(); TriangleMesh(sc,V[F].astype(np.float32))
    u=(np.arange(N)+.5)/N; g=(np.arange(N)*0.61803398875)%1; r=np.sqrt(u); d=np.column_stack([r*np.cos(2*np.pi*g),np.sqrt(1-u),r*np.sin(2*np.pi*g)]).astype(np.float32); w=(1+2*d[:,1])/3*9/7
    out=np.zeros((len(zs),len(xs)))
    for i,z in enumerate(zs):
        for k,x in enumerate(xs):
            o=np.tile(np.array([x,0.004,z],np.float32),(N,1)); hit=sc.run(o,d,query='OCCLUDED'); out[i,k]=(w*(hit==-1 if hit.min()<0 else hit==0)).mean()
    return out,V
if __name__=='__main__':
    for c in sys.argv[3:]:
        V,F=mesh(c); L=json.load(open(A+c+'/sheet.json'))['size']; xs=np.arange(0,L[1]/2+1.61,0.1); zs=np.arange(-L[0]/2-1.6,L[0]/2+1.61,0.1)
        E,_=light(c,xs,zs); np.savez(f'{sys.argv[2]}/under_{c.split("/")[-1]}.npz',E=E,xs=xs,zs=zs)
        # clearance: lowest of the body away from the wheels
        q=V[(abs(V[:,0])<L[1]*0.25)]; print(c,'y min',V[:,1].min().round(3),'clearance (5%)',np.percentile(q[q[:,1]<0.8][:,1],[1,5,20]).round(3),'ends',V[:,2].min().round(2),V[:,2].max().round(2))
        mid=np.argmin(abs(zs)); print('  across at the middle ',' '.join('%.2f'%e for e in E[mid])); print('  along the middle     ',' '.join('%.2f'%e for e in E[:,0][::3])); print('  behind, from the end ',[ (round(z-L[0]/2,1),round(E[np.argmin(abs(zs-z)),0],2)) for z in L[0]/2+np.array([-1,-.6,-.4,-.2,0,.2,.4,.8,1.2])])
