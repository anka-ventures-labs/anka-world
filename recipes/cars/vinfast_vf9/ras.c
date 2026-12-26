#include <math.h>
/* n triangles: screen x,y,1/z per corner (9 floats); writes the triangle index and barycentrics of the nearest */
void ras(int n,const double*t,int w,int h,double*z,int*id,double*bc){
 for(int i=0;i<n;i++){const double*p=t+9*i; if(p[2]<=0||p[5]<=0||p[8]<=0)continue;
  double x0=fmin(p[0],fmin(p[3],p[6])),x1=fmax(p[0],fmax(p[3],p[6])),y0=fmin(p[1],fmin(p[4],p[7])),y1=fmax(p[1],fmax(p[4],p[7]));
  if(x1<0||y1<0||x0>=w||y0>=h)continue; double d=(p[3]-p[0])*(p[7]-p[1])-(p[6]-p[0])*(p[4]-p[1]); if(fabs(d)<1e-9)continue;
  int a=fmax(0,floor(x0)),b=fmin(w-1,ceil(x1)),c=fmax(0,floor(y0)),e=fmin(h-1,ceil(y1));
  for(int y=c;y<=e;y++)for(int x=a;x<=b;x++){double X=x+.5,Y=y+.5; double u=((X-p[0])*(p[7]-p[1])-(p[6]-p[0])*(Y-p[1]))/d,v=((p[3]-p[0])*(Y-p[1])-(X-p[0])*(p[4]-p[1]))/d,s=1-u-v;
   if(u<-1e-9||v<-1e-9||s<-1e-9)continue; double q=s*p[2]+u*p[5]+v*p[8]; int k=y*w+x; if(q>z[k]){z[k]=q;id[k]=i;bc[3*k]=s;bc[3*k+1]=u;bc[3*k+2]=v;}}}}
