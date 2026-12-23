# A road wheel from measured outlines: one spoke traced on the face-on view, a dish profile, a lathe-turned barrel, tyre from its size marking.
# Local frame: a = metres outboard of the rim's outer lip (negative is inwards), then the wheel plane (p,q).
import numpy as np
from panels import mesh2d,evenc,curve,rnd,big,sg,so
from scipy.spatial import cKDTree
import shapely
def inside_by(poly):   # signed distance to an outline: positive inside, carrying on smoothly outside
    b=poly.boundary; shapely.prepare(poly)
    return lambda q:shapely.distance(shapely.points(q),b)*np.where(shapely.contains_xy(poly,q[:,0],q[:,1]),1,-1)
def lathe(prof,n=180,close=False,nprof=None):   # profile rows of (radius, a); angles go round the axle
    prof=np.asarray(prof,float); m=len(prof); t=np.linspace(0,2*np.pi,n,endpoint=False); R=prof[:,0][:,None]; A=np.repeat(prof[:,1][:,None],n,1); V=np.stack([A,R*np.cos(t),R*np.sin(t)],-1)
    d=np.gradient(prof,axis=0); nr,na=d[:,1],-d[:,0]; L=np.hypot(nr,na)+1e-12; nr,na=nr/L,na/L; N=np.stack([np.repeat(na[:,None],n,1),nr[:,None]*np.cos(t),nr[:,None]*np.sin(t)],-1)
    i,j=np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij'); a=(i*n+j).ravel(); b=(i*n+(j+1)%n).ravel(); F=np.concatenate([np.stack([a,b,a+n],1),np.stack([b,b+n,a+n],1)]); return V.reshape(-1,3),N.reshape(-1,3),F
def orient(m,out):   # out(V) gives the wanted outward direction
    V,N,F=m; g=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); 
    if (N*out(V)).sum()<0: N=-N
    if np.einsum('ij,ij->i',g,N[F[:,0]]).sum()<0: F=F[:,::-1]
    return V,N,F
def sharp(prof,r=.0012):   # keep corners crisp but not knife-edged
    p=[prof[0]]
    for a,b,c in zip(prof[:-2],prof[1:-1],prof[2:]):
        a,b,c=map(np.array,(a,b,c)); u=(a-b)/np.linalg.norm(a-b); v=(c-b)/np.linalg.norm(c-b); k=min(r,.4*np.linalg.norm(a-b),.4*np.linalg.norm(c-b)); p+=[b+u*k,b+(u+v)*k*.25,b+v*k]
    return np.array(p+[prof[-1]],float)
def relief(poly,height,cell=.0045,step=.004,wall=.045,draft=.10,top=None):   # a flat outline raised into a face, with walls going inwards
    ex=evenc(np.array(poly.exterior.coords)[:-1],step); H=[evenc(np.array(h.coords)[:-1],step) for h in poly.interiors]
    area=lambda p:.5*np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]); ex=ex if area(ex)>0 else ex[::-1]; H=[h if area(h)<0 else h[::-1] for h in H]
    P,T=mesh2d(ex,H,cell); f=lambda q:height(q); e=5e-4; a=f(P); g=np.stack([(f(P+[e,0])-f(P-[e,0]))/(2*e),(f(P+[0,e])-f(P-[0,e]))/(2*e)],1); N=np.c_[np.ones(len(P)),-g]; N/=np.linalg.norm(N,axis=1)[:,None]; V=np.c_[a,P]; out=[(V,N,T)]; s=0
    for B in [ex]+H:
        n=len(B); t=np.roll(B,-1,0)-np.roll(B,1,0); t/=np.linalg.norm(t,axis=1)[:,None]; o=np.stack([t[:,1],-t[:,0]],1); a0=a[s:s+n]; s+=n; rows=[]; nn=[]
        for d,w,k in ((0,0,.6),(.0012,.0009,.25),(wall*.5,.0009+draft*wall*.5,draft),(wall,.0009+draft*wall,draft)): rows.append(np.c_[a0-d,B+o*w]); nn.append(np.c_[np.full(n,k),o])
        Vv,Nn=np.vstack(rows),np.vstack(nn); Nn/=np.linalg.norm(Nn,axis=1)[:,None]; i,j=np.meshgrid(np.arange(3),np.arange(n),indexing='ij'); p=(i*n+j).ravel(); q=(i*n+(j+1)%n).ravel(); F=np.concatenate([np.stack([p,q,p+n],1),np.stack([q,q+n,p+n],1)]); gg=np.cross(Vv[F[:,1]]-Vv[F[:,0]],Vv[F[:,2]]-Vv[F[:,0]]); F=F if np.einsum('ij,ij->i',gg,Nn[F[:,0]]).sum()>0 else F[:,::-1]; out.append((Vv,Nn,F))
    return join(out)
def join(ms):
    V,N,F,k=[],[],[],0
    for v,n,f in ms: V.append(v); N.append(n); F.append(f+k); k+=len(v)
    return np.concatenate(V),np.concatenate(N),np.concatenate(F)
def turn(p,a): c,s=np.cos(a),np.sin(a); return p@np.array([[c,s],[-s,c]])
def twin_five(spoke,hole,n=5,R=.2885,lip=.2835,dish=((.02,.0458),(.08,.0408),(.14,.0273),(.20,.0114),(.285,.0))):
    """spoke, hole: one side's outline of a Y-shaped spoke and of the gap between its arms, along +p, in metres"""
    dr,dd=np.array(dish).T; D=lambda r:-np.interp(r,np.linspace(0,.3,200),np.convolve(np.pad(np.interp(np.linspace(0,.3,200),dr,dd),10,mode='edge'),np.ones(21)/21,'valid'))
    s=np.vstack([curve(spoke,60),]); y=np.vstack([s,(s[::-1]*[1,-1])]); h=curve(hole,60); h=np.vstack([h[::-1]*[1,-1],h[1:]])
    Y=sg.Polygon(np.vstack([y[:len(s)],[turn(np.array([[.40,0]]),np.arctan2(s[-1,1],s[-1,0]))[0]],[turn(np.array([[.40,0]]),-np.arctan2(s[-1,1],s[-1,0]))[0]],y[len(s):]])).buffer(0)
    G=sg.Polygon(np.vstack([h,h[-1:]*1.2,h[:1]*1.2])).buffer(0); Y=big(Y.difference(G))
    disc=sg.Point(0,0).buffer(R,128); ringp=disc.difference(sg.Point(0,0).buffer(lip,128)); rot=lambda p,a:shapely.affinity.rotate(p,np.degrees(a),origin=(0,0)); A=[2*np.pi*k/n for k in range(n)]
    one=[rot(Y.intersection(disc),a) for a in A]; face=so.unary_union(one+[ringp]).buffer(.0015).buffer(-.003).buffer(.0015); 
    sd=inside_by(face)
    sr,sw=np.hypot(*s.T),np.abs(s[:,1]); o=np.argsort(sr)
    def ridge(q):   # stems rise to a soft edge along their middle and flatten where the arms part
        r=np.hypot(*q.T); a=np.arctan2(q[:,1],q[:,0]); a=(a+np.pi/n)%(2*np.pi/n)-np.pi/n; t=np.abs(r*np.sin(a)); w=np.interp(r,sr[o],sw[o]); return .0105*np.clip(1-np.sqrt(t*t+.0012**2)/np.maximum(w,.004),0,1)*np.clip((.165-r)/.075,0,1)
    def height(q):   # the face follows the dish; stems carry a ridge, arms and lip are only softly crowned
        r=np.hypot(*q.T); d=sd(q); k=np.clip((.15-r)/.07,0,1); return D(r)+.0026*(1-np.exp(-np.maximum(d,-.001)/.0045))+ridge(q)
    faces=[relief(face,height,wall=.040)]
    # dark plates that close the outer end of the wide gaps
    wide=sg.Point(0,0).buffer(lip+.0005,128).difference(sg.Point(0,0).buffer(.2215,128)).difference(face.buffer(.0008)); plates=[]
    for g in wide.geoms:
        c=np.array(g.representative_point().coords)[0]; a=(np.arctan2(c[1],c[0])+np.pi/n)%(2*np.pi/n)-np.pi/n
        if abs(a)>np.pi/n*.6: plates.append(relief(rnd(g,.004),lambda q:D(np.hypot(*q.T))-.0045,wall=.03,cell=.008))
    hub=sg.Point(0,0).buffer(.030,64)
    lobes=so.unary_union([hub]+[rot(sg.LineString([(0,0),(.066,0)]).buffer(.0165),a+np.pi/n) for a in A]).buffer(.006).buffer(-.012).buffer(.006).difference(face.buffer(.0012)); cap=relief(big(lobes),lambda q:-.0445-.10*np.clip(np.hypot(*q.T)-.03,0,None)**1.0,wall=.03,cell=.006)
    return faces,plates,[cap]
def barrel(R=.2885,width=.254,depth0=.0):   # rim seen through the spokes: lip, outer bead seat, drop centre, inner lip
    p=[(R+.0005,-.006),(R-.001,-.001),(R-.006,-.0005),(R-.0085,-.004),(.2665,-.018),(.2645,-.040),(.249,-.058),(.247,-.105),(.2575,-.125),(.2610,-width+.03),(.2665,-width+.012),(.2790,-width+.004),(.283,-width)]
    return lathe(sharp(p,.004),144)
def tyre(section,aspect,rim_in,rim_w,a0,OD=None,pitches=60):
    """from the size marking: section width mm, aspect %, rim inches. a0 = a of the tyre's middle plane. The grid itself leans with the tread cuts, so their edges stay clean."""
    from scipy.interpolate import PchipInterpolator as P
    W=section/1000; h=W*aspect/100; rb=rim_in*.0254/2; R=OD/2 if OD else rb+h; hw=W/2; tw=W*.455
    s=np.array([(rb+.004,rim_w/2-.004),(rb+.012,rim_w/2+.0045),(rb+.018,rim_w/2+.0065),(rb+.024,rim_w/2+.0050),(rb+.030,rim_w/2+.0045),(rb+h*.48,hw),(rb+h*.62,hw-.0008),(rb+h*.76,hw-.0045),(rb+h*.86,hw-.0095),(R-.0085,tw+.0065),(R-.0035,tw-.002)])
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s,axis=0),axis=1))]; ts=np.r_[np.linspace(0,t[4],9)[:-1],np.linspace(t[4],t[8],6)[:-1],np.linspace(t[8],t[-1],7)]; S=np.stack([P(t,s[:,0])(ts),P(t,s[:,1])(ts)],1)
    G=[(-.62,.0055),(-.22,.0075),(.22,.0075),(.62,.0055)]; g=.0008; X=[]
    for c,w in G: X+=[c*tw-w-g,c*tw-w,c*tw+w,c*tw+w+g]
    rib=[(-1,-.62),(-.62,-.22),(-.22,.22),(.22,.62),(.62,1)]
    for (l,r) in rib: lo=l*tw+(.0063 if l>-1 else .004)+.0025; hi=r*tw-(.0063 if r<1 else .004)-.0025; X+=list(np.linspace(lo,hi,4))
    b=np.array(sorted(X)); gd=np.zeros(len(b))
    for c,w in G: gd=np.maximum(gd,np.where(np.abs(b-c*tw)<=w+1e-6,.0068,0))
    tr=np.stack([R-.0035*(np.abs(b)/tw)**3-gd,b],1)[::-1]; prof=np.vstack([S,tr,S[::-1]*[1,-1]]); m=len(prof); x=np.clip(prof[:,1]/tw,-1,1); r=prof[:,0]
    pit=2*np.pi/pitches; e,w=.0007/R,.0050/R; base=np.r_[0,e,w-e,w,w+(pit-w)*np.array([.33,.67])]; th=(np.arange(pitches)[:,None]*pit+base).ravel(); n=len(th); ss=np.clip((.2-x)/.4,0,1); lean=np.sign(x)*np.abs(x)**1.6*.10+.5*pit*ss*ss*(3-2*ss)
    TH=th[None]+lean[:,None]; low=np.tile(np.array([0,1,1,0,0,0.]),pitches); depth=np.where((np.abs(x)>.66)&(r>R-.013),.0050,np.where((np.abs(x)>.40)&(np.abs(x)<.58)&(gd_:=np.isin(np.arange(m),np.arange(len(S),len(S)+len(tr)))),.0040,0)); rad=np.clip(r[:,None]-depth[:,None]*low[None],0,None); rad=np.minimum(rad,r[:,None])
    V=np.stack([np.repeat(prof[:,1][:,None],n,1),rad*np.cos(TH),rad*np.sin(TH)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij'); a=(i*n+j).ravel(); c=(i*n+(j+1)%n).ravel(); F=np.concatenate([np.stack([a,c,a+n],1),np.stack([c,c+n,a+n],1)])
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V); [np.add.at(N,F[:,k],fn) for k in range(3)]; N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
    return V+[a0,0,0],N,F
def disc(r=.1775,a=-.105,t=.032):
    p=[(.075,a+.030),(.078,a+.030),(.094,a+.028),(.098,a+.002),(.102,a),(r,a),(r,a-.012),(r-.004,a-.013),(r-.004,a-.019),(r,a-.020),(r,a-t),(.10,a-t)]; return lathe(sharp(p,.001),120)
def caliper(r0=.108,r1=.186,ang=.50,a=-.066,t=.085,mid=0.):   # a rounded monobloc over the disc's edge
    P=sg.Polygon([(r*np.cos(x),r*np.sin(x)) for r,x in [(r1,x) for x in np.linspace(-ang,ang,16)]+[(r0,x) for x in np.linspace(ang*.92,-ang*.92,12)]]).buffer(-.008).buffer(.008); P=shapely.affinity.rotate(P,np.degrees(mid),origin=(0,0)); sd=inside_by(P)
    return relief(P,lambda q:a+.010*(1-np.exp(-np.maximum(sd(q),-.002)/.008))-.004*(np.hypot(*q.T)>r1-.014),wall=t,cell=.006,draft=.02)
SC=.30/700; pt=lambda L:np.array(L,float)*SC
SPOKE=pt([(78,12),(84,18),(160,30),(235,41),(300,53),(345,72),(385,104),(430,148),(490,205),(595,290),(640,322)]); HOLE=pt([(358,0),(364,26),(388,56),(430,88),(485,117),(620,176),(660,192)])
def wheel(front=True):
    W=(255,35) if front else (275,35); rw=.2413 if front else .2667; faces,plates,cap=twin_five(SPOKE,HOLE); lip=rw/2+.0085   # a of the wheel's middle plane is -lip
    return dict(rim=join(faces+[orient(barrel(width=rw+.017),lambda V:-np.c_[V[:,0]*0,V[:,1:]])]),plate=join(plates+cap),rubber=orient(tyre(*W,21,rw,-lip,OD=.712 if front else .726),lambda V:np.c_[V[:,0]*0+0,V[:,1:]]),disc=orient(disc(.1775 if front else .1675),lambda V:np.c_[V[:,0]*0+1,V[:,1:]]),caliper=caliper(*((.108,.186,.50) if front else (.112,.176,.36)),mid=0.)),lip
if __name__=='__main__':
    d={}; w,lip=wheel(True)
    for k,(V,N,F) in w.items(): d[f"{dict(plate='black',disc='metal',caliper='red').get(k,k)}.{k}_v"],d[f"{dict(plate='black',disc='metal',caliper='red').get(k,k)}.{k}_n"],d[f"{dict(plate='black',disc='metal',caliper='red').get(k,k)}.{k}_f"]=V*[-1,1,1],N*[-1,1,1],F[:,::-1]; print(k,len(F))
    np.savez('wheel.npz',**d)
