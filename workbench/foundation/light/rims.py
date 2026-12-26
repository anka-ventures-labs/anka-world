"""Pixels that lie off a picture of sixteen samples, too light and too dark: python3 rims.py FOLDER...   Each folder: what dark_at_rims.gd wrote with one engine. The first one sets the limit, a fifth of its road."""
import cv2,numpy as np,sys
L=lambda p:((cv2.imread(p)[...,::-1]/255.)**2.2)@np.array([.2126,.7152,.0722])
print('pixels off the picture of sixteen samples by more than a fifth of the road: too light / too dark'); road=None
for mode in('none','two','four','small'):
    row=[]
    for v in('slab','tail','bumper','leg','street','behind','wall'):
        for d in sys.argv[1:]:
            t=L(f'{d}/true_{v}.png'); t=t.reshape(540,4,960,4).mean((1,3)); a=L(f'{d}/{mode}_{v}.png'); lim=.2*np.median(t[400:]) if d==sys.argv[1] else lim
            # what an edge may be: between its neighbours in the true picture
            hi=cv2.dilate(t,np.ones((3,3))); lo=cv2.erode(t,np.ones((3,3))); row.append('%s %d/%d'%(d.rstrip('/').split('/')[-1][:8],(a>hi+lim*.5).sum(),(a<lo-lim*.5).sum()))
    print('%-6s'%mode,'  '.join(row))
