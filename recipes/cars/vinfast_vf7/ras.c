// z-buffer: nearest triangle, its depth and two weights for each pixel
#include <math.h>
void ras(const double*p,const double*z,const int*f,int nf,int w,int h,float*zb,int*id,float*bu,float*bv){
 for(int t=0;t<nf;t++){int a=f[3*t],b=f[3*t+1],c=f[3*t+2]; if(z[a]<.05||z[b]<.05||z[c]<.05)continue;
  double x0=p[2*a],y0=p[2*a+1],x1=p[2*b],y1=p[2*b+1],x2=p[2*c],y2=p[2*c+1];
  double D=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0); if(fabs(D)<1e-9)continue;
  int lx=(int)floor(fmin(x0,fmin(x1,x2))),hx=(int)ceil(fmax(x0,fmax(x1,x2))),ly=(int)floor(fmin(y0,fmin(y1,y2))),hy=(int)ceil(fmax(y0,fmax(y1,y2)));
  if(lx<0)lx=0; if(ly<0)ly=0; if(hx>w-1)hx=w-1; if(hy>h-1)hy=h-1;
  for(int y=ly;y<=hy;y++)for(int x=lx;x<=hx;x++){double q=x+.5-x0,r=y+.5-y0; double u=(q*(y2-y0)-(x2-x0)*r)/D,v=((x1-x0)*r-q*(y1-y0))/D; if(u<-1e-9||v<-1e-9||u+v>1+1e-9)continue;
   double iz=(1-u-v)/z[a]+u/z[b]+v/z[c]; int k=y*w+x; if(iz>zb[k]){zb[k]=iz;id[k]=t; bu[k]=u/z[b]/iz; bv[k]=v/z[c]/iz;}}}}
