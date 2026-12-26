"""Rectified views of the parts: flat.py name"""
import sys,cv2,numpy as np
from trace import K,photo
from vehicles.photos import flatten
def go(v,o,u,w,a,b,sc,out,grid=.05,rot=0):
    im=flatten(photo(v),K[v],o,u,w,a,b,scale=sc).copy()
    for i,g in enumerate(np.arange(np.ceil(a[0]/grid)*grid,a[1],grid)):
        x=int((g-a[0])*sc); cv2.line(im,(x,0),(x,im.shape[0]),(0,255,255),1); cv2.putText(im,f'{g*1000:.0f}',(x+2,10),0,.38,(0,255,0),1)
    for g in np.arange(np.ceil(b[0]/grid)*grid,b[1],grid):
        y=int((b[1]-g)*sc); cv2.line(im,(0,y),(im.shape[1],y),(0,255,255),1); cv2.putText(im,f'{g*1000:.0f}',(2,y-2),0,.38,(0,255,0),1)
    cv2.imwrite(out,im)
if __name__=='__main__':
    go('g7',(-.905,.357,1.42),(0,0,1),(0,1,0),(-.28,.28),(-.28,.28),1900,'c/w1.png')
