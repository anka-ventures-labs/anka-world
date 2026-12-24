"""The glass lines on which the cabin hangs, from the measured body: WORK/lines.json."""
from flatmap import *
WS,RF,SG=[Skin(SK[n]) for n in('screen','roof','side')]
U,V=WS.F.pu[-1],WS.F.pv[-1]; R=lambda q:np.round(q,4).tolist(); s=lambda k:L3[k][np.argsort(L3[k][:,2])]
bl=np.vstack([[(.853,1.108,-.90),(.846,1.112,-.55)],s('belt')]); ra=s('rail'); ra=ra[ra[:,2]<1.45]
ra=np.vstack([[(.787,1.225,-.710),(.745,1.295,-.579),(.722,1.340,-.500),(.684,1.415,-.365),(.666,1.493,-.222)],ra[ra[:,2]>-.05],[(.655,1.33,1.55)]])
L=dict(ws_low=R(WS.at(np.c_[np.linspace(0,U,30),np.full(30,.03)])),ws_top=R(WS.at(np.c_[np.linspace(0,U,30),np.full(30,V-.02)])),belt=R(bl),rail=R(ra),roof=R(RF.at(np.c_[np.zeros(40),np.linspace(0,RF.F.pv[-1],40)])),
 rg_low=[[0,1.150,2.108],[.33,1.155,2.085],[.618,1.200,1.980]],rg_top=[[0,1.436,1.862],[.3,1.434,1.85],[.560,1.428,1.800]])
json.dump(L,open('lines.json','w')); print({k:(v[0],v[-1]) for k,v in L.items()})
