from top import *; from panels import *; from ext import Long,Snap,Ruled; from shapes import S as SH; import pickle
z=np.load('top.npz'); band.C=np.load('band.npz')['C']; tent.C,hood.C=z['tent'],z['hood']; tent.sign,hood.sign=int(z['ts']),int(z['hs'])
for s in (band,tent,hood): s.grid()
_u=np.unique(np.r_[np.linspace(0,6.25,700),U3])
def tgt(u):   # the measured line that the side's top edge follows
    k=np.clip(np.searchsorted(U3,u,side='right')-1,0,len(U3)-2); t=(u-U3[k])/(U3[k+1]-U3[k])*(NP-1); A_=np.stack(L3); i=np.clip(t.astype(int),0,NP-2); w=(t-i)[:,None]; return A_[k,i]*(1-w)+A_[k,i+1]*w
side=Snap(band,[(1,.9,-1,.10,_u,tgt(_u))]); hb_=hood.eval; q_=tb(); 
_tb=[(0,S[0],1,.09,q_[1][1],q_[1][2]),(1,0.,1,lambda b:.12+.26*np.exp(-((b-S[4])/.16)**2),q_[0][0],q_[0][2]),(0,S[6],-1,.14,q_[2][1],q_[2][2])]; tent=Snap(tent,_tb); q_=hb(); hood=Snap(hood,[(1,0.,1,.10,q_[0][0],q_[0][2]),(0,0.,1,.08,q_[1][1],q_[1][2])]); band=Long(side,.26,lambda u:np.radians(9+0*u)); B,A,H=Flat(band),Flat(tent),Flat(hood); B.pv-=np.interp(0,band.gv,B.pv); PARTS={}
def merge(L):
    k=np.cumsum([0]+[len(v) for v,_,_ in L]); return np.vstack([v for v,_,_ in L]),np.vstack([n for _,n,_ in L]),np.vstack([f+i for (_,_,f),i in zip(L,k)])
def put(name,m,mirror=True,walls=()):
    if walls: put(name.replace('paint.','trim.')+'w',merge(walls),mirror)
    V,N,F=m; PARTS.setdefault(name,[]).append((V,N,F))
    if mirror: PARTS[name].append((V*[-1,1,1],N*[-1,1,1],F[:,::-1]))
def o(p0,s,*q): return [(p0[0]+s*x,p0[1]+s*y) for x,y in q]
b=lambda n,ext=.02,w=.012:on(band,B,smooth(T[n],w),ext=ext); t_=lambda n,ext=.02,w=.012:on(tent,A,smooth(T[n],w),ext=ext)
ub,vb=B.pu[-1],B.pv[-1]; ut,vt=A.pu[-1],A.pv[-1]
box=lambda u,v:[np.array([(0,0),(u,0)]),np.array([(u,0),(u,v)]),np.array([(u,v),(0,v)]),np.array([(0,v),(0,0)])]
def smooth3(P,k=3):
    from scipy.ndimage import gaussian_filter1d as g
    P=resample(P,200); q=np.stack([g(P[:,i],k,mode='nearest') for i in range(3)],1); w=np.clip(np.minimum(np.arange(200),np.arange(200)[::-1])/10,0,1)[:,None]; return P*(1-w)+q*w
# --- side band
lb=b('lamp_bot',0); lt=b('lamp_top',0); barb=np.vstack([np.c_[np.linspace(0,lb[0,0],30),vb-.036+(lb[0,1]-vb+.036)*np.linspace(0,1,30)**2]]); cor=B.to(np.array([.55]),np.array([.9]))[0]; split=np.array([cor+(0,.01),cor,lb[0]+(lb[0]-cor)*.02])
lt[-1]=lb[-1]=(lt[-1]+lb[-1])/2; k_=np.searchsorted(lt[:,0],lt[0,0]+.09); lt=smooth(np.vstack([[cor+(cor-lt[k_])*.02],lt[k_:]]),.012); lb=np.vstack([lb[:1]-(.01,0),lb]); tb_=b('tl_bot',0); tb_=np.vstack([(tb_[0,0]-.02,vb+.01),tb_]); pl=b('panel_low',0); pl=np.vstack([tb_[-1:],pl[3:],[(ub,pl[-1,1])]]); sq=b('seam_q',.06); print('tl',tb_[0],tb_[60],'sq',sq[0],sq[-1],'gs')
def tr(n,flat=B,sheet=band,sharp=38,closed=False): v,p=SH[n]; return curve(ray(v,p,sheet,flat),sharp,closed=closed)
def loop(n,flat=B,sheet=band,sharp=38,r=0.): return rnd(big(sg.Polygon(tr(n,flat,sheet,sharp,True)).buffer(0)),r)
def to0(l): l=l[l[:,0]>.015]; return np.vstack([[(0,l[0,1])],l])          # carry a traced line to the centre plane
def to1(l): l=l[l[:,0]<ub-.015]; return np.vstack([l,[(ub,l[-1,1])]])
BARB=None
arf,arr=b('archf_in',.03),b('archr_in',.03); al=tr('arch_rear_low'); arr=arr if arr[0,0]<arr[-1,0] else arr[::-1]; D=np.linalg.norm(arr[:,None]-al[None],axis=2); i,k=np.unravel_index(np.argmin(D+(np.arange(len(al))>len(al)*.5)*9),D.shape); print('arch join',arr[i],al[k],D[i,k]); arr=smooth(np.vstack([arr[:max(i-6,1)],al[k+6:],al[-1:]+(al[-1:]-al[-6:-5])*2]),.02)
if 1:   # both arch lines rise from the lower edge
    arf=arf if arf[0,0]<arf[-1,0] else arf[::-1]
bt=tr('bar_low'); bt=bt[np.argsort(bt[:,0])]; bt=bt[(bt[:,0]>.015)&(bt[:,0]<lb[1,0]-.01)]; barb=np.vstack([[(0,bt[0,1])],smooth(bt,.03),[tuple(lb[1])]]); pf=to0(tr('paint_low_f')); ct=to1(tr('clad_top',sharp=50)); rk=np.array([(1.9,0),(4.3,0)]); lot=lambda u:0*u
lsp=tr('lamp_split'); e=lsp[0]-lsp[4]; lsp=np.vstack([lsp[:1]+(.0,vb-lsp[0,1]+.02),lsp,lsp[-1:]+(lsp[-1:]-lsp[-6:-5])*2]); _q=resample(T['tl_top'][:max(4,int(ih*(len(T['tl_top'])-1))+3)],80); _t=np.array(SH['lamp_out_top'][1],float)
from track import project as _pr
for _ in range(4): _p=_pr('104',_q); _q=_q+np.c_[0*_p[:,0],(np.interp(_p[:,0],_t[:,0],_t[:,1])-_p[:,1])/(_pr('104',_q+[0,.001,0])-_p)[:,1]*.001,0*_p[:,0]]   # the measured line keeps its depth; its height comes from the photo that shows it sharpest
_a,_b,_=band.foot(_q); _p=B.to(_a,_b); tip_=ray('104',[(2321.5,723),(2324,718),(2330,716.3)],band,B); tb_=np.vstack([tb_[:1],tip_[:1],tb_[2:]]); _p=_p[_p[:,0]>tip_[2,0]+.012]; lot_=np.vstack([tip_,smooth(_p,.02)])
from shapely.geometry import LineString as _LS, Point as _Pt
_x=_LS(lot_).intersection(_LS(lsp)); _d=min(_LS(lot_).project(_Pt(g)) for g in getattr(_x,'geoms',[_x])); _k=np.r_[0,np.cumsum(np.hypot(*np.diff(lot_,axis=0).T))]   # the lens ends where it meets the hatch gap; run just past it so the two lines cross
lot_=np.array([_LS(lot_).interpolate(q).coords[0] for q in np.r_[_k[_k<_d],_d]]); _t=lot_[-1]-lot_[-3]; lot_=np.vstack([lot_,lot_[-1]+_t/np.hypot(*_t)*.003]); lot_[0]=tb_[1]; tl_tip=tb_[1]
_da=b('door_a',.0,.006); _da=np.vstack([[(_da[0,0]-.012,vb+.03)],[(_da[0,0]-.006,vb-.004)] if _da[0,1]<vb-.01 else _da[:0],_da[2:],[(_da[-1,0]+(_da[-1,0]-_da[-12,0]),-.06)]])
bl=[*[np.array(q) for q in ([(0,-.03),(0,vb)],[(ub,-.03),(ub,vb)],[(0,vb),(ub,vb)])],lt,np.vstack([lt[-1:],b('seam_f',.03)]),lb,barb,split,arf,arr,_da,b('door_b',.09,.006),b('door_c',.03,.006),rk,tb_[1:],lot_,pl,lsp,sq,b('gate_side',.05),pf,ct]
BF=faces(bl)
# --- the nose lamps as strips between their own measured lines
P3=lambda q:band.eval(*B.back(np.atleast_2d(q)))
_lt,_lb=resample(smooth3(T['lamp_top']),200),resample(smooth3(T['lamp_bot']),200); tipl=(_lt[-1]+_lb[-1])/2; _lt[-1]=_lb[-1]=tipl
LP=Ruled(_lb,_lt,(-.5,.5,-.7),bulge=.05); LF=Flat(LP)
_bl=P3(barb[:-1]); _bl=np.vstack([_bl[:-6],_lb[:1]+(_bl[-8]-_lb[0])*.05]); _bt=smooth3(T['bar_top']); _bt=_bt if abs(_bt[0,0])<abs(_bt[-1,0]) else _bt[::-1]; _bt[0,0]=0; _bl[0,0]=0
BS=Ruled(_bl,_bt,(0,.5,-.8),bulge=.05); BSF=Flat(BS)
u1=.78; l1=np.array([u1,np.interp(u1,lt[:,0],lt[:,1])]); e1=P3([u1,vb])[0]; e0=P3(l1)[0]; hs_=T['hood_seam']; k1=np.argmin(np.linalg.norm(hs_-e1,axis=1)); k0=np.argmin(np.linalg.norm(_lt-e0,axis=1)); FS=Ruled(np.vstack([_lt[:k0-3],e0]),np.vstack([hs_[:k1],e1]),(-.2,.9,-.3),nu=60,end=P3(np.c_[np.full(40,u1),np.linspace(l1[1],vb,40)])); FSF=Flat(FS); print('strip meets the wing within mm',np.round([np.linalg.norm(hs_-e1,axis=1).min()*1000,np.linalg.norm(_lt-e0,axis=1).min()*1000],1))
# --- roof
rl=lambda P,n=1:P
rr=lambda n:ray(*[SH[n][0],SH[n][1],tent,A]); dn=lambda q,w=.09:smooth(q[np.argsort(q[:,0])],w)
_w0=t_('ws_side',0); _w1,_w2=rr('ws_edge'),rr('roof_edge'); _w1=_w1[_w1[:,0]>_w0[-1,0]+.02]; _w2=_w2[_w2[:,0]>_w0[-1,0]+.02]; ro_=dn(np.vstack([_w0,_w1,_w2]),.02)          # windscreen, roof glass and hatch glass share one side edge
du=t_('dlo_up',0)          # paint ends here; a dark trim strip fills the space down to the glass
dv=lambda x:np.interp(x,du[:,0],du[:,1]); seam=rr('roof_gap'); _uu=float(np.median(seam[5:,0])); seam=smooth(np.vstack([[(seam[0,0]-.002,seam[0,1]-.012)],seam[:5],[(_uu,.46),(_uu,.6),(_uu,vt)]]),.012); ws=ro_[ro_[:,0]<_uu]; hg_=ro_[ro_[:,0]>=_uu]; rs_=ws[:0]
hl_=t_('hg_low',0); hl_=np.vstack([hg_[-1:],hl_[10:-2],[(hl_[-1,0],vt)]])
wt=ray('058',[(1773,711),(2080,712),(2387,716),(2693,728)][::-1],tent,A); wx=float(np.median(wt[:,0])); print('windscreen top at z',tent.eval(*A.back(np.array([[wx,vt]])))[0].round(3),'spread',np.ptp(wt[:,0]).round(3))
edge=np.vstack([(0,ws[0,1]),ws[1:],hg_,hl_[1:]]); pgap=on(tent,A,T['pillar_gap'],ext=0.); _f0=on(tent,A,T['foot'][:12],ext=0.)[60]; pgap=pgap[:int(len(pgap)*.8)]; pgap=smooth(np.vstack([pgap,[_f0]]),.006); pgap=np.vstack([pgap[:1]+(pgap[:1]-pgap[8:9])/np.linalg.norm(pgap[0]-pgap[8])*.02,pgap]); ft_=on(tent,A,T['foot'],ext=0.); ft_=np.vstack([[pgap[-1]],ft_[2:]]); 
k=np.argmin(np.abs(edge[:,0]-wx)+(edge[:,1]>.9*vt)); wtop=np.array([edge[k]-(0,.01),(wx,vt)]); _tp=A.to(np.array([S[4]]),np.array([0.]))[0]; du2=np.vstack([ft_[:-1],du[1:-1],(_tp[0],-.0)]); _s1=A.to(np.array([S[1]]),np.array([0.]))[0]; lowl=np.vstack([ft_[-2:-1],_s1-(0,.003)]); print('window corner',np.round(_tp,3),np.round(tent.eval(np.array([S[4]]),np.array([0.])),3),'trim end',np.round(tent.eval(*A.back(du[-1:])),3))
# the crease up the pillar: a narrow strip beside the glass turns away from the pillar's side, sharply at the foot and less towards the roof
_c=T['crease']; _c=on(tent,A,_c[(_c[:,2]>-.985)&(_c[:,2]<-.66)],ext=0.); _ce=lambda u:np.interp(u,edge[1:,0],edge[1:,1]); _u=np.linspace(_c[-1,0]+.03,1.6,60); crl=smooth(np.vstack([[_f0],_c[8:],np.c_[_u,_ce(_u)-.018]]),.015); crl[0]=_f0
def ridge(q):
    q=np.atleast_2d(q); u,v=q[:,0],q[:,1]; vc=np.interp(u,crl[:,0],crl[:,1]); z=np.interp(u,[.12,.17,.30,.75,1.25],[0,.0045,.0028,.0022,0]); w=np.maximum(_ce(u)-vc,.006); d=v-vc; return -z*np.where(d>0,np.clip(1-d/w,0,1),np.clip(1+d/.07,0,1)**2)
TF=faces([*box(ut,vt),edge,seam,wtop,du2,pgap,lowl])
if __name__=='__main__':
    im=np.full((1400,2600,3),255,np.uint8); S=400; rng=np.random.default_rng(3)
    for F,oy in ((BF,880//2+0),(TF,1380)):
        for f in F:
            p=np.int32(np.c_[np.array(f.exterior.coords)[:,0]*S+20,oy-np.array(f.exterior.coords)[:,1]*S]); cv2.fillPoly(im,[p],rng.integers(120,250,3).tolist()); cv2.polylines(im,[p],True,(0,0,0),1,cv2.LINE_AA); c=f.representative_point(); cv2.putText(im,f'{c.x:.2f},{c.y:.2f}',(int(c.x*S)+2,int(oy-c.y*S)),0,.38,(0,0,0),1,cv2.LINE_AA)
    cv2.imwrite('/tmp/flat.png',im)
