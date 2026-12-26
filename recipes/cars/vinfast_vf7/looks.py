"""The car through the cameras of its photographs: looks.py OUT key ... Writes OUT/key_beside.jpg: photograph, drawing, the drawing's edges over the photograph, both mixed."""
import sys,os,json,cv2,numpy as np
from ba import load
from crop import photo
from pathlib import Path
from vehicles import look
from vehicles.photos import Camera
def padded(v,K):
    c=K[v]; im=photo(v); h,w=im.shape[:2]; mx,my=[int(round(q)) for q in c.mid]
    L,R=max(0,-2*mx),max(0,2*mx); T,B=max(0,-2*my),max(0,2*my)
    im=cv2.copyMakeBorder(im,T,B,L,R,cv2.BORDER_CONSTANT); return Camera(c.c,(w+L+R,h+T+B)),im,(L,T,w,h)
def main(out,keys,asset='asset',wide=1100,rounds=()):
    K=load('cam0.json'); Path(out).mkdir(exist_ok=True); views=[];P={}
    for v in keys:
        c,im,box=padded(v,K); P[v]=(c,im,box); views.append(look.view(v,c,int(wide*c.size[0]/box[2])))
    for n in rounds: at,to=look.ROUND[n]; views.append(look.view(n,Camera.rough(at,to,1500,(1280,720)),900))
    look.draw(asset,out,views)
    for v,(c,im,(L,T,w,h)) in P.items():
        b=cv2.imread(f'{out}/{v}.png'); k=b.shape[1]/c.size[0]; b=b[int(T*k):int((T+h)*k),int(L*k):int((L+w)*k)]; a=cv2.resize(photo(v),(b.shape[1],b.shape[0]),interpolation=cv2.INTER_AREA)
        g=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY).astype(float); e=np.hypot(*np.gradient(g))>16; o=a.copy(); o[e]=(30,30,255)
        cv2.imwrite(f'{out}/{v}_beside.jpg',np.vstack([np.hstack([a,b]),np.hstack([o,cv2.addWeighted(a,.5,b,.5,0)])]),[1,88])
if __name__=='__main__':
    a=sys.argv[1:]; r=[q[1:] for q in a[1:] if q[0]=='+']; main(a[0],[q for q in a[1:] if q[0]!='+'],rounds=r)
