"""How far the finished skins stand past outlines traced against the background, in mm (+ too far out). The bonnet
and the roof of h1 were fitted to theirs, the rest were not."""
import json,numpy as np,skins,traces as TR
from tools_path import MEASURED
from tools.vehicles import skim
f=TR.f; c=TR.c
O={"bonnet, side b2":("H","b2",TR.O['hood']['b2'],(0.2,1.0,-1.6)),
"roof, rear h1":("KT","h1",TR.O['roof']['h1'],(.2,1.0,.9)),"roof, rear a2":("KT","a2",TR.O['roof']['a2'],(.2,1.0,.9)),
"left flank, rear a2":("W","a2",c(f(1.474),(258,430),(250,520),(243,640),(247,700),(255,770)),(0,.8,2.4)),
"right flank, rear a2":("W","a2",c(f(1.474),(1255,400),(1258,440),(1260,540),(1255,640),(1250,700)),(0,.8,2.4)),
"tail, side b2":("W","b2",c(TR.B2R,(1455,470),(1468,560),(1470,640),(1455,800),(1440,910),(1400,980)),(-.9,.7,1.8)),
"nose, side of m2-side a1":("W","a1",c(f(1.474),(1258,560),(1262,600),(1268,640)),(0,.6,-2.0)),
"left flank, front a1":None}
if __name__=='__main__':
    import leans; W=skins.wrap(); H=skins.hood(W); K=skins.canopy(W); T1,*_=skins.spoiler(K); W=leans.pressed(W)[0]; S=dict(H=[H],KT=[K,T1],W=[W]); out={}
    for n,q in O.items():
        if q is None: continue
        s,v,px,inside=q; cam=skins.cams[v]; pl=skim.planes(cam,px,cam.project(np.array([inside]))[0][0]); d=np.max([skim.touch(x,pl)[0] for x in S[s]],0)*1e3; d=d[np.abs(d)<150]; out[n]=dict(median=round(float(np.median(d)),1),worst=round(float(d[np.abs(d).argmax()]),1)); print(n,out[n])
    json.dump(out,open(MEASURED/'outlines.json','w'),indent=1)
