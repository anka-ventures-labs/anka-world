"""The cabin and body through the inside photograph's camera and from the driver's eye, quickly."""
import sys,json,pickle,cv2,numpy as np
import quick as Q
from kit import *
import cabexport as CE
from vehicles.photos import Camera
from crop import photo
lin=lambda h:tuple((((int(h[i:i+2],16)/255+.055)/1.055)**2.4) for i in(1,3,5))
for k,v in CE.finishes().items(): Q.FIN[k]=((.5,.5,.5),0,.5,.3) if v['kind']!='inside' else (lin(v['pigment']),v.get('metal',0),v['rough'],1. if 'gloss' in k else .12)
Q.FIN['in-screen']=((.02,.05,.12),0,0,1)
L={k:A(v,float) for k,v in json.loads(Path('lines.json').read_text()).items()}
H,display,wheel,inner=CE.build(L); print(wheel,inner)
import tub
two=dict(H)
for (p,f),ms in list(H.items()):
    if p=='seat': two['seat2',f]=[(m[0]+A(tub.SEATS[1])-A(tub.SEATS[0]),*m[1:3]) for m in ms]
body=pickle.load(open('body.pkl','rb')); two.update({('b'+p,f):m for (p,f),m in body.items() if not p.startswith('wheel')})
pickle.dump(dict(H),open('cab_all.pkl','wb'))
J=json.load(open('cabin.json')); cab=Camera(J['cab']['c'],J['cab']['size']); w=900; rows=[]
p=cv2.resize(photo('cab'),(w,600),interpolation=cv2.INTER_AREA); bare={k:v for k,v in two.items() if not k[0].startswith('seat')}; cab.c[7:]=0; rows.append(np.hstack([p,Q.draw(bare,cab,w)[:600]]))
a=Q.draw(two,Camera.rough((-.375,1.255,.14),(-.25,.98,-.7),560,(900,600)),w); b=Q.draw({k:v for k,v in two.items() if not k[0].startswith('b')},Camera.rough((.0,1.45,1.5),(-.02,.85,-.3),640,(900,600)),w); d=Q.draw({k:v for k,v in two.items() if not k[0].startswith('b')},Camera.rough((-.05,1.25,-.75),(.15,.85,.9),520,(900,600)),w); e=Q.draw({k:v for k,v in two.items() if k[0]=='seat'},Camera.rough((.55,1.3,-1.1),(-.36,.85,.25),1100,(900,600)),w); rows.append(np.hstack([d[:600],e[:600]])); rows.append(np.hstack([a[:600],b[:600]]))
cv2.imwrite(sys.argv[1],np.vstack(rows),[1,88])
