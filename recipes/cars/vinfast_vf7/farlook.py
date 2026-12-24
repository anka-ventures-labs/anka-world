"""Whole car and light copies as seen from 36 m (enlarged three times) and from 12 m."""
import kit,sys,cv2,numpy as np,quick as Q
from vehicles.far import rows
from vehicles.photos import Camera
R=[]
for f in ['asset/body.glb.bin']+sys.argv[2:]:
    H={}
    for p,m,v,n,t,s in rows(f): H.setdefault((p,m),[]).append((np.asarray(v,float),np.asarray(n,float),t.astype(int)))
    row=[]
    for at,fo,w in(((-21,2.0,-29),7600,260),((-21,2.0,29),7600,260),((-7,1.6,-9.5),2300,780)):
        a=Q.draw(H,Camera.rough(at,(0,.75,0),fo,(1280,640)),w); row.append(cv2.resize(a,(780,390),interpolation=cv2.INTER_NEAREST))
    R.append(np.hstack(row))
cv2.imwrite(sys.argv[1],np.vstack(R),[1,90])
