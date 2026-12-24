"""crop.py OUT IMAGE x0 y0 x1 y1 [width]: a cut with a ruler in the picture's own pixels; IMAGE a number of the photo list, or a file."""
import sys,cv2,glob,numpy as np
import os
fs=sorted(glob.glob(os.environ['PHOTOS']+'/*'))
def load(n): return cv2.imread(fs[int(n)] if n.isdigit() else n)
def cut(n,x0,y0,x1,y1,w=1500,ticks=True):
    im=load(n); H,W=im.shape[:2]
    if x1<=0: x0,y0,x1,y1=0,0,W,H
    x0,y0=max(0,x0),max(0,y0); x1,y1=min(W,x1),min(H,y1)
    k=w/(x1-x0); c=cv2.resize(im[y0:y1,x0:x1],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC if k>1 else cv2.INTER_AREA)
    if ticks:
        st=next(s for s in (5,10,20,50,100,200,500) if s*k>=70)
        for x in range(-(-x0//st)*st,x1,st):
            X=int((x-x0)*k); c[:,X]=c[:,X]*.55+np.array([200,120,0])*.45; cv2.putText(c,str(x),(X+2,12),0,0.45,(0,0,255),1,cv2.LINE_AA)
        for y in range(-(-y0//st)*st,y1,st):
            Y=int((y-y0)*k); c[Y]=c[Y]*.55+np.array([200,120,0])*.45; cv2.putText(c,str(y),(2,Y-2),0,0.45,(0,0,255),1,cv2.LINE_AA)
    return c
if __name__=='__main__':
    a=sys.argv; cv2.imwrite(a[1],cut(a[2],*map(int,a[3:7]),w=int(a[7]) if len(a)>7 else 1500),[cv2.IMWRITE_JPEG_QUALITY,88])
