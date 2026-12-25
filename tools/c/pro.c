// our strikes against the guide's chapter "Profi-Hiebe ausgemessen" (p. 95-103). usage: pro SET [out]
#include "rig.h"
static int cmp(const void*a,const void*b){float d=*(float*)a-*(float*)b;return d<0?-1:d>0;}
static float med(float*q,int n,float p){float*t=malloc(4*n);memcpy(t,q,4*n);qsort(t,n,4,cmp);float r=t[(int)(p*(n-1))];free(t);return r;}
static float X[40][4096];
int main(int c,char**a){load(a[1]);if(c>2){char f[256];sprintf(f,"%s.out",a[1]);FILE*h=fopen(f,"rb");size_t k=fread(P,sizeof(M34),(size_t)2*N*NB,h);fclose(h);if(k!=(size_t)2*N*NB)return 1;}
 bones();int w1=B("rhand");int n=0;float blade[3];
 // the blade: MD's hilt bolt axis, taken from the hand as the pack does
 #include "bladeaxis.h"
 for(int k=0;k<nbt;k++)if(!strcmp(bt[k].k,"s")){int w=bt[k].att,t1=bt[k].t1;if(t1+12>=N||t1<24)continue;
  V to=sub(jt(1-w,t1,bT),jt(w,t1,bT));to.z=0;to=nrm(to);
  #define U(i) nrm(sub(xf(m(w,i,bHB),BA1),xf(m(w,i,bHB),BA0)))
  for(int j=0;j<16;j++){int i=t1+2*(j-10);X[j][n]=57.3f*acosf(clampf(dot(U(i),U(i-2)),-1,1));}      // turn in frame j-10
  float aw=0;int at=0;for(int i=bt[k].t0;i<=t1;i++){float q=57.3f*acosf(clampf(dot(U(i),to),-1,1));if(q>aw)aw=q,at=i;}X[20][n]=aw;X[21][n]=(t1-at)/2.f;X[22][n]=57.3f*acosf(clampf(dot(U(t1-6),to),-1,1));
  float s=0;for(int i=t1-5;i<=t1;i++)s+=57.3f*acosf(clampf(dot(U(i),U(i-1)),-1,1));X[23][n]=s;
  X[24][n]=arm(w,at,0,6).pit;X[25][n]=arm(w,t1,0,6).pit;X[26][n]=arm(w,at,0,6).flex;X[27][n]=arm(w,t1,0,6).flex;
  float mx=0,tp=0;for(int i=t1-10;i<=t1;i++){float q=len(sub(sub(jt(w,i,w1),jt(w,i,bP)),sub(jt(w,i-1,w1),jt(w,i-1,bP))))*60/U_;if(q>mx)mx=q;V A=add(jt(w,i,w1),mul(U(i),36)),C=add(jt(w,i-1,w1),mul(U(i-1),36));q=len(sub(A,C))*60/U_;if(q>tp)tp=q;}X[28][n]=mx;X[29][n]=tp;
  {float bm=0;for(int i=bt[k].t0;i<=t1;i++){float q=57.3f*acosf(clampf(dot(U(i),nrm(sub(jt(w,i,w1),jt(w,i,bE[0])))),-1,1));if(q>bm)bm=q;if(i==at)X[31][n]=q;if(i==t1)X[32][n]=q;}X[30][n]=bm;}
  n++;}
 printf("%s: %d strikes, median\nturn of the blade per frame, -9..0 | +1..+5:",a[1],n);for(int j=1;j<16;j++)printf("%s%4.0f",j==11?" |":"",med(X[j],n,.5f));puts("\nguide                                            7   9  14  19  27  39  56  80 |  48  29  17  10   6");
 const char*l[]={"blade furthest away from him, deg (guide 166)","  that many frames before the touch (3)","blade away 3 frames before, deg (>=140)","turn in the last 3 frames, deg (175)","armpit wound up (95-100)","armpit at the touch (65-75)","elbow wound up (55 one, 80 two hands)","elbow at the touch (35, 50)","top speed of the hand m/s (13)","tip m/s (54)","blade to forearm, most","  wound up (75-80)","  at the touch (25 one, 40 two hands)"};
 for(int q=0;q<13;q++)printf("%-48s %6.1f   (5%% %.1f, 95%% %.1f)\n",l[q],med(X[20+q],n,.5f),med(X[20+q],n,.05f),med(X[20+q],n,.95f));}
