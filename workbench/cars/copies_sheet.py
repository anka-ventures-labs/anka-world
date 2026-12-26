"""copies_sheet.py OUT_FOLDER [NAME ...]: every vehicle's light copies beside its body, through one camera: a sheet to look at and the angle between their normals, spot by spot. From the root of Atum World."""
import sys,json,ctypes,numpy as np,cv2
from pathlib import Path

from tools.vehicles import far, glance
from tools.fronts.read import camera_of
W,H=520,330
def heap(rows):
    out={}
    for part,finish,v,n,f,*_ in rows: out.setdefault((part,finish),[]).append((np.asarray(v,float),np.asarray(n,float)/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9),np.asarray(f,int)))
    return out
def normals(h,cam):
    z,out=np.zeros((H,W),np.float32),np.zeros((H,W,3),np.float32); who=np.zeros((H,W),np.float32); r=glance._raster()
    call=lambda *a:r.draw(*(x.ctypes.data_as(ctypes.c_void_p) if isinstance(x,np.ndarray) else x for x in a)); kinds={}
    for (part,finish),ms in h.items():
        for v,n,f in ms:
            q,d=cam.project(v); f=f[(d[f]>.05).all(1)]; t=v[f]; f=f[((cam.place-t.mean(1))*np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).sum(1)>0]
            if not len(f): continue
            before=z.copy(); p=np.dstack([q[f],1/d[f][...,None]]).astype(np.float32); call(len(f),np.ascontiguousarray(p),np.ascontiguousarray(n[f].astype(np.float32)),W,H,z,out); who[z>before]=kinds.setdefault(finish,len(kinds)+1)
    return out/np.maximum(np.linalg.norm(out,axis=2,keepdims=True),1e-9),1/np.maximum(z,1e-9),who,kinds
def view(size,away,angle,up=1.75):
    a=np.radians(angle); at=np.array([np.sin(a)*away,up,np.cos(a)*away]); to=np.array([0,size[2]*.42,0]); d=to-at; yaw=np.degrees(np.arctan2(d[0],-d[2])); pitch=np.degrees(np.arctan2(d[1],np.hypot(d[0],d[2])))
    return camera_of(at,yaw,pitch,0,W*1.02*away/max(size[0]*1.12,3.0),[W,H])
PAINT={'paint':(40,40,175),'roof':(40,40,175),'glass':(60,60,60)}
def colours(sheet):
    out={}
    for k,f in sheet['finishes'].items():
        c=f.get('pigment') or f.get('tint') or '#404040'; c=c.lstrip('#'); g=tuple(int(c[i:i+2],16)*.8+20 for i in(4,2,0)); out[k]=(40,40,180) if f['kind']=='paint' else (55,50,45) if f['kind']=='glass' else g
    return out
if __name__=='__main__':
    names=sys.argv[2:] or sorted(p.name for s in('cars','bikes') for p in Path('assets',s).iterdir() if (p/'sheet.json').exists()); book={}; sheets=[]
    for name in names:
        p=next(Path('assets',s,name) for s in('cars','bikes') if Path('assets',s,name).exists())
        if not (p/'mid.glb.bin').exists(): print(name,'has no light copy'); continue
        body,sheet,_=far.folder(p); B=heap(body); C=colours(sheet); size=sheet['size']; M=heap(far.rows(p/'mid.glb.bin')); F=heap(far.rows(p/'far.glb.bin')); row=[]; said={}
        for label,away,angle in (('rear',7.6,28),('front',8.0,205),('side',6.0,90)):
            cam=view(size,away,angle); nb,db,wb,kb=normals(B,cam); tiles=[]
            for k,h in (('mid',M),('far',F)):
                n,d,w,ks=normals(h,cam); name_=lambda ks,a:np.vectorize({v:q for q,v in ks.items()}.get,otypes=[object])(a)
                fb,fm=name_(kb,wb),name_(ks,w); both=(wb>0)&(w>0); same=both&(fb==fm)&(np.abs(d-db)<.12); paint=same&np.isin(fb.astype(str),[q for q,f in sheet['finishes'].items() if f['kind']=='paint'])
                a=np.degrees(np.arccos(np.clip((n*nb).sum(2),-1,1))); v=a[paint] if paint.sum()>200 else a[same]
                said[f'{label} {k}']=[round(float(np.percentile(v,50)),1),round(float(np.percentile(v,90)),1),round(float((v>25).mean()),3),round(float(1-same.sum()/max(both.sum(),1)),3)]
            g=lambda h,**o:glance.paint(h,cam,(W,H),C,empty=70,**o)
            row.append(np.hstack([g(B),g(M),g(B,stripes=True),g(M,stripes=True)]))
        book[name]={**said,'triangles':[int(sum(len(f) for ms in h.values() for _,_,f in ms)) for h in(B,M,F)]}
        t=np.vstack(row[:2]); cv2.putText(t,f"{name}   left body, then mid; right the same with stripes",(8,18),0,.5,(255,255,255),1); cv2.imwrite(f'{sys.argv[1]}/{name}.png',t); print(name,book[name]['triangles'],'rear mid',said['rear mid'],'front mid',said['front mid'],'side mid',said['side mid'],'rear far',said['rear far'],flush=True)
    json.dump(book,open(sys.argv[1]+'/copies.json','w'),indent=1)
