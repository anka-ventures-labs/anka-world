"""crop.py KEY x0 y0 x1 y1 OUT [scale] : a piece of a photograph (full pixels) with a grid that carries the full pixel numbers."""
import cv2,sys,numpy as np,json
import os; S=os.environ['WORK']     # the folder that holds photos/, outside the repository
F={'g1':'NewOne_-_VinFast_VF_7_neptune_grey_01.jpg','g2':'NewOne_-_VinFast_VF_7_neptune_grey_02.jpg','g3':'NewOne_-_VinFast_VF_7_neptune_grey_03.jpg','g4':'NewOne_-_VinFast_VF_7_neptune_grey_04.jpg','g5':'NewOne_-_VinFast_VF_7_neptune_grey_05.jpg','g6':'NewOne_-_VinFast_VF_7_neptune_grey_06.jpg','g7':'NewOne_-_VinFast_VF_7_neptune_grey_07.jpg','g8':'NewOne_-_VinFast_VF_7_neptune_grey_08.jpg','g9':'NewOne_-_VinFast_VF_7_neptune_grey_09.jpg','blue':'2025_VinFast_VF_7_in_Vinfast_Blue_front_right.jpg','green':'2024_VinFast_VF7_06-14-2024.jpg','mias':'MIAS_2025_-_VinFast_VF_7_01.jpg','cab':'MIAS_2025_-_VinFast_VF_7_02.jpg','rear':'VinFast_VF_7_Rear.jpg','red':'VinFast_VF_7_Eco_Crimson_Red.jpg','black':'NewOne_-_Black_VinFast_VF_7_Plus_front.jpg','van':'Everything_Electric_Canada_2024_-_53982399429.jpg','high':'VinFast_VF7.jpg','siam':'2023_Vinfast_VF7_au_SIAM_2023.JPG','ban1':'4th_International_Auto_Show_Bangalore_2025_177.jpg','ban2':'4th_International_Auto_Show_Bangalore_2025_192.jpg','ny1':'VinFast_VF7_front_NYIAS_2022.jpg','ny2':'Vinfast_VF7_at_NYIAS_2022_front_right.jpg','cab2':'VinFast_VF7_Interior.jpg'}
W={'far':'DSC_7523.jpg','r5':'vf7_5_17014878373811059763499.jpg','f6':'vf7_6_17014878373961865185984.jpg','in7':'vf7_7_17014878374041859896720.jpg','in1':'vf7_1_1701487836846945122106.jpg','dash':'20250907020600_Vinfast_VF7_interior_dashboard_.jpg','wheel':'20250907020538_Vinfast_VF7_steering_wheel.jpg'}
_c={}
def photo(k):
    if k not in _c: _c[k]=cv2.imread(f'{S}/web/vf7/{W[k]}' if k in W else f'{S}/photos/files/vf7/{F[k]}')
    return _c[k]
def piece(k,x0,y0,x1,y1,s=1.0,grid=100,dots=()):
    im=photo(k); H,W=im.shape[:2]
    M=np.float32([[s,0,-x0*s],[0,s,-y0*s]])
    out=cv2.warpAffine(im,M,(int((x1-x0)*s),int((y1-y0)*s)),flags=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
    if s<.8: out=cv2.resize(im[max(0,int(y0)):int(y1),max(0,int(x0)):int(x1)],(int((min(x1,W)-max(0,x0))*s),int((min(y1,H)-max(0,y0))*s)),interpolation=cv2.INTER_AREA); x0,y0=max(0,x0),max(0,y0)
    for g in range(int(np.ceil(x0/grid))*grid,int(x1),grid):
        x=int((g-x0)*s); ov=out.copy(); cv2.line(ov,(x,0),(x,out.shape[0]),(0,255,255),1); out=cv2.addWeighted(ov,.45,out,.55,0); cv2.putText(out,str(g),(x+2,11),0,.4,(0,0,0),3); cv2.putText(out,str(g),(x+2,11),0,.4,(0,255,255),1)
    for g in range(int(np.ceil(y0/grid))*grid,int(y1),grid):
        y=int((g-y0)*s); ov=out.copy(); cv2.line(ov,(0,y),(out.shape[1],y),(0,255,255),1); out=cv2.addWeighted(ov,.45,out,.55,0); cv2.putText(out,str(g),(2,y-2),0,.4,(0,0,0),3); cv2.putText(out,str(g),(2,y-2),0,.4,(0,255,255),1)
    for (x,y,t) in dots:
        p=(int((x-x0)*s),int((y-y0)*s)); cv2.drawMarker(out,p,(0,0,255),cv2.MARKER_CROSS,12,1); cv2.putText(out,t,(p[0]+5,p[1]-5),0,.4,(255,255,255),1)
    return out
if __name__=='__main__':
    k,x0,y0,x1,y1,o=sys.argv[1:7]; s=float(sys.argv[7]) if len(sys.argv)>7 else 1.0; g=int(sys.argv[8]) if len(sys.argv)>8 else 100
    cv2.imwrite(o,piece(k,*map(float,(x0,y0,x1,y1)),s,g),[1,90])
