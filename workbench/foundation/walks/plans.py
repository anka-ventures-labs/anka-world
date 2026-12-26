"""Draws the plan of each ground of a town from above, with its edge, gates, walks, trees and benches, and prints its report.

From the root of atum-world: python3 plans.py TOWN OUT%d.png [OVER.json]     OVER: what the finish of the place says, as in its place.json. No Godot."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, ".")
from tools.finish import dress
from tools.grounds import plan

def draw(plots,around,out,scale=6):
    ims=[]
    for p in plots:
        if not p.parts: continue
        x0,z0,x1,z1=p.shape.buffer(22).bounds; s=scale; im=np.full((int((z1-z0)*s),int((x1-x0)*s),3),235,np.uint8)
        px=lambda c:np.round((np.asarray(c)[:,:2]-(x0,z0))*s).astype(np.int32)
        def fill(sh,col):
            for q in plan.polygons(sh): cv2.fillPoly(im,[px(q.exterior.coords),*[px(r.coords) for r in q.interiors]],col)
        fill(around.taken.intersection(p.shape.buffer(40)),(190,190,190)); fill(p.shape,(150,205,150)); fill(p.drive,(140,140,150)); fill(p.court,(170,200,225)); fill(p.paths.difference(p.court),(140,190,240)); fill(around.solid.intersection(p.shape.buffer(40)),(90,90,110))
        for l,h,k,n in around.streets:
            if l.intersects(p.shape.buffer(30)): cv2.polylines(im,[px(l.coords)],False,(120,120,120) if k!='service' else (90,150,200),1)
        for e in p.edge:
            c=np.array([e[0],e[1]]); d=np.array([np.cos(e[2]),-np.sin(e[2])])*e[3]/2; cv2.line(im,*[tuple(int(v) for v in q) for q in px([c-d,c+d])],(30,30,200),3)
        for g in p.gates: q=px([g['at']])[0]; cv2.circle(im,tuple(int(v) for v in q),int(g['wide']/2*s),(200,30,200) if g['main'] else (220,130,30),3)
        for w in p.ways: cv2.polylines(im,[px(w.coords)],False,(0,120,255),2)
        for t in p.trees: cv2.circle(im,tuple(int(v) for v in px([t[:2]])[0]),6,(30,120,30),-1)
        for t in p.benches: cv2.circle(im,tuple(int(v) for v in px([t[:2]])[0]),4,(30,30,130),-1)
        for t in p.things: cv2.circle(im,tuple(int(v) for v in px([t[1:3]])[0]),5,(200,0,0),-1)
        for t in p.beds: cv2.circle(im,tuple(int(v) for v in px([t[:2]])[0]),2,(60,160,40),-1)
        ims.append(im)
    for k,im in enumerate(ims): cv2.imwrite(out%k,im)


if __name__ == "__main__":
    over = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
    plots = dress.plots(sys.argv[1], over=over)
    for p in plots:
        print(json.dumps(p.said, ensure_ascii=False))
        for w in p.ways: print("   a walk of %.0f m, %.0f of them along a road" % (w.length, plan.lengthwise(w, p.road)))
    if plots: draw(plots, plots[0].around, sys.argv[2], 6)
