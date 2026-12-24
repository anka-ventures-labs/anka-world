"""Colours of the paint, read beside something white in the same light: linear ratio times 0.80 for a white plate or 0.85 for paint white."""
import cv2,numpy as np
from crop import photo
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); srgb=lambda l:np.where(l<=.0031308,l*12.92,1.055*l**(1/2.4)-.055)
def med(v,x0,y0,x1,y1): return lin(np.median(photo(v)[y0:y1,x0:x1].reshape(-1,3),axis=0)[::-1]/255.)
def show(n,v,paint,white,k=.80):
    p,w=med(v,*paint),med(v,*white); a=p/w*k; print(n,v,'#%02x%02x%02x'%tuple(int(round(float(q)*255)) for q in srgb(np.clip(a,0,1))),a.round(3), 'white',srgb(w).round(2))
show('neptune','g4',(1950,1830,2150,1900),(1235,2010,1260,2100)); show('neptune','g2',(1900,2130,2100,2170),(1440,2300,1450,2400)); show('neptune','g9',(1400,1520,1600,1580),(1700,1725,1730,1740)); show('neptune','g3',(1650,2160,1800,2190),(1300,2300,1310,2390))
show('green','mias',(1700,1000+400,1900,1480),(420,1920,460,1990)); show('green2','mias',(1350,1750,1500,1850),(420,1920,460,1990)); show('blue','blue',(2300,1250,2380,1400),(3450,1500,3480,1540)); 
show('red in','far',(2500,2080,2700,2130),(1965,2285,1980,2300)); show('red in2','far',(2700,2200,2750,2230),(1965,2285,1980,2300))
