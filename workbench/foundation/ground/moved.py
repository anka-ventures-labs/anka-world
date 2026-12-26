"""Does the grain of the ground glitter when the eye moves? python3 moved.py DIR VIEW METRES VIEWS.json, for the four pictures of ground_alone.gd with --move 4 METRES.

Lays each picture over the next by the plane of the ground. `share` is what is left over of the fine grain: 0 for one that only moves, 0.4 to 0.55 for ours, of which half is the laying itself."""
import sys,json,numpy as np,cv2
d,vid,step=sys.argv[1],sys.argv[2],float(sys.argv[3]); v={x['id']:x for x in json.load(open(sys.argv[4]))}[vid]
at=np.array(v['at'],float); f=np.array(v['look'],float)-at; f/=np.linalg.norm(f); r=np.cross(f,[0,1,0]); r/=np.linalg.norm(r); u=np.cross(r,f)
W,H=1280,720; t=np.tan(np.radians(62/2)); 
K=np.array([[H/2/t,0,W/2],[0,-H/2/t,H/2],[0,0,1.]])
R=np.stack([r,u,f])  # cam coords x right,y up,z ahead
def H_of(c,y0): # ground (x,z,1)->pixel
    M=np.stack([[1,0,0],[0,0,1],[0,0,0]],0).astype(float)
    P=np.zeros((3,3)); P[:,0]=R@[1,0,0]; P[:,1]=R@[0,0,1]; P[:,2]=R@(np.array([0,y0,0])-c); return K@P
fr=[cv2.cvtColor(cv2.imread(f'{d}/{vid}-{i:02d}.png'),cv2.COLOR_BGR2GRAY).astype(np.float32)/255 for i in range(4)]
hp=lambda a:a-cv2.GaussianBlur(a,(0,0),1.6)
for name,y0,(x0,y0p,x1,y1p) in [('road near',0.,(60,600,380,710)),('road 5 m',0.,(330,470,470,560)),('road 15 m',0.,(490,385,540,410)),('pavement near',0.13,(480,630,1150,710)),('pavement 5 m',0.13,(500,480,590,600)),('pavement 12 m',0.13,(565,400,610,440))]:
    res=[];fine=[]
    for i in range(3):
        G=H_of(at+f*step*(i+1),y0)@np.linalg.inv(H_of(at+f*step*i,y0))
        w=cv2.warpPerspective(fr[i],G,(W,H),flags=cv2.INTER_LANCZOS4); a=hp(fr[i+1])[y0p:y1p,x0:x1]; b=hp(w)[y0p:y1p,x0:x1]
        res.append((a-b).std()); fine.append(a.std())
    print(f'{name:14} fine {np.mean(fine)*100:.2f}  left over {np.mean(res)*100:.2f}  share {np.mean(res)/np.mean(fine):.2f}')
