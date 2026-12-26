"""mont.py OUT mark[@half] ... : the same mark in every photograph. Red cross: the mark as set. Green ring: where the solution puts it."""
import sys,json,cv2,numpy as np
from ba import load
from crop import piece,photo
def patch(v,p,h,mark=None,pred=None,size=300,grid=None):
    x,y=p; s=size/(2*h); g=grid or max(10,int(round(h/2.5/10))*10)
    im=piece(v,x-h,y-h,x+h,y+h,max(s,.8001) if s>.8 else s,g)
    im=cv2.resize(im,(size,size)) if im.shape[0]!=size or im.shape[1]!=size else im
    k=size/(2*h)
    if pred is not None: cv2.circle(im,(int((pred[0]-x+h)*k),int((pred[1]-y+h)*k)),5,(0,255,0),1)
    if mark is not None: cv2.drawMarker(im,(int((mark[0]-x+h)*k),int((mark[1]-y+h)*k)),(0,0,255),cv2.MARKER_CROSS,14,1)
    cv2.putText(im,v,(size-60,size-8),0,.55,(0,0,0),4); cv2.putText(im,v,(size-60,size-8),0,.55,(255,255,255),1)
    return im
def main(out,names,cam='cam0.json',per=7,size=256):
    idx=[]
    K=load(cam); X=json.load(open(cam.replace('.json','_pts.json'))); M=json.load(open('marks.json')); rows=[]
    for n in [q for q in names if q!='+']:
        h=90
        if '@' in n: n,h=n.split('@'); h=float(h)
        both=[n[:-2]+'_l',n[:-2]+'_r'] if n[-2:] in('_l','_r') else [n]; cells=[]
        for v in K:
            for b in both:
                x=X.get(b)
                if x is None and b[-2:]=='_r' and n in X: x=[-X[n][0]]+X[n][1:]
                m=M.get(b,{}).get('seen',{}).get(v)
                if x is None and m is None: continue
                q,z=K[v].project(np.array([x])) if x is not None else (np.array([m]),[1]); q=q[0]
                H,W=photo(v).shape[:2]
                if z[0]<.1 or not(0<q[0]<W and 0<q[1]<H): continue
                if m is None and '+' not in names: continue
                if m is None:
                    # seen only if on the camera's side
                    c=K[v].place
                    if b[-2:]=='_l' and c[0]>-.2 and abs(x[2])<1.6: continue
                    if b[-2:]=='_r' and c[0]<.2 and abs(x[2])<1.6: continue
                    if x[2]<-1.8 and c[2]>-1.5: continue
                    if x[2]>1.8 and c[2]<1.5 : continue
                p=m if m is not None else q
                hh=h*(.35 if v=='rear' else 1)
                im=patch(v,p,hh,m,q,size); idx.append((len(rows)*per+len(cells),b,v,p[0]-hh,p[1]-hh,2*hh/size)); cv2.putText(im,b,(4,size-8),0,.5,(0,0,0),4); cv2.putText(im,b,(4,size-8),0,.5,(120,255,255),1); cells.append(im)
        while len(cells)%per: cells.append(np.zeros((size,size,3),np.uint8))
        rows+=[np.hstack(cells[i:i+per]) for i in range(0,len(cells),per)]
    json.dump(dict(per=per,size=size,cells={str(i):q for i,*q in idx}),open('mont_index.json','w')); im=np.vstack(rows); print(im.shape); cv2.imwrite(out,im,[1,90])
if __name__=='__main__':
    a=sys.argv[2:]; cam='cam0.json'
    if a[0].endswith('.json'): cam=a.pop(0)
    main(sys.argv[1],a,cam)
