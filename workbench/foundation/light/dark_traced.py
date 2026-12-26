"""Light left on the road round vehicles, traced against drawn: python3 dark_traced.py PICTURES TRUE [cloud,sun,night]

PICTURES: what dark_traced.gd wrote. TRUE: the folder of dark_true.py. In bands of the traced light, and the share of spots that are drawn too light by 0.08."""
import json,sys,numpy as np
from scipy.interpolate import RegularGridInterpolator as G
D=sys.argv[1]+'/'
B=json.load(open(D+'views.json')); L=np.array([.2126,.7152,.0722]); w,h=640,360; k=(h/2)/np.tan(np.radians(30))
rd=lambda n: (np.fromfile(D+n+'.raw','<f4').reshape(h,w,3)@L)
X,Y=np.meshgrid(np.arange(w)+.5-w/2,h/2-np.arange(h)-.5)
print('light left on the road, traced / drawn, and the share of spots drawn lighter than traced by more than 0.08')
for b in B:
    if len(sys.argv)>3 and b['case'] not in sys.argv[3]: continue
    n='%s_%s_%s_%s_'%(b['name'],b['case'],b['depth'],b['view']); m='%s_%s_full_%s_mask'%(b['name'],b['case'],b['view'])
    a,o=rd(n+'with'),rd(n+'without'); mm=np.fromfile(D+m+'.raw','<f4').reshape(h,w,3); car=(mm[...,0]>20)
    d=X[...,None]*np.array(b['x'])+Y[...,None]*np.array(b['y'])-k*np.array(b['z']); t=-b['at'][1]/np.where(d[...,1]<0,d[...,1],np.nan); x=b['at'][0]+t*d[...,0]; z=b['at'][2]+t*d[...,2]
    T=np.load(sys.argv[2]+'/under_%s.npz'%b['name']); f=G((T['zs'],T['xs']),T['E'],bounds_error=False,fill_value=np.nan); E=f(np.dstack([z,abs(x)]))
    # not where the picture is mixed with the car's own rim
    from scipy.ndimage import binary_dilation as bd
    far=(E>.985)|(~np.isfinite(E)&(np.hypot(x,z)<14)); o=o*np.median((a/np.maximum(o,1e-6))[far&~bd(car,iterations=9)]) if (far&~car).sum()>50 else o
    ok=~bd(car,iterations=3)&np.isfinite(E)&(o>0); r=a/np.maximum(o,1e-6)
    out=[]
    for lo,hi in((0,.1),(.1,.3),(.3,.6),(.6,.9)):
        q=ok&(E>=lo)&(E<hi); out.append('%.2f/%.2f (%d)'%(E[q].mean(),r[q].mean(),q.sum()) if q.sum()>20 else '   -   ')
    q=ok&(E<.9); print('%-13s %-6s %-6s %-7s'%(b['name'],b['case'],b['depth'],b['view']),'  '.join('%-18s'%s for s in out),' lighter %.0f %%'%((r-E>.08)[q].mean()*100))
