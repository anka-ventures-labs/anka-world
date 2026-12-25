"""The picture on an eyeball: an iris of one colour with made-up fibres, pupil and white. No photograph."""
import numpy as np, cv2


def picture(color, radius=.0059):
    """`radius` of the iris in metres, 5.9 mm in the middle of people, as the picture shows it."""
    IR=radius; SZ=1024; ext=.0135; yy,xx=np.mgrid[0:SZ,0:SZ]; dx=(xx+.5-SZ/2)/(SZ/2)*ext; dy=-(yy+.5-SZ/2)/(SZ/2)*ext; r=np.hypot(dx,dy); th=np.arctan2(dy,dx); rng=np.random.default_rng(5)
    def ring(n,s): z=rng.normal(size=(1,n)).astype(np.float32); z=cv2.GaussianBlur(np.tile(z,(1,3)),(0,0),s)[0][n:2*n]; return z/z.std()
    fib=.6*ring(720,1.1)+.4*ring(720,3.); wob=ring(720,30); t=(th/(2*np.pi)*720)%720; fi_=np.interp((t+cv2.GaussianBlur(rng.normal(size=(SZ,SZ)).astype(np.float32),(0,0),14)*55),np.arange(-60,780),np.take(fib,np.arange(-60,780)%720)); 
    u=r/IR; col=np.array(color,np.float32); iris=col*(1+.23*fi_[...,None])*np.interp(u,[0,.38,.5,.75,.92,1.02],[.6,.95,1.10,.95,.50,.20])[...,None]
    pu=np.clip((u-.33-.006*np.interp(t,np.arange(720),wob))/.035,0,1)[...,None]; iris=iris*pu+np.array([9,7,7])*(1-pu)
    white=np.array([214,206,200],np.float32); ve=np.clip(np.abs(cv2.GaussianBlur(rng.normal(size=(SZ,SZ)).astype(np.float32),(0,0),9)*22)*-1+.10,0,.1)*10; scl=white*np.interp(r,[.0055,.008,.0125],[1.,.98,.86])[...,None]; scl=scl*(1-ve[...,None]*np.clip((r-.0075)/.004,0,1)[...,None]*np.array([.01,.045,.04]))*np.interp(r,[.007,.0125],[1,1])[...,None]; scl[...,1:]*=np.interp(r,[.006,.0125],[1,.95])[...,None]
    k=np.clip((u-.95)/.13,0,1)[...,None]; k=k*k*(3-2*k); tex=iris*(1-k)+scl*k; far=np.clip((r-.0132)/.0002,0,1)[...,None]; tex=tex*(1-far)+np.where(dx[...,None]<0,np.array([112,99,95],np.float32),np.array([146,88,80],np.float32))*far          # out here lies no eyeball: the tissue in the corners of the lids, library.py
    return tex.clip(0,255).astype(np.uint8)
