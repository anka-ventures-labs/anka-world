"""vf6_behind.py OLD/body.pkl NEW/body.pkl: the VF 6 against places clicked in two photographs that the solver never had: outline, gap of the gate, lower edge of the paint, in millimetres, and an overlay in OUT.
Run it with WORK set and recipes/cars/vinfast_vf6 first in PYTHONPATH; PHOTOS is the folder `big` that the recipe's measure/centred.py writes. The overlay shows other people's pictures: not for git."""
from kit import *
import pickle,cv2,os,sys,check
from vehicles import glance
PHOTOS,OUT_=os.environ['PHOTOS'],os.environ['OUT']
OUT={'g575':[(2010,405),(2060,437.5),(2090,455),(2114,475),(2129,497.5),(2124,512.5),(2121,540),(2132.5,565),(2155,605),(2161.5,635),(2160,695),(2154,745),(2151,785),(2154,830),(2169,855),(2167.5,885),(2152.5,940),(2130,1007.5)],
 'rear':[(2058,852.6),(2084,873.7),(2102.6,892),(2115.8,916.8),(2139.5,1010.5),(2152.6,1050),(2159.5,1084),(2171,1147)]}
GAP={'g575':[(1269,411.7),(1300.7,438.3),(1327,460),(1347,490),(1359,520),(1354,556.7),(1364,586.7),(1387,640),(1380.7,730),(1390.7,773),(1402.7,820)],'rear':[(1970,831.6),(1972,873.7),(1963,994.7),(1955,1068),(1942,1157.9),(1931.6,1257.9)]}
LOW={'rear':[(1968.4,1271),(2005,1281.6),(2042,1302.6),(2079,1321),(2121,1327.9)]}
r={}
for tag,p in(('before',sys.argv[1]),('after',sys.argv[2])):
    H=pickle.load(open(p,'rb')); H={k:m for k,m in H.items() if k[1] not in('lens','net','smoke') and not k[0].startswith('hub')}; ims=[]
    for v in OUT:
        c=CAMS[v]; ph=cv2.imread(PHOTOS+'/%s.jpg'%v); im,k=check.mask(H,c,ph.shape[1]); far=np.linalg.norm(c.place-[.6*np.sign(c.place[0]) if v!='g575' else .6,.8,1.9]); mm=far/c.focal*1000; q=A(OUT[v]); ed=cv2.distanceTransform((cv2.morphologyEx(im,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))==0).astype(np.uint8),cv2.DIST_L2,5)
        x,y=q.round().astype(int).T; ins=im[y,x]>0; d=ed[y,x]*mm*np.where(ins,1,-1); r[v,'outline',tag]=d
        b=glance.paint(H,c,tuple(int(t) for t in c.size),{},1.0,0,0); g=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY).astype(float); e=np.hypot(*np.gradient(g))>16; dt=cv2.distanceTransform((~e).astype(np.uint8),cv2.DIST_L2,5)
        for n,src in(('gap of the gate',GAP),('lower edge of the paint',LOW)):
            if v in src: x,y=A(src[v]).round().astype(int).T; r[v,n,tag]=dt[y,x]*mm
        o=ph.copy(); o[e]=(30,30,255)
        for l in(OUT,GAP,LOW):
            for z in l.get(v,[]): cv2.drawMarker(o,tuple(int(round(t)) for t in z),(0,255,255),cv2.MARKER_CROSS,14,1)
        bx=(1130,150,2234,1130) if v=='g575' else (1200,560,2300,1640); o=o[bx[1]:bx[3],bx[0]:bx[2]]; cv2.putText(o,tag,(10,30),0,1,(0,255,255),2); ims.append(cv2.resize(o,(900,int(900*o.shape[0]/o.shape[1]))))
    r['im',tag]=np.vstack(ims)
cv2.imwrite(OUT_+'/vf6_behind.jpg',np.hstack([r['im','before'],r['im','after']]),[1,90])
for k in r:
    if k[0]!='im': a=np.abs(r[k]); print(k,'median',round(float(np.median(a)),1),'most',round(float(a.max()),1),'mm',r[k].round().astype(int).tolist())
