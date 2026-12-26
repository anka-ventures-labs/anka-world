"""The model's outline and the edges of named pieces over photographs: green = outline of the whole body, red = screen's top edge, yellow = roof's front edge."""
import kit,sys,cv2,pickle,numpy as np
from flatmap import *
from crop import photo
H=pickle.load(open('body.pkl','rb')); WS=Skin(SK['screen']); RF=Skin(SK['roof'])
U,V=WS.F.pu[-1],WS.F.pv[-1]; top=WS.at(np.c_[np.linspace(0,U,60),np.full(60,V)]); fr=RF.at(np.c_[np.linspace(0,RF.F.pu[-1],60),np.zeros(60)])
def one(v,x0,y0,x1,y1,w=900):
    k=w/(x1-x0); im=cv2.resize(photo(v)[y0:y1,x0:x1],None,fx=k,fy=k,interpolation=cv2.INTER_AREA); m=np.zeros(im.shape[:2],np.uint8); c=K[v]
    for (p,f),L in H.items():
        if p.startswith(('wheel','hub')): continue
        for q in L:
            a,z=c.project(q[0]); t=((a-[x0,y0])*k)[q[2]]; t=t[(z[q[2]]>.1).all(1)]
            for i in range(0,len(t),20000): cv2.fillPoly(m,list(np.int32(t[i:i+20000])),255) if 0 else [cv2.fillConvexPoly(m,s,255) for s in np.int32(t[i:i+20000])]
    cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(im,cs,-1,(0,255,0),1)
    for P,col in((top,(0,0,255)),(fr,(0,220,255))):
        for s in(1,-1): a=c.project(P*[s,1,1])[0]; cv2.polylines(im,[np.int32((a-[x0,y0])*k)],False,col,1,cv2.LINE_AA)
    cv2.putText(im,v,(10,30),0,1,(255,255,255),2); return im
if __name__=='__main__':
    I=[one('g7',1250,950,2150,1400),one('g6',1150,950,2050,1400),one('g4',1300,830,2400,1380),one('high',900,300,3000,1350),one('far',1400,850,3000,1650),one('g5',1500,850,2700,1450)]
    h=[max(a.shape[0],b.shape[0]) for a,b in zip(I[::2],I[1::2])]; pad=lambda i,H_:np.vstack([i,np.zeros((H_-i.shape[0],i.shape[1],3),np.uint8)])
    cv2.imwrite(sys.argv[1],np.vstack([np.hstack([pad(a,q),pad(b,q)]) for a,b,q in zip(I[::2],I[1::2],h)]),[1,90])
