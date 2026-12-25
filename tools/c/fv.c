// fv A B staffA staffB from to step out.ppm cols : man 0 of file A against man 1 of file B, seen from the side and from above
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define F 57
typedef struct{float x,y,z;}V;static V v(float a,float b,float c){V r={a,b,c};return r;}static V ad(V a,V b,float s){return v(a.x+b.x*s,a.y+b.y*s,a.z+b.z*s);}
#define CW 330
#define CH 300
static float zb[CH*CW];static unsigned char cell[CH*CW*3];static V eye,rx,ry,rz;static float foc;
static float dt(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static int pr(V p,float*o){V q=ad(p,eye,-1);float d=dt(q,rz);if(d<.2f)return 0;o[0]=CW/2+foc*dt(q,rx)/d;o[1]=CH/2-foc*dt(q,ry)/d;o[2]=d;return 1;}
static void cap(V a,V b,float ra,float rb,const int*c,int glow){int n=48;for(int i=0;i<=n;i++){float t=i/(float)n;float o[3];if(!pr(ad(a,ad(b,a,-1),t),o))continue;float r=(ra+(rb-ra)*t)*foc/o[2];if(r<.8f)r=.8f;for(int y=(int)(o[1]-r);y<=o[1]+r;y++)for(int x=(int)(o[0]-r);x<=o[0]+r;x++){if(x<0||y<0||x>=CW||y>=CH)continue;float dx=(x-o[0])/r,dy=(y-o[1])/r,h=1-dx*dx-dy*dy;if(h<0)continue;float nz=sqrtf(h),dp=o[2]-nz*r*o[2]/foc;if(dp<zb[y*CW+x]){zb[y*CW+x]=dp;float l=glow?1:.35f+.65f*fmaxf(0,.5f*nz-.5f*dy-.45f*dx);for(int k=0;k<3;k++)cell[(y*CW+x)*3+k]=fminf(255,c[k]*l);}}}}
static float*rd(const char*n,int*T){char f[200];sprintf(f,"/tmp/fg/raw/%s.raw",n);FILE*h=fopen(f,"rb");fseek(h,0,2);long s=ftell(h);rewind(h);float*p=malloc(s);fread(p,1,s,h);fclose(h);*T=s/4/2/F;return p;}
int main(int c,char**a){int T,T2;float*A=rd(a[1],&T),*B=rd(a[2],&T2);int st[2]={atoi(a[3]),atoi(a[4])},f0=atoi(a[5]),f1=atoi(a[6]),s=atoi(a[7]),cols=atoi(a[9]);char k_[9],l_[9];
 int n=(f1-f0)/s+1,rows=(n+cols-1)/cols;int W=cols*CW*2,H=rows*CH;unsigned char*O=calloc(W*H,3);int sk[2][3]={{70,150,230},{235,140,70}},dk[2][3]={{40,95,160},{160,85,40}},bl[2][3]={{120,255,120},{255,70,90}},hl[3]={190,190,190};
 for(int q=0;q<n;q++){int t=f0+q*s;if(t>=T||t>=T2)break;for(int vw=0;vw<2;vw++){V J[2][14],g[2],u[2],sm[2],up[2],fw[2];for(int w=0;w<2;w++){float*p=(w?B:A)+(t*2+w)*F;for(int j=0;j<14;j++)J[w][j]=v(p[j*3],p[j*3+1],p[j*3+2]);p+=42;g[w]=v(p[0],p[1],p[2]);u[w]=v(p[3],p[4],p[5]);sm[w]=v(p[6],p[7],p[8]);up[w]=v(p[9],p[10],p[11]);fw[w]=v(p[12],p[13],p[14]);}
   V m0=ad(ad(v(0,0,0),J[0][6],.5f),J[0][7],.5f),m1=ad(ad(v(0,0,0),J[1][6],.5f),J[1][7],.5f);V m=ad(ad(v(0,0,0),m0,.5f),m1,.5f);V d=ad(m1,m0,-1);d.z=0;float l=sqrtf(dt(d,d));d=v(d.x/l,d.y/l,0);V sd=v(d.y,-d.x,0);
   if(!vw){eye=ad(v(m.x,m.y,1.35f),sd,3.6f);V to=v(m.x,m.y,.95f);rz=ad(to,eye,-1);float r=sqrtf(dt(rz,rz));rz=v(rz.x/r,rz.y/r,rz.z/r);}else{eye=ad(ad(v(m.x,m.y,2.5f),d,-2.6f),sd,1.2f);V to=v(m.x,m.y,1.0f);rz=ad(to,eye,-1);float r=sqrtf(dt(rz,rz));rz=v(rz.x/r,rz.y/r,rz.z/r);}
   rx=v(rz.y,-rz.x,0);{float r=sqrtf(dt(rx,rx));rx=v(rx.x/r,rx.y/r,0);}ry=v(rx.y*rz.z-rx.z*rz.y,rx.z*rz.x-rx.x*rz.z,rx.x*rz.y-rx.y*rz.x);if(ry.z<0)ry=v(-ry.x,-ry.y,-ry.z);foc=CW*1.12f;
   for(int i=0;i<CW*CH;i++){zb[i]=1e9;int y=i/CW;cell[i*3]=cell[i*3+1]=cell[i*3+2]=26+y/12;}
   for(int i=-4;i<=4;i++)for(int j=0;j<2;j++){V p=ad(ad(v(m.x,m.y,0),d,j?i*.5f:-2),sd,j?-2:i*.5f),r=ad(p,j?sd:d,4);int gc[3]={62,62,66};for(int k=0;k<60;k++){float o[3];if(pr(ad(p,ad(r,p,-1),k/59.f),o)){int x=o[0],y=o[1];if(x>=0&&y>=0&&x<CW&&y<CH)for(int z=0;z<3;z++)cell[(y*CW+x)*3+z]=gc[z];}}}
   for(int w=0;w<2;w++){V*j=J[w];int*S=sk[w],*D=dk[w];V neck=ad(sm[w],up[w],.06f),hd=ad(ad(sm[w],up[w],.24f),fw[w],.04f);V hip=ad(ad(v(0,0,0),j[6],.5f),j[7],.5f);cap(hip,ad(sm[w],up[w],-.10f),.13f,.15f,S,0);cap(j[0],j[1],.065f,.065f,S,0);cap(neck,hd,.05f,.10f,hl,0);cap(hd,ad(hd,fw[w],.06f),.09f,.05f,hl,0);
     cap(j[6],j[7],.11f,.11f,S,0);cap(j[0],j[2],.055f,.045f,D,0);cap(j[2],j[4],.045f,.035f,D,0);cap(j[1],j[3],.055f,.045f,S,0);cap(j[3],j[5],.045f,.035f,S,0);cap(j[5],g[w],.04f,.04f,hl,0);cap(j[6],j[8],.085f,.06f,D,0);cap(j[8],j[10],.06f,.04f,D,0);cap(j[7],j[9],.085f,.06f,S,0);cap(j[9],j[11],.06f,.04f,S,0);cap(j[10],j[12],.045f,.035f,D,0);cap(j[11],j[13],.045f,.035f,S,0);
     if(st[w]){cap(ad(g[w],u[w],-.334f),ad(g[w],u[w],.334f),.02f,.02f,hl,0);cap(ad(g[w],u[w],.334f),ad(g[w],u[w],1.21f),.016f,.016f,bl[1],1);cap(ad(g[w],u[w],-.334f),ad(g[w],u[w],-1.21f),.016f,.016f,(int[]){255,150,60},1);}else{cap(ad(g[w],u[w],-.16f),ad(g[w],u[w],.09f),.02f,.02f,hl,0);cap(ad(g[w],u[w],.09f),ad(g[w],u[w],1.05f),.016f,.016f,bl[w],1);}}
   int X=(q%cols)*CW*2+vw*CW,Y=(q/cols)*CH;for(int y=0;y<CH;y++)memcpy(O+((Y+y)*W+X)*3,cell+y*CW*3,CW*3);}}
 FILE*h=strcmp(a[8],"-")?fopen(a[8],"wb"):stdout;fprintf(h,"P6\n%d %d\n255\n",W,H);fwrite(O,3,W*H,h);fclose(h);}
