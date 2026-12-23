"""cab, tub, seat and bench -> cabin.glb and the sheet's "cabin"."""
import numpy as np, json, sys
import os; sys.path.insert(0,os.environ['ATUM_WORLD']+'/tools'); from vehicles.pack import write
A=np.array; Z=lambda f:np.load(f)
SEATS=[[-.392,0,.343],[.392,0,.343]]
G={}
DOOR={'fabric.door','mesh.door','white.door','dashlow.door','liner.bin','channel.door','strip.door','dash.doorcap','leather.handle','thread.handle','leather.rest','thread.rest','gloss.opener','icon.opener','mesh.sail','gloss.pod','bezel.keys'}
WHEEL={'rimhide.wheel','channel.wheelseam','hub.ring','hub.pad','channel.hub','gloss.wing','satin.wheel','rimhide.arch','rimhide.under','rimhide.spoke','bezel.roller','channel.roller','icon.wheel','grey.vee','satin.vee'}
JOIN=dict(lid='satin2',thread='thread',sew='thread',liner='liner',slot='dark',channel='dark',vane='dark',shell='low',dashlow='low',shellback='hub',alu='grey',bezel='gloss',lens='lamp',strip='strip',icon='icon',red='red')
def add(f,seat=False):
    z=Z(f)
    for k in [q[:-2] for q in z.files if q.endswith('_f')]:
        m=k.split('.')[0]; v,n,t,uv=z[k+'_v'].astype(float),z[k+'_n'].astype(float),z[k+'_f'].astype(int),(z[k+'_t'] if k+'_t' in z.files else np.zeros((len(z[k+'_v']),2)))
        fin='in-'+JOIN.get(m,m)
        if f=='cab.npz' and k in DOOR:
            for s,part in((-1,'door-fl'),(1,'door-fr')):
                r=(v[t][:,:,0].mean(1)*s)>0; G.setdefault((part,fin),[]).append((v,n,t[r],uv))
        elif f=='cab.npz' and k in WHEEL: G.setdefault(('steer',fin),[]).append((v,n,t,uv))
        elif k=='mirror.centre': G.setdefault(('lens-c','mirror'),[]).append((v,n,t,uv))
        elif seat: G.setdefault(('seat',fin),[]).append((v+A(SEATS[0]),n,t,uv))
        elif k=='gloss.screen': G.setdefault(('cabin','in-gloss'),[]).append((v,n,t,uv))
        else: G.setdefault(('cabin',fin),[]).append((v,n,t,uv))
for f in('cab.npz','tub.npz','bench.npz'): add(f)
add('seat.npz',True)
pass
FINE={'in-thread':.0003,'in-satin':.00012,'in-gloss':.00012,'in-low':.0004,'in-carpet':.0006,'in-mat':.0006,'in-dark':.0004,'in-liner':.0004,'in-webbing':.0004,'in-rubber':.0003}
import os
kept='--kept' in sys.argv
# nothing may show through the body or its glass
from vehicles.tuck import Skin
X=np.load('p2.npz'); ps=[]
for k in [k[:-2] for k in X.files if k.endswith('_v')]:
    b=k.rstrip('0123456789'); gap=.007 if b in('paint.fdoor','paint.rdoor','paint.quarter','paint.rail','paint.fender','paint.hatch','paint.gate','paint.corner','paint.tpanel','paint.hood','trim.sill','black.bpillar') else .005 if b in('glass.ws','glass.roof','glass.hatch','glass.gfront','tint.grear','tint.gquart') else 0
    if gap: ps.append((X[k+'_v'].astype(float),X[k+'_n'].astype(float),X[k+'_f'],gap))
skin=Skin(ps)
for k in G:
    if k[0]!='steer':
        for i,(v,*r) in enumerate(G[k]):
            q,h=skin.tuck(v); G[k][i]=(q,*r)
            if h>.004: print('tucked',k,round(float(h),3),q[np.linalg.norm(q-v,axis=1).argmax()].round(2))
F=json.load(open(os.environ['ASSET']+'/sheet.json'))['finishes']
lin=lambda h:[((q/255+.055)/1.055)**2.4 if q>10 else q/255/12.92 for q in(int(h[i:i+2],16) for i in(1,3,5))]
colour={k:lin(v['pigment']) for k,v in F.items() if v['kind']=='inside'}; colour.update({'in-strip':[.5]*3,'in-lamp':[.5]*3,'mirror':[.6]*3})
sky=dict(shell='p2.npz',plan=dict(colour=colour,passes={'glass.ws':.75,'glass.roof':.05,'glass.hatch':.29,'glass.gfront':.69,'tint':.22},twice={'seat':[.784,0,0]},samples=112))

if '--moved' in sys.argv:   # small moves of a part keep its traced light, point by nearest point
    from vehicles.pack import join; from scipy.spatial import cKDTree
    B='bake-cabin'; R0=dict(np.load(B+'-raw.npz')); O0=dict(np.load(B+'-open.npz')); S0=dict(np.load(B+'-sky.npz'))
    for (g,m),L in sorted(G.items()):
        k=f'{m}.{g}'; v,n,f,_=join(L); a=R0[k+'_v']
        if a.shape==v.shape and np.abs(a-v).max()<1e-6: continue
        d,i=cKDTree(np.c_[a,R0[k+'_n']*.05]).query(np.c_[v,n*.05]); print('moved',k,round(float(d.max()),4)); assert d.max()<.03
        R0[k+'_v'],R0[k+'_n'],R0[k+'_f']=v,n,f
        for D,q in((O0,k),(S0,k+'_sky'),(S0,k+'_ground')):
            if q in D: D[q]=D[q][i]
    np.savez(B+'-raw.npz',**R0); np.savez(B+'-open.npz',**O0); np.savez(B+'-sky.npz',**S0); kept=True
write(G,'cabin.glb',error=FINE,usual=.00025,kept=kept,rounded=[m for _,m in G if m not in('in-gloss','in-satin','in-satin2','in-grey','in-fabric','in-mesh','in-dash')],tmp='bake-cabin',mapped=('in-perf',),shade=dict(reach=.16),sun=sky,covered=.04)
# the seat goes back to its own origin
import struct
b=bytearray(open('cabin.glb','rb').read()); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); o=28+n
for node in J['nodes']:
    if not node['name'].startswith('seat_'): continue
    a=J['accessors'][J['meshes'][node['mesh']]['primitives'][0]['attributes']['POSITION']]; w=J['bufferViews'][a['bufferView']]; s=o+w['byteOffset']; v=np.frombuffer(bytes(b[s:s+w['byteLength']]),'<f4').reshape(-1,3)-A(SEATS[0],np.float32); b[s:s+w['byteLength']]=v.astype('<f4').tobytes(); a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); D=bytes(b[o:]); open('cabin.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(D))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(D),b'BIN\0')+D)
# ---------------------------------------------------------------- the sheet
S=json.load(open('cabspec.json')); X=np.load('p2.npz'); R=lambda q:[round(float(x),4) for x in q]
two=lambda P:[[-x,y,z] for x,y,z in P]
panes=[[.75,[-.66,1.10,-1.12],[.66,1.10,-1.12],[.60,1.505,-.27],[-.60,1.505,-.27]]]
gf=[[.820,1.06,-.63],[.822,1.107,.285],[.697,1.505,.365],[.735,1.40,-.21]]; gr=[[.811,1.122,.42],[.715,1.195,1.40],[.645,1.40,1.42],[.676,1.515,.53]]
panes+=[[.69]+two(gf),[.69]+gf,[.22]+two(gr),[.22]+gr,[.05,[-.55,1.56,-.17],[.55,1.56,-.17],[.50,1.50,1.28],[-.50,1.50,1.28]],[.29,[-.49,1.46,1.40],[.49,1.46,1.40],[.49,1.30,2.0],[-.49,1.30,2.0]]]
c=Z('cab.npz'); st=c['strip.dash_v']; st=st[st[:,0]>=0]; sd=c['strip.door_v']; sd=sd[sd[:,0]>0]; rd=Z('tub.npz')['strip.rear_v']; rd=rd[rd[:,0]>0]
at=lambda P,k,q:R(P[np.abs(P[:,k]-q)<.03].mean(0)); mid=at(st,0,.0); end=at(st,0,.60); flip=lambda p:[-p[0],p[1],p[2]]
lines=[[flip(end),mid],[mid,end],[at(sd,2,-.70),at(sd,2,.27)],[flip(at(sd,2,-.70)),flip(at(sd,2,.27))],[at(rd,2,.44),at(rd,2,1.18)],[flip(at(rd,2,.44)),flip(at(rd,2,1.18))]]
sc=S['screen']; wh=S['wheel']; mi=S['mirror']
# windscreen as a grid, for wipers and rain: across (-1..1), up the glass
from scipy.interpolate import RBFInterpolator, LinearNDInterpolator
W=np.vstack([X['glass.ws0_v'],X['glass.ws1_v']]); from collections import Counter
fz=RBFInterpolator(W[::5][:,[0,1]],W[::5][:,2],neighbors=30,smoothing=1e-6)
cx=np.abs(W[:,0])<.004; 
def half(y): 
    s=np.abs(W[:,1]-y)<.012; return np.abs(W[s,0]).max()
NU,NV=33,13; ys=np.linspace(1.092,1.518,NV); grid=[]
bot=lambda x:np.interp(abs(x),[0,.2,.4,.6,.69],[0,0,0,0,0])
gridp=np.zeros((NV,NU,3))
mz=W[np.argsort(W[:,2])]
# lines of constant share between the glass's lower and upper edges
xs=np.linspace(-1,1,NU)
def edge(x,top):
    s=np.abs(W[:,0]-x)<.012; q=W[s]; return q[q[:,1].argmax() if top else q[:,1].argmin()][1]
xb=np.linspace(0,.690,30); yb=np.polyval(np.polyfit(xb,[edge(x,False) for x in xb],4),xb); xt=np.linspace(0,.600,30); yt_=np.polyval(np.polyfit(xt,[edge(x,True) for x in xt],4),xt)
for i,u in enumerate(xs):
    a=A([.690*u,np.interp(abs(.690*u),xb,yb)]); b=A([.600*u,np.interp(abs(.600*u),xt,yt_)])
    for j in range(NV): p=a+(b-a)*j/(NV-1); gridp[j,i]=[p[0],p[1],fz([[p[0],p[1]]])[0]]
print('screen centre line',gridp[:,NU//2].round(3).tolist()[::4],'side',gridp[:,-1].round(3).tolist()[::4])
sm=json.load(open(os.environ['ASSET']+'/sheet.json'))
sm['parts']['steer']=dict(role='steering',pivot=R(wh['center']),axis=R(wh['normal']),radius=.171,section=.0155,tilt=round(float(-np.arctan2(wh['normal'][1],wh['normal'][2])),4))
def glassof(part,key,yaw):   # where the body's own mirror glass sits
    b=np.load('p2.npz'); v=b[key+'_v']; n=b[key+'_n'][0]; a=np.array([n[2],0,-n[0]]); lo,hi=v.min(0),v.max(0); w=v@a; return dict(part=part,center=R((lo+hi)/2),span=[round(float(np.ptp(w)),4),round(float(hi[1]-lo[1]),4)],yaw=yaw,tilt=-7,fov=26,toe=R([float(np.arctan2(n[0],n[2]))])[0])
sm['cabin']=dict(seats=SEATS,openings=[[p[0]]+[R(q) for q in p[1:]] for p in panes],lines=lines,entry={'seat': [-0.394, 0.083], 'handle': [-0.924, 0.943, 0.075], 'grip': [-0.775, 1.069, -0.37], 'tow': [-0.775, 1.09, 0.08], 'elbow': [-0.36, 1.06, -0.1], 'sill': {'outer': -0.94, 'inner': -0.7, 'top': 0.424}, 'railX': -0.71, 'rail': [[-0.6, 1.22], [-0.4, 1.32], [-0.2, 1.41], [0, 1.44], [0.15, 1.445], [0.25, 1.43]], 'pillar': 0.255},rests={'sill': [-0.8, 1.082, -0.255], 'feet': [[-0.56, 0.435, -0.77], [-0.225, 0.435, -0.77]], 'cup': [-0.0475, 0.814, -0.236]},mirrors=[glassof('door-fl','mirror.glass0',-18),{'part': 'lens-c', 'center': [-0.002, 1.358, -0.392], 'span': [0.209, 0.0535], 'yaw': 0, 'tilt': -2, 'fov': 11, 'toe': 0},glassof('door-fr','mirror.glass1',18)],display=dict(center=R(sc['center']),right=R(sc['right']),up=R(sc['up']),size=[round(sc['width'],4),round(sc['height'],4)]),windscreen=dict(across=NU,up=NV,points=[round(float(q),4) for q in gridp.reshape(-1)]))
# where the lamps throw their light, the eye, the wipers' spindles and rubber on the glass's own chart, and which way water runs on each pane
sm['size']=[4.81,1.95,1.61]   # long, wide without the mirror housings, high
# Read off the finished body: the owner's manual puts the port behind a piece of the left tail lamp.
sm['port']={'at': [-0.816, 0.985, 2.035], 'out': [-0.91, 0.28, 0.31], 'about': 'The piece of the left tail lamp that is its door. It does not open'}
sm['lights']={'beam': {'at': [0, 0.62, -2.42], 'reach': 26.0, 'low': 0.21}, 'glow': {'front': [0.86, 0.76, -2.2], 'rear': [0.86, 1.0, 2.2]}}
sm['cabin'].update(eye=[-0.394, 1.34, 0.132],rain={'wipers': [[-0.6, -0.03, 0.19, 0.85], [-0.01, -0.034, 0.17, 0.678]], 'arc': [0.054, 0.729], 'panes': [{'part': 'door-fl', 'finish': 'pane-l', 'across': [0, 0, 1], 'up': [0, 1, 0], 'drift': -0.91, 'opens': True}, {'part': 'door-fr', 'finish': 'pane-r', 'across': [0, 0, 1], 'up': [0, 1, 0], 'drift': -0.91, 'opens': True}, {'part': 'body', 'finish': 'tint', 'across': [0, 0, 1], 'up': [0, 1, 0], 'drift': -0.91}, {'part': 'body', 'finish': 'roof', 'across': [1, 0, 0], 'up': [0, 0, 1], 'drift': 0.0, 'flat': True}, {'part': 'body', 'finish': 'rearscreen', 'across': [1, 0, 0], 'up': [0, 0, -1.1], 'drift': -0.6}]})
json.dump(S,open('cabspec.json','w'))
F=sm['finishes']
inside=lambda c,r,scan=None,size=.3,relief=0.,fleck=0.,metal=0.,**k:dict(kind='inside',pigment=c,rough=r,metal=metal,**({'scan':scan,'scan_size':size,'relief':relief,'fleck':fleck} if scan else {}),**k)
F.update({
 'in-white':inside('#d9d7d1',.46,'hide',.30,1.0,.35),'in-perf':inside('#d6d4ce',.50,'hide',.30,1.0,.35,punched=.0042),
 'in-dash':inside('#3a3a3c',.62,'hide',.20,.9,.25),'in-low':inside('#333335',.66,'hide',.16,.9,.25),'in-hub':inside('#363638',.60,'hide',.14,.9,.2),'in-leather':inside('#343436',.50,'hide',.26,1.1,.35),'in-rimhide':inside('#323234',.52,'hide',.20,1.0,.3),
 'in-fabric':inside('#a9a59d',.92,'linen',.16,1.5,1.0),'in-cloth':inside('#b9b6af',.95,'melange',.20,1.2,.8),'in-mesh':inside('#2e2e30',.86,'linen',.10,1.4,.8),'in-suede':inside('#353537',.95,'suede',.20,1.2,.7),'in-carpet':inside('#2f2f31',1.,'carpet',.22,1.8,1.4),'in-mat':inside('#333335',1.,'carpet',.14,1.6,1.3),
 'in-satin':inside('#b9babd',.30,metal=1.),'in-satin2':inside('#8b8c90',.36,metal=1.),'in-grey':inside('#5d5e62',.42,metal=.6),'in-gloss':inside('#060607',.09),'in-dark':inside('#050506',.6),'in-liner':inside('#29292b',.8),'in-thread':inside('#b4b2ac',.75),'in-icon':inside('#c9cacb',.6),'in-red':inside('#b0170f',.4),'in-webbing':inside('#2a2a2c',.8,'linen',.05,1.4,.6),'in-rubber':inside('#262627',.8),
 'in-strip':dict(kind='lamp'),'in-lamp':dict(kind='lamp')})
need={m for _,m in G}; print('missing',[m for m in need if m not in F])
json.dump(sm,open(os.environ['ASSET']+'/sheet.json','w'),indent=1)
import shutil; shutil.copy('cabin.glb',os.environ['ASSET']+'/cabin.glb.bin')
