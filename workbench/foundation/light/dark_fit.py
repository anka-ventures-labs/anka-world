"""Fits the formula of lighting/foot.gdshader for vehicles to traced light: python3 dark_fit.py ASSETS TRUE NAME...   Prints the best numbers for each and how far the common rule is off."""
import sys
import numpy as np,json
from scipy.optimize import minimize
A=sys.argv[1].rstrip('/')+'/'
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def takes(x,z,hx,hz,h,H,k,track,ax,R):
    ox,oz=np.maximum(abs(x)-hx,0),np.maximum(abs(z)-hz,0)
    def two(p,half,o):
        a,b=half+abs(p),half-abs(p); hi=np.where(b>0,h,H); return .5*(a/np.sqrt(a*a+h*h+o*o)+b/np.sqrt(b*b+hi*hi+o*o))
    body=k*two(x,hx,oz)*two(z,hz,ox)*(1-ss(.6*R,R,np.hypot(ox,oz))); op=1-body
    for q in ax:
        d=np.maximum(abs(abs(x)-track)-.08,0)**2+np.maximum(abs(z-q)-.05,0)**2; op=op*(1-.62*np.exp(-d/.011))
    return op
def data(c):
    d=np.load(f'{sys.argv[2]}/under_{c}.npz'); X,Z=np.meshgrid(d['xs'],d['zs']); s=json.load(open(A+('bikes/' if 'honda' in c else 'cars/')+c+'/sheet.json'))
    L,B,T=s['size']; e=s.get('ends',[L/2,L/2]); w=[p['pivot'] for p in s['parts'].values() if p.get('role')=='wheel']
    return X,Z,d['E'],B,T,(e[1]-e[0])/2,(e[0]+e[1])/2,max(abs(p[0]) for p in w),(min(p[2] for p in w),max(p[2] for p in w))
if __name__=='__main__':
    for c in sys.argv[3:]:
        X,Z,E,B,T,mid,hz,tr,ax=data(c); axm=[a-mid for a in ax]
        def m(q): return takes(X,Z-mid,B/2-q[0],hz-q[1],q[2],q[3],q[4],tr,axm,q[5])
        f=lambda q: np.where(m(q)>E,3,1).__mul__((m(q)-E)**2).mean()+ (10*max(q[4]-1,0))
        r=minimize(f,[.05,.1,.2,.5*T,.98,2.],method='Nelder-Mead',options={'maxiter':6000}); q=r.x; M=m(q)
        print(c,np.round(q,2),'H/T %.2f'%(q[3]/T),'rms %.3f lighter>.08: %.1f %%'%(np.sqrt(((M-E)**2).mean()),((M-E>.08)[E<.9]).mean()*100))
        two='honda' in c
        rule=[.13,.14,.1,.62*T,.76,1.5] if two else [.0,.1,.2 ,T*(.8 if T>2.2 else .55),1.,min(2*T*.55,3.2)]
        M=m(rule); print('    rule',np.round(rule,2),'rms %.3f lighter>.08: %.1f %%, >.05 %.1f %%, mean %.3f'%(np.sqrt(((M-E)**2).mean()),((M-E>.08)[E<.9]).mean()*100,((M-E>.05)[E<.9]).mean()*100,(M-E)[E<.95].mean()))
