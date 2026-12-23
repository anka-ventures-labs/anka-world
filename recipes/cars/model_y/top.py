from body import *
def poly(pts,n=60):
    p=np.array(pts,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; f=PchipInterpolator(s,p); return f(np.linspace(0,s[-1],n))
S=[-1.105,-.80,-.076,1.316,1.66,2.0,2.3]
def by(P,s,a,b):  # walk along P by arc length as s goes a..b
    P=resample(P,200); t=np.clip((s-a)/(b-a),0,1)*199; i=np.clip(t.astype(int),0,198); w=(t-i)[:,None]; return P[i]*(1-w)+P[i+1]*w
hg=T['hg_side']; tl5=tt[int(ii*399)]; cc=T['cowl_c'][-1]; rs=T['roof_seam'][-1]; hl=T['hg_low'][-1]; tc=T['tl_top'][-1]
centre=poly([cc,(0,1.24,-.93),(0,1.38,-.6),(0,1.505,-.25),(0,1.585,.1),(0,1.605,.4),(0,1.58,.85),rs])
def pick(s,*parts):
    out=np.zeros((len(s),3))
    for P,a,b in parts: k=(s>=a-1e-9)&(s<=b+1e-9); out[k]=by(P,s[k],a,b)
    return out
belt=T.get('belt',T['dlo_low'])
FOOT=T.get('under',np.array([cow,df]))
_c=T['cowl_c']; _b=int(np.argmin(np.linalg.norm(_c-T['bonnet_gap'][-1],axis=1))); FRONT=lambda v:np.where((v<.5)[:,None],by(_c[:_b+1],v,0,.5),by(_c[_b:],v,.5,1.))   # the front edge keeps step with the glass edge, which runs along v=.5
FOOTB=np.vstack([FRONT(np.array([.35])),T['foot']]) if 'foot' in T else None
def tent0(u,w):
    A=pick(u,(FOOT,S[0],S[1]),(belt,S[1],S[4]),(T['hatch_gap'],S[4],S[6])); C=pick(u,(T['ws_side'],S[0],S[2]),(T['roof_side'],S[2],S[3]),(hg,S[3],S[5]),(np.array([hg[-1],tl5]),S[5],S[6]))
    B=(A*.4+C*.6)+0; k=(u>S[1])&(u<S[4]); _w=np.clip((S[4]-u[k])/.7,0,1); _w=(_w*_w*(3-2*_w))[:,None]; B[k]=B[k]*(1-_w)+by(T['dlo_up'],u[k],S[1],S[4])*_w;   # the window line runs into the lower edge at its rear corner, so the sheet's own lines have to let go of it before then
    k=u<=S[1]
    if 'foot' in T and k.any(): B[k]=by(FOOTB,u[k],S[0],S[1])   # ahead of the window the gap between wing and pillar runs along v=.35
    D=pick(u,(centre,S[0],S[3]),(poly([rs,(0,1.40,1.75),hl]),S[3],S[5]),(np.array([hl,tc]),S[5],S[6]))
    L=np.stack([A,B,C,D]); VS=np.array([0,.35,.5,1.]); m=np.clip(np.searchsorted(VS,w,side='right')-1,0,2); t=((w-VS[m])/(VS[m+1]-VS[m]))[:,None]; r=np.arange(len(u)); return L[m,r]*(1-t)+L[m+1,r]*t
tent_soft=lambda u,w:9*(1-.7*np.exp(-((w-.42)/.13)**2))*(1-.7*np.exp(-((u-2.15)/.12)**2))*(1-.6*np.exp(-((u+1.0)/.15)**2)*np.exp(-(w/.3)**2))*(1-.93*np.exp(-((u-1.66)/.10)**2)*np.exp(-(w/.22)**2))
tent=Sheet(dens(S[0],2.3,.13,(-1.0,.03,.10),(1.66,.03,.05),(2.1,.05,.1)),dens(0,1,.12,(0,.05,.1),(.35,.05,.05),(.5,.05,.04)),tent0,240,90,tent_soft); tent.sign=1
TC=dict(dlo_up=5,ws_side=15,roof_side=1,hg_side=1,roof_seam=1,hg_low=1)
def glass(s,add,plane,point,it):   # side glass is a shallow cylinder: it has to slide down inside the door
    meet(band,T['hatch_gap'])(s,add,plane,point,it); skin(s,add,plane,point,it); lo,up=T['dlo_low'],T['dlo_up']; X=[]
    for z in np.linspace(-.87,1.6,60):
        a=np.array([np.interp(z,lo[:,2],lo[:,i]) for i in range(3)]); o=np.argsort(up[:,2]); b=np.array([np.interp(z,up[o,2],up[o,i]) for i in range(3)]); h=np.linalg.norm(b-a); n=np.array([-(b-a)[1],(b-a)[0],0])/(h+1e-9)
        for t in (.15,.35,.5,.65,.85): X.append(a+(b-a)*t+n*(t*(1-t)*h*h/(2*1.9)))
    X=np.array(X); u,v,d=s.foot(X); N=s.frame(u,v)[2]; plane(u,v,X,N,9.)
    # behind the window corner the lower edge turns from rising to falling; without this the sheet's cross lines double back there. Only their progress up the pillar is held, not its height.
    a,b=np.meshgrid(np.linspace(1.5,2.0,26),(.02,.05,.09,.14,.2,.27),indexing='ij'); a,b=a.ravel(),b.ravel(); lo_=tent0(a,b*0); L=np.linalg.norm(tent0(a,b*0+.5)-lo_,axis=1); E=sum(np.where(np.abs(k)<9,1,0)*(tent0(a+k+.01,b*0)-tent0(a+k-.01,b*0)) for k in np.linspace(-.22,.22,23)); E/=np.linalg.norm(E,axis=1)[:,None]
    q0,q1,_=band.foot(lo_); D=np.cross(E,band.frame(q0,q1)[2]); D*=np.sign(D[:,1:2]); D/=np.linalg.norm(D,axis=1)[:,None]; plane(a,b,lo_+D*(L*.4*b/.35)[:,None],D,12.)
def flank(s,add,plane,point,it):   # the bonnet's edge lies level with the strip beside it
    if 'crease' not in T: return meet(band,T['hood_seam'],3.)(s,add,plane,point,it)
    if it<2: return
    K=resample(T['bonnet_gap'],80); C=T['crease']; k=(K[:,2]>-1.85)&(K[:,2]<-1.1); K=K[k]; c=np.stack([np.interp(K[:,2],C[:,2],C[:,i]) for i in range(3)],1); N=np.cross(np.gradient(K,axis=0),c-K); N/=np.linalg.norm(N,axis=1)[:,None]; a,b,_=s.foot(K); g=kr(rows(s.tu,a),rows(s.tv,b,1)); L=np.linalg.norm(g@s.C,axis=1); add(sp.hstack([sp.diags(N[:,i]/L)@g for i in range(3)]),0,2.)
def skin(s,add,plane,point,it):   # below the gap the pillar's sheet is the wing
    if 'skin' not in T: return
    for v,w,e in((.35,60.,S[1]),(.5,25.,S[1]+.3),(.175,6.,S[1])): q=np.linspace(S[0],e,40); point(q,0*q+v,tent0(q,0*q+v),w)   # hold the lines' progress too, or the sheet slides along itself and folds
    X=np.array(T['skin']); u,v,_=band.foot(X); N=band.frame(u,v)[2]; a,b,_=s.foot(X); plane(a,b,X,N,40.); g=T['foot']; a,b,_=s.foot(g); plane(a,b,g,band.frame(*band.foot(g)[:2])[2],60.); meet(band,g[5:-3],14.)(s,add,plane,point,it)
def both(*f): return lambda *a:[q(*a) for q in f]
def fitall(sm,rounds=8,verbose=True):
    O=outlines(); P=None; band.grid()
    def spots(s,add,plane,point,it):   # single points of the side seen in both sharp photos
        X=np.array([v for k,v in PAIRS.get('points',{}).items() if not k.startswith('foot')]); u,v,d=s.foot(X); plane(u,v,X,s.frame(u,v)[2],40.)
    solve(band,BC,tops(),sym_u0=[idx(band,'u0'),idx(band,'u1')],O=O,pts=P,smooth=sm,rounds=rounds,verbose=verbose,extra=spots if PAIRS else None)
    solve(tent,TC,tb(),sym_u0=[idx(tent,'v1')],O=O,pts=P,smooth=sm,extra=glass,rounds=rounds,verbose=verbose)
    solve(hood,{},hb(),sym_u0=[idx(hood,'v1')],O=O,pts=P,smooth=sm*4,extra=flank,rounds=rounds,verbose=verbose)
def save():
    np.savez('band.npz',C=band.C); np.savez('top.npz',tent=tent.C,hood=hood.C,ts=tent.sign,hs=hood.sign)
def tb():
    s=np.linspace(S[0],S[6],140); w0=np.zeros(140); X=pick(s,(FOOT,S[0],S[1]),(belt,S[1],S[4]),(T['hatch_gap'],S[4],S[6])); out=[(s,w0,X,1.+3*np.exp(-((s-S[4])/.12)**2))]
    v=np.linspace(0,1,40); c=resample(T['cowl_c'],200); out.append((np.full(40,S[0]),v,FRONT(v),.7)); q=resample(tt[int(ih*399):],200); out.append((np.full(40,S[6]),v,q[(v*199).astype(int)],1.)); return out
h2=T.get('bonnet_gap',T['hood_seam']); cowl_h=T.get('cowl_h',T['cowl_c'])
def hood0(u,w):
    A=by(h2,u,0,1); B=by(poly([T['bar_top'][-1],(0,.83,-2.1),(0,.95,-1.75),(0,1.04,-1.4),cc]),u,0,1); t=w[:,None]; X=A*(1-t)+B*t; X[:,1]+=.03*np.sin(np.pi*np.clip(w,0,1))*np.sin(np.pi*u); return X
hood=Sheet(dens(0,1,.09),dens(0,1,.12,(0,.05,.02)),hood0,140,80); hood.sign=1
def hb():
    s=np.linspace(0,1,120); v=np.linspace(0,1,50); a=resample(T['bar_top'],200); c=resample(cowl_h,200); k=(v*199).astype(int); return [(s,s*0,by(h2,s,0,1),1.),(v*0,v,a[k],1.),(v*0+1,v,c[k],1.)]
def meet(other,curve,w=6.):   # share the neighbour's tangent plane along a common line
    def f(s,add,plane,point,it):
        if it<2: return
        X=resample(curve,80); u,v,_=other.foot(X); N=other.frame(u,v)[2]; a,b,_=s.foot(X); g=kr(rows(s.tu,a),rows(s.tv,b,1)); L=np.linalg.norm(g@s.C,axis=1)
        add(sp.hstack([sp.diags(N[:,i]/L)@g for i in range(3)]),0,w)
    return f
band.grid()
for _s in (tent,hood):
    _s.grid()
    if _s.N[_s.shape[0]//2*_s.shape[1]+50][1]<0: _s.sign=-1
if __name__=='__main__' and len(sys.argv)>1:
    fitall(float(sys.argv[1])); save(); print('roof top',tent.P[:,1].max().round(4)); sys.exit()
if __name__=='__main__':
    t=time.time(); O=outlines(); P=sfm(); z=np.load('band.npz'); band.C=z['C']; band.grid()
    for s in (tent,hood): s.grid(); print('normal check',s.N[s.shape[0]//2*s.shape[1]+s.shape[1]//2].round(2))
    if tent.N[tent.shape[0]//2*tent.shape[1]+60][1]<0: tent.sign=-1
    if hood.N[hood.shape[0]//2*hood.shape[1]+40][1]<0: hood.sign=-1
    solve(tent,TC,tb(),sym_u0=[idx(tent,'v1')],O=O,pts=P,smooth=float(os.environ.get('SM','.6')),extra=both(meet(band,T['hatch_gap']),skin))
    solve(hood,{},hb(),sym_u0=[idx(hood,'v1')],O=O,pts=P,smooth=float(os.environ.get('SM','.6')),extra=flank)
    np.savez('top.npz',tent=tent.C,hood=hood.C,ts=tent.sign,hs=hood.sign); print('roof top',tent.P[:,1].max().round(3),'centre',[tuple(tent.eval(np.array([z]),np.array([1.]))[0].round(3)) for z in (-.8,-.3,.1,.5,.9,1.7,2.1,2.3)]); print('hood centre',[tuple(hood.eval(np.array([z]),np.array([1.]))[0].round(3)) for z in (0,.2,.4,.6,.8,1)]); print(round(time.time()-t,1),'s')
