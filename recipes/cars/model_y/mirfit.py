"""The mirror's head from its outlines. Every short piece of outline gives a plane that touches the body; the body's
support function (how far it reaches in each direction) is the smoothest one that meets all those planes."""
import json,numpy as np,scipy.sparse as sp; from scipy.sparse.linalg import spsolve; from scipy.optimize import least_squares,minimize; from scipy.spatial.transform import Rotation as R; from scipy.interpolate import PchipInterpolator as PI
J=json.load(open('joint.json'))
def tile(v,x,y,z,hm):
    c=np.array(J['cams'][v]); Y=R.from_rotvec(c[:3]).apply(np.array([x,y,z])-c[3:6]); g=Y[:2]/Y[2]*np.exp(c[6])+c[7:9]; a=hm*np.exp(c[6])/Y[2]; return lambda q:(np.asarray(q,float)-[500,375])*a/500+g
def rays(v,px):
    c=np.array(J['cams'][v]); d=(px-c[7:9])/np.exp(c[6]); u=d.copy()
    for _ in range(8): u=d/(1+c[9]*(u**2).sum(1))[:,None]
    r=R.from_rotvec(c[:3]).inv().apply(np.c_[u,np.ones(len(u))]); return c[3:6],r/np.linalg.norm(r,axis=1)[:,None]
A=(-.95,1.10,-.74,.17); B=(.95,1.10,-.74,.17); C=(-.95,1.10,-.64,.17); D=(-1.0,1.10,-.76,.2); E=(-1.0,1.10,-.72,.2)
HEAD=[('044',A,[(168,470),(170,330),(174,200),(178,130),(188,104),(205,97),(245,100),(310,118),(380,145),(430,170),(470,198),(486,210)]),('044',A,[(500,250),(525,295),(545,345),(558,400),(566,440)]),
('056',A,[(230,455),(228,330),(229,200),(234,140),(243,110),(262,97),(300,95),(350,102),(420,120),(500,147),(560,175),(600,202)]),('056',A,[(622,240),(650,290),(675,350),(690,400),(694,425)]),
('056',B,[(832,235),(831,180),(829,130),(823,113),(805,107),(770,110),(720,122),(660,147),(600,182),(550,220),(527,241)]),('056',B,[(535,255),(518,285),(495,330),(475,385),(455,440),(447,475)]),
('058',A,[(306,455),(306,400),(305,250),(306,170),(311,138),(325,120),(360,112),(420,115),(500,130),(580,155),(650,190),(700,220)]),('058',A,[(712,240),(735,280),(760,330),(780,390),(792,430)]),
('058',B,[(820,115),(770,128),(710,152),(650,190),(600,222),(570,245)]),('058',B,[(580,262),(555,310),(530,360),(505,415),(485,465)]),
('060',A,[(405,460),(405,380),(408,250),(413,180),(420,130),(435,108),(460,100),(510,103),(590,115),(680,140),(760,170),(820,198),(853,224)]),('060',A,[(864,234),(885,290),(905,345),(925,400),(939,430)]),
('103',A,[(410,465),(407,400),(407,250),(410,170),(418,135),(432,117),(455,112),(520,117),(610,132),(700,157),(780,193),(830,222)]),('103',A,[(862,245),(885,300),(910,360),(930,410),(936,428)]),
('062',C,[(198,475),(198,400),(200,320),(212,240),(226,190),(243,155),(265,130),(290,120),(330,119),(400,124),(500,138),(590,157),(660,178),(700,198),(735,232)]),
('045',C,[(191,455),(195,380),(203,300),(212,240),(226,196),(245,155),(270,132),(300,124),(350,125),(450,136),(550,155),(630,175),(680,195),(715,218),(742,242)]),
('046',B,[(198,480),(200,430),(203,330),(207,220),(212,170),(222,148),(260,150),(310,160),(370,183),(430,215),(480,250),(500,270)]),('046',B,[(494,290),(507,330),(530,380),(550,430),(565,480),(570,498)]),
('048',B,[(191,500),(193,420),(200,300),(200,180),(206,144),(250,142),(310,155),(370,178),(430,210),(480,243),(500,261)]),('048',B,[(500,280),(520,330),(540,390),(560,440),(567,488)]),
('050',B,[(169,480),(171,430),(175,350),(180,250),(182,160),(186,138),(230,140),(290,155),(350,185),(410,215),(460,245),(487,268)]),('050',B,[(492,290),(515,330),(535,380),(548,430),(555,480)]),
('104',A,[(850,455),(848,350),(843,280),(838,200),(830,145),(818,119),(760,122),(690,135),(620,165),(560,205),(514,247)]),('104',A,[(515,262),(500,290),(480,335),(462,390),(445,435),(439,465)])]
OPEN=[('102',D,[(345,450),(357,400),(368,360),(385,300),(400,245),(415,215),(440,180),(480,148),(520,136),(560,137),(640,148),(740,172),(820,195),(870,215),(900,240),(920,265)]),('102',D,[(920,270),(935,310),(955,350),(975,400),(983,425)]),
('101',E,[(1018-1000,395),(30,350),(60,270),(100,190),(150,140),(200,115),(300,85),(400,70),(450,67),(478,75),(495,95)])]
def planes(T):
    O,Nn,S=[],[],[]
    for v,t,q in T:
        q=np.array(q,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; n=max(4,int(s[-1]/14)); x=(np.arange(n)+.5)/n*s[-1]; f=PI(s,q); a,b=f(np.maximum(x-5,0)),f(np.minimum(x+5,s[-1])); T_=tile(v,*t); o,ra=rays(v,T_(a)); _,rb=rays(v,T_(b)); _,rm=rays(v,T_(f(x))); N=np.cross(ra,rb); N/=np.linalg.norm(N,axis=1)[:,None]; N-=(N*rm).sum(1)[:,None]*rm; N/=np.linalg.norm(N,axis=1)[:,None]
        if t[0]>0: o=o*[-1,1,1]; N=N*[-1,1,1]
        O.append(np.tile(o,(n,1))); Nn.append(N); S+=[v]*n
    return np.vstack(O),np.vstack(Nn),np.array(S)
def ico(k):
    p=(1+5**.5)/2; V=np.array([[-1,p,0],[1,p,0],[-1,-p,0],[1,-p,0],[0,-1,p],[0,1,p],[0,-1,-p],[0,1,-p],[p,0,-1],[p,0,1],[-p,0,-1],[-p,0,1]],float); F=np.array([[0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],[1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],[3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],[4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]]); V/=np.linalg.norm(V[0])
    for _ in range(k):
        V=list(V); m={}
        def mid(a,b):
            q=(min(a,b),max(a,b))
            if q not in m: w=V[a]+V[b]; V.append(w/np.linalg.norm(w)); m[q]=len(V)-1
            return m[q]
        F=np.array([t for a,b,c in F for t in ((a,mid(a,b),mid(a,c)),(b,mid(b,c),mid(a,b)),(c,mid(a,c),mid(b,c)),(mid(a,b),mid(b,c),mid(a,c)))]); V=np.array(V)
    return V,F
SV,SF=ico(4); n_=len(SV)
def lap():
    I,J_,W=[],[],[]; M=np.zeros(n_)
    for k in range(3):
        a,b,c=SF[:,k],SF[:,(k+1)%3],SF[:,(k+2)%3]; u,w=SV[a]-SV[c],SV[b]-SV[c]; cr=np.linalg.norm(np.cross(u,w),axis=1); ct=(u*w).sum(1)/cr/2; I+=[a,b]; J_+=[b,a]; W+=[ct,ct]; np.add.at(M,a,cr/6)
    W=sp.csr_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J_))),(n_,n_)); return sp.diags(1/M)@(W-sp.diags(np.asarray(W.sum(1)).ravel())),M
LAP,MS=lap(); K=LAP+2*sp.eye(n_); G=sp.diags(np.sqrt(MS))@K; from scipy.spatial import cKDTree; ST=cKDTree(SV); SC=cKDTree(SV[SF].mean(1))
def bary(N):
    _,c=SC.query(N,k=6); r=np.zeros((len(N),3)); f=np.zeros(len(N),int); best=np.full(len(N),-9.)
    for j in range(6):
        T=SV[SF[c[:,j]]].transpose(0,2,1); w=np.linalg.solve(T,N[...,None])[...,0]; m=w.min(1)>best; best[m]=w.min(1)[m]; r[m]=w[m]; f[m]=c[m,j]
    return sp.csr_matrix((r.ravel(),(np.repeat(np.arange(len(N)),3),SF[f].ravel())),(len(N),n_))   # not renormalised: h is homogeneous of degree one
CT=np.array([-.915,1.105,-.655])
NEARV=('044','056','058','060','062','045')   # one car, one side, cameras set on this very corner; the others may be up to 3 cm off here
def fit(O,N,S,lam=1e-3,it=8,slack=.004):
    """slack: how far each photo as a whole may be off, metres"""
    d=((O-CT)*N).sum(1); N=N*np.sign(d)[:,None]; d=np.abs(d); vs=list(dict.fromkeys(S)); ix=np.array([vs.index(q) for q in S]); m=len(d); Tm=sp.csr_matrix((N.ravel(),(np.repeat(np.arange(m),3),(ix[:,None]*3+np.arange(3)).ravel())),(m,3*len(vs)))
    A_=sp.hstack([bary(N),Tm]).tocsr(); w=np.ones(m); neg=np.zeros(n_); z=sp.csr_matrix((3*len(vs),)*2)
    for _ in range(it):
        W=sp.diags(w); H=lam*(G.T@G)
        if neg.any(): H=H+K.T@sp.diags(neg*MS*30*lam)@K
        Q=A_.T@W@A_+sp.block_diag([H,sp.diags(np.repeat([(.001/(slack if v in NEARV else .02))**2*20 for v in vs],3))]); x=spsolve(Q.tocsc(),A_.T@(w*d)); r=A_@x-d; h=x[:n_]; k=K@h; neg=np.where(k<0,neg*2+1,0); w=1/np.maximum(1,np.abs(r)/.0015)
    return h,r,w,{v:x[n_+3*i:n_+3*i+3] for i,v in enumerate(vs)}
def radial(h,dirs,chunk=400):
    out=[]
    for i in range(0,len(dirs),chunk): q=dirs[i:i+chunk]@SV.T; out.append(np.where(q>.02,h/np.maximum(q,.02),9).min(1))
    return np.concatenate(out)
if __name__=='__main__':
    O,N,S=planes(HEAD); S=np.array([v+('R' if o[0]*CT[0]<0 else '') for v,o in zip(S,O)])
    import sys
    for lam in (1e-2,1e-3,3e-4):
        h,r,w,t=fit(O,N,S,lam); print(lam,'rms mm',round(1e3*np.sqrt((r**2).mean()),2),'neg',int(((K@h)<-1e-3).sum()))
        for v in t: q=r[S==v]*1e3; print('  ',v,'shift',(t[v]*1e3).round(1).tolist(),'worst',np.abs(q).max().round(1),'at',int(np.abs(q).argmax()),'/',len(q),'all',q.round(0).astype(int).tolist())
