// the skeleton and both men, 60 samples a second. units: 36.5 = 1 m
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define U_ 36.5f
#define CM (36.5f/100)
typedef struct{float x,y,z;}V;typedef float M34[4][4];
static int N,NB;static char (*nm)[32];static int*par;static V*bs;static M34*P;
typedef struct{char k[8],l[8];int att,t0,t1,how;}Beat;static Beat bt[2048];static int nbt;
static inline V v(float a,float b,float c){V r={a,b,c};return r;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}static inline V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline float len(V a){return sqrtf(dot(a,a));}static inline V nrm(V a){float l=len(a);return l>1e-9f?mul(a,1/l):a;}
static inline float clampf(float a,float lo,float hi){return a<lo?lo:a>hi?hi:a;}static inline float ss(float x){x=clampf(x,0,1);return x*x*(3-2*x);}
static inline M34*m(int w,int i,int b){return &P[((size_t)w*N+i)*NB+b];}
static inline V xf(M34*a,V p){float(*q)[4]=*a;return v(q[0][0]*p.x+q[0][1]*p.y+q[0][2]*p.z+q[0][3],q[1][0]*p.x+q[1][1]*p.y+q[1][2]*p.z+q[1][3],q[2][0]*p.x+q[2][1]*p.y+q[2][2]*p.z+q[2][3]);}
static inline V col(M34*a,int c){return v((*a)[0][c],(*a)[1][c],(*a)[2][c]);}
static inline V jt(int w,int i,int b){return xf(m(w,i,b),bs[b]);}
static int B(const char*s){for(int i=0;i<NB;i++)if(!strcmp(nm[i],s))return i;fprintf(stderr,"no bone %s\n",s);exit(1);}
static int below(int b,int r){while(b>=0){if(b==r)return 1;b=par[b];}return 0;}
// turn bone r and all below it round a point
static void turn(int w,int i,int r,V ax,float an,V at){if(fabsf(an)<1e-6f)return;ax=nrm(ax);float c=cosf(an),s=sinf(an),t=1-c;float R[3][3]={{t*ax.x*ax.x+c,t*ax.x*ax.y-s*ax.z,t*ax.x*ax.z+s*ax.y},{t*ax.x*ax.y+s*ax.z,t*ax.y*ax.y+c,t*ax.y*ax.z-s*ax.x},{t*ax.x*ax.z-s*ax.y,t*ax.y*ax.z+s*ax.x,t*ax.z*ax.z+c}};float a[3]={at.x,at.y,at.z};
 for(int b=0;b<NB;b++)if(below(b,r)){float(*q)[4]=*m(w,i,b),o[3][4];for(int y=0;y<3;y++)for(int x=0;x<4;x++){o[y][x]=0;for(int k=0;k<3;k++)o[y][x]+=R[y][k]*(q[k][x]-(x==3?a[k]:0));if(x==3)o[y][x]+=a[y];}memcpy(q,o,sizeof o);}}
static void shift(int w,int i,int r,V d){for(int b=0;b<NB;b++)if(below(b,r)){float(*q)[4]=*m(w,i,b);q[0][3]+=d.x;q[1][3]+=d.y;q[2][3]+=d.z;}}
static void load(const char*n){char f[256];sprintf(f,"%s.bin",n);FILE*h=fopen(f,"rb");if(!h){perror(f);exit(1);}int q[2];size_t g=fread(q,4,2,h);N=q[0];NB=q[1];nm=malloc(32*NB);par=malloc(4*NB);bs=malloc(12*NB);P=malloc((size_t)2*N*NB*sizeof(M34));g+=fread(nm,32,NB,h);g+=fread(par,4,NB,h);g+=fread(bs,12,NB,h);size_t k=fread(P,sizeof(M34),(size_t)2*N*NB,h);fclose(h);if(k!=(size_t)2*N*NB){puts("short file");exit(1);}
 sprintf(f,"%s.txt",n);h=fopen(f,"r");while(fscanf(h,"%7s %7s %d %d %d %d",bt[nbt].k,bt[nbt].l,&bt[nbt].att,&bt[nbt].t0,&bt[nbt].t1,&bt[nbt].how)==6)nbt++;fclose(h);}
static void smooth(float*a,int n,float s){int r=(int)(s*4)+1;float*k=malloc(4*(2*r+1)),*o=malloc(4*n),t=0;for(int j=-r;j<=r;j++)t+=k[j+r]=expf(-.5f*j*j/(s*s));for(int i=0;i<n;i++){float q=0;for(int j=-r;j<=r;j++){int x=i+j;x=x<0?0:x>=n?n-1:x;q+=(a[x]-a[i])*k[j+r];}o[i]=a[i]+q/t;}memcpy(a,o,4*n);free(k);free(o);}
// arm numbers of the guide (p. 64-78): armpit angle, elbow flexion, reach, distance of the hand from the middle of the body and what it must be at least
typedef struct{float pit,flex,reach,R,Rmin,q;V S,E,H,up,fw,out,mid;}Arm;
static int bT,bH[2],bE[2],bW[2],bC[2],bP;static void bones(void){bT=B("thoracic");bP=B("pelvis");bH[0]=B("rhumerus");bH[1]=B("lhumerus");bE[0]=B("rradius");bE[1]=B("lradius");bW[0]=B("rhand");bW[1]=B("lhand");bC[0]=B("rclavical");bC[1]=B("lclavical");}
static Arm arm(int w,int i,int s,float air){Arm a;M34*t=m(w,i,bT);a.up=col(t,2);a.fw=mul(col(t,1),-1);a.out=mul(col(t,0),s?1:-1);a.S=jt(w,i,bH[s]);a.E=jt(w,i,bE[s]);a.H=jt(w,i,bW[s]);V u=sub(a.E,a.S),l=sub(a.H,a.E);float U=len(u),L=len(l);a.pit=acosf(clampf(-dot(u,a.up)/U,-1,1))*57.29578f;a.flex=acosf(clampf(dot(u,l)/(U*L),-1,1))*57.29578f;a.reach=len(sub(a.H,a.S))/(U+L);
 a.mid=mul(add(jt(w,i,bH[0]),jt(w,i,bH[1])),.5f);V h=sub(a.H,a.mid);h=sub(h,mul(a.up,dot(h,a.up)));a.R=len(h);a.q=atan2f(fabsf(dot(h,a.out)),dot(h,a.fw));float A=18*CM,C=13*CM,b=A*C/sqrtf(powf(C*sinf(a.q),2)+powf(A*cosf(a.q),2));a.Rmin=b+(4+air)*CM;return a;}
