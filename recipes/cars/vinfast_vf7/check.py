"""How far each outline of the finished body stands off the photographs' outlines, in millimetres (+ too big)."""
import pickle,sys,numpy as np
from band import *
H=pickle.load(open('body.pkl','rb'))
V=np.vstack([m[0][np.unique(m[2])] for (p,f),q in H.items() if not p.startswith(('wheel','hub')) and f not in('mirror',) for m in q])
W=dict(roofS='g7',roofR='g7',roofH='g7',bladeO='g7',tailO='g7',bumpO='g7',hoodS='g7',noseS='g7',chinS='g7',wsO='g7',sideF='g4',roofF='g4',pillO='g4',sideL='g4',roofB='g9',roofC='g9',hipO='g9',sideB='g9',sideBb='g9',roof5='g5',hip5='g5',sideFar2='far',roofFar='far')
IN=dict(g7=(1900,1700),g4=(1950,1700),g9=(1950,1700),g5=(1700,1500),far=(2180,1900))
k=~((np.abs(V[:,0])>.80)&(V[:,1]>1.02)&(V[:,2]>-.72)&(V[:,2]<-.42)); V=V[k]
tot=[]
for n,v in W.items():
    if v not in O[n]['tr']: continue
    q=skim.planes(K[v],A(O[n]['tr'][v]),IN[v],n=30); P=V; w=P-q['at']; depth=q['ray']@w.T; side=np.abs(q['along']@w.T); d=q['off']@w.T; d[(depth<0)|(side>.03)]=-9
    top=d.max(1); i=d.argmax(1); top=top[top>-1]; tot+=list(top) if n not in('roofFar',) else []
    print(n,v,'median',round(float(np.median(top))*1000,1),'worst',round(float(top[np.abs(top).argmax()])*1000), 'at',P[i[np.abs(d.max(1)).argmax()]].round(2))
tot=np.abs(tot)*1000; print('all: median',np.median(tot).round(1),'mm, 90 %',np.percentile(tot,90).round(1),'mm')
