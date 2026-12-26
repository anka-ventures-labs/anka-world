import json,sys
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from ba import load
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'tools'))
from vehicles.photos import line
R='../measured/'
K=load(R+'cameras.json');X={k:np.array(v) for k,v in json.load(open(R+'points.json')).items()};T=json.load(open(R+'traces.json'))
rough=dict(belt=['d1t_r','d2t_r','d3t_r','ce_r'],top=['d1t_r',(.72,1.42,-.3),'c2_r','c3_r','ce_r'],door1=['d1t_r',(.93,.8,-.9),'d1b_r'],door2=['d2t_r',(.93,.8,.18),'d2b_r'],door3=['d3t_r',(.92,1.0,1.4),'d3b_r'],clad=['d1b_r','d2b_r',(.89,.47,.8),(.9,.42,1.1)],
 archr=[(.91,.45,1.95),'sq_r','d3b_r',(.91,.42,1.09)],archf=[(.88,.4,-1.9),'sb_r',(.93,.8,-1.47),(.92,.42,-1.05)],seamf=['sl_r','sb_r'],seamr=['tl_r','sq_r'],hoods=['hc_r',(.86,1.03,-1.4),'lo_r'],wsside=['wt_r','hc_r'],wslow=['hc_r',(.4,1.1,-1.2),(.05,1.12,-1.22)],wstop=['wt_r',(.3,1.55,-.45),(.05,1.56,-.47)],
 rgout=['rq_r',(.62,1.4,2.0),(.1,1.5,1.95)],hatch=['rq_r','gt_r','gb_r',(.66,.8,2.36),(.55,.7,2.38),(.1,.7,2.4)])
rough.update(nose=['va_r',(.25,.9,-2.27),'lg_r','lo_r'],fband=['cam',(.16,.8,-2.29),(.45,.86,-2.2)],fasc=[(.02,.6,-2.32),(.35,.62,-2.29),'se_r'],shelf=[(.36,.63,-2.29),(.55,.65,-2.24),(.78,.77,-2.09)],ridge=[(.16,.55,-2.35),(.5,.56,-2.3),(.8,.63,-2.1)],
 paintb=[(.03,.52,-2.33),(.42,.52,-2.3),(.55,.40,-2.25),(.8,.40,-2.1),(.88,.41,-1.97)],lipu=[(.02,.28,-2.36),(.5,.29,-2.31),(.8,.32,-2.13),'ch_r'],lipl=[(.02,.265,-2.36),(.5,.27,-2.31),(.8,.31,-2.13),'ch_r'],lipb=[(.02,.25,-2.34),(.5,.25,-2.29),(.8,.24,-2.1),(.85,.24,-1.98)],
 rwb=[(.01,1.2,2.2),(.4,1.21,2.18),'rq_r'],bandu=['vc_r','gt_r',(.82,1.12,2.13),'tl_r'],bandl=[(.02,.95,2.38),(.12,1.02,2.38),(.4,1.03,2.34),'gb_r',(.82,.99,2.13),'tl_r'],c1=[(.02,.94,2.38),(.5,.94,2.34),(.82,.94,2.17)],c2=[(.02,.84,2.38),(.5,.84,2.35),(.82,.84,2.17)],c3=[(.02,.76,2.41),(.5,.76,2.38),(.83,.75,2.2)],
 rclad=['bs_r',(.55,.6,2.38),(.8,.55,2.25),(.9,.56,1.96)],rsu=[(.02,.5,2.43),'sk_r',(.8,.49,2.2),'rb_r'],rsl=[(.02,.47,2.43),(.35,.46,2.4),(.5,.43,2.38),'rb_r'],rbot=[(.02,.29,2.36),(.5,.28,2.33),(.86,.28,2.0)])
rough.update(hatchu=['rq_r',(.66,1.36,2.0),(.6,1.5,1.72)],ditch=['wt_r',(.56,1.6,.1),(.53,1.56,1.59)])
KN=dict(hatchu=9,ditch=8,nose=11,fband=11,fasc=9,shelf=6,ridge=8,paintb=14,lipu=10,lipl=10,lipb=8,rwb=7,bandu=12,bandl=16,c1=8,c2=8,c3=9,rclad=11,rsu=10,rsl=11,rbot=9,top=12,archr=12,archf=12,hatch=16,hoods=11,door1=8,door2=8,door3=8,seamf=4,seamr=4,wsside=5,wslow=6,wstop=5,rgout=8)
ONLY=sys.argv[1:]
try: L=json.load(open(R+'lines.json'))
except Exception: L={}
for n in T:
    if ONLY and n not in ONLY: continue
    r=[X[p] if isinstance(p,str) else p for p in rough[n]]
    if len(r)<2: continue
    P,m=line(T[n],K,r,knots=max(KN.get(n,9),5),mirrored=True,n=120,ends=.05)
    mm={v:round(e/K[v].focal*np.linalg.norm(K[v].place-P.mean(0))*1000,1) for v,e in m.items()}
    print(n,'miss mm',mm,'ends',P[0].round(3),P[60].round(3),P[-1].round(3),flush=True); L[n]=P.round(5).tolist()
json.dump(L,open(R+'lines.json','w'))
