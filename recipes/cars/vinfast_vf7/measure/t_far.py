from trace import *
import json
M=json.load(open('marks.json'))
for n,x,y in (('L1_r',1091,1914),('L4_r',1080,2433),('L5_r',1291,2457),('sl_r',1053,1791),('vf',2187,2108),('vt_r',2124,1977),('vt_l',2251,1977),('pl_r',1225,2297),('L1_l',3275,1913),('L4_l',3288,2428),('L5_l',3083,2458),('sl_l',3310,1792),('pl_l',3142,2295)):
    M[n]['seen']['far']=[x,y]
M['hk_r']=dict(at=[.12,.385,-2.19],seen=dict(far=[2020,2492])); M['hk_l']=dict(at=[-.12,.385,-2.19],seen=dict(far=[2353,2492],g4=[1711,2193],high=[1586,2460],g5=[790,1975]))
json.dump(M,open('marks.json','w'),indent=0)
s=open('ba.py').read()
if "far=" not in s:
    s=s.replace("cab=(3840,2560))","cab=(3840,2560),far=(4405,3304))",1).replace("siam=28/43.27*2383","far=9000,siam=28/43.27*2383").replace("siam=((1.8","far=((0,1.2,-9.2),(0,.8,0)),siam=((1.8").replace("'high','siam'}","'high','siam','far'}").replace("v in('high','rear','mias')","v in('high','rear','mias','far')")
    open('ba.py','w').write(s)
s=open('ba.py').read(); print('far=' in s, "'far'}" in s)
