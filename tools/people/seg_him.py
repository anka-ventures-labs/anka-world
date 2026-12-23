"""First labels for the grey-haired man in the sweater."""
import sys; sys.path.insert(0,'lab')
from seg import *
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); v,f,t,g=load(KEY,mk['stem']); c=vcolor(KEY,v,f,t,g)
hsv=cv2.cvtColor((c[None]*255).astype('uint8'),cv2.COLOR_RGB2HSV)[0].astype(float); h,s,val=hsv.T; h*=2; y=v[:,1]; lum=c@[.3,.59,.11]; r,gg,b=c.T
l=np.full(len(v),TOP); hem=mk['hem']; arm=(np.abs(v[:,0]-mk['mid'])>.2)
l[(y<hem)&~arm]=LEGS; l[y<.8]=LEGS
A=adj(f,len(v)); D=np.asarray(A.sum(1)).ravel()+1e-9; q=c.astype(np.float32)
for _ in range(6): q=.5*q+.5*(A@q)/D[:,None]
skin=(q[:,0]>q[:,2]*1.25)&(q@np.float32([.3,.59,.11])>.25); hand=arm&(y>.6)&(y<1.0)
l[skin&hand]=SKIN; l[hand&(l==LEGS)]=TOP
l[(y>1.555)&skin]=SKIN; grey=q[:,0]<q[:,2]*1.36; blue=q[:,2]>q[:,0]*1.03
face=(v[:,2]>.06)&(y<1.775)&(np.abs(v[:,0]-mk['mid'])<.058); l[(y>1.6)&grey&~face&~(blue&(y<1.68))]=HAIR; l[(y>1.6)&blue&(y<1.68)&(q.mean(1)<.3)]=TOP; l[(y>1.6)&face]=SKIN
l[y<.12]=np.where((q[y<.12,2]>q[y<.12,0]*1.12),LEGS,SHOE)
l[(y>.05)&(y<.13)&(q.mean(1)>.52)]=LEGS
l[(gg>b*1.6)&(gg>r*1.0)&(s>90)&(y<1.2)]=JUNK
l[(y<.11)&(v[:,2]<mk['stand'])&(np.ptp(q,axis=1)<.04)&(q.mean(1)>.3)]=JUNK
l=vote(l,A,12); l=islands(l,f,len(v),1500); np.save(ROOT+KEY+'/labels.npy',l); print(dict(zip(NAMES,np.bincount(l,minlength=6))))
import gl
pal=np.array([[1,.7,.5],[.45,.2,.1],[.9,.9,.95],[.2,.4,.8],[.2,.8,.4],[1,0,1]]); m=gl.mesh(v,f,c=pal[l]); tx=gl.tex(Image.open(ROOT+KEY+'/color8k.jpg')); o=gl.mesh(v,f,t=t,g=g,tx=tx,lit=0)
gl.sheet([gl.draw([m],y_,(0,.93,0),.96,(400,800)) for y_ in (0,1.57,3.14,-1.57)]+[gl.draw([x],y_,(-.04,.08,0),.1,(700,400)) for y_ in (1.57,-1.57) for x in (o,m)],'o1.png')
gl.sheet([gl.draw([x],y_,(-.04,1.7,.05),.19,(500,640)) for y_ in (0,1.3,-1.3) for x in (o,m)],'o2.png')
