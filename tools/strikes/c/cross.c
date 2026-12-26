// cross SETS (q/r/h) FORMS... : every form as man 0 against every form as man 1. do the blades meet at the touch, does the striker's blade go
// through the parry or through a body before it. "st" has two blades. 30 frames a second, as the game shows it
#include "rig.h"
static int bHB;static V BA0={-20.079641f,-3.504111f,37.484693f},BA1={-20.143368f,-4.489259f,37.644138f};
typedef struct{V p[2],u[2];int n;}Bl;static M34*Q[16];
static V xf2(M34*a,V p){return xf(a,p);}
static M34*mm(int f,int w,int i,int b){return &Q[f][((size_t)w*N+i)*NB+b];}
static Bl blade(int f,int w,int i,int st){M34*h=mm(f,w,i,bHB);V a=xf(h,BA0),d=nrm(sub(xf(h,BA1),a));Bl b;b.n=1+st;b.p[0]=add(a,mul(d,st?12.2f:2.f));b.u[0]=d;b.p[1]=sub(a,mul(d,12.2f));b.u[1]=mul(d,-1);return b;}
static float ss2(V p,V u,float l,V q,V v_,float k,float*s_,float*t_){V w=sub(p,q);float b=dot(u,v_),d=dot(u,w),e=dot(v_,w),D=fmaxf(1-b*b,1e-4f);float s=clampf((b*e-d)/D,0,l),t=clampf(e+b*s,0,k);s=clampf(b*t-d,0,l);*s_=s;*t_=t;return len(sub(add(p,mul(u,s)),add(q,mul(v_,t))));}
int main(int c,char**a){char f[99];int nf=c-2;sprintf(f,"%s10",a[1]);load(f);bHB=B("rhang_tag_bone");
 for(int k=0;k<nf;k++){sprintf(f,"%s%s.out",a[1],a[k+2]);FILE*h=fopen(f,"rb");if(!h){perror(f);return 1;}Q[k]=malloc((size_t)2*N*NB*sizeof(M34));fread(Q[k],sizeof(M34),(size_t)2*N*NB,h);fclose(h);}
 int bo[]={B("cranium"),B("cervical"),B("cervical"),B("pelvis"),B("lfemurYZ"),B("ltibia"),B("rfemurYZ"),B("rtibia"),B("ltibia"),B("ltalus"),B("rtibia"),B("rtalus")};
 printf("man0 man1 | touches  gap cm: median 95%% most | goes through before the touch | body cut before the touch (cm deep < 5) | own body\n");
 for(int x=0;x<nf;x++)for(int y=0;y<nf;y++){int S[2]={!strcmp(a[x+2],"st"),!strcmp(a[y+2],"st")},F[2]={x,y};static float g[4096];int n=0,thr=0,cut=0,far=0;int wl[4]={0};char ex[300]="";
  for(int k=0;k<nbt;k++){int press=!strcmp(bt[k].k,"kh");if(!(strchr("skpq",bt[k].k[0])&&!bt[k].k[1])&&!press)continue;int t=bt[k].t1,w=bt[k].att;Bl b[2];for(int q=0;q<2;q++)b[q]=blade(F[q],q,t,S[q]);float best=1e9,s,z;int bi=0,bj=0;
   for(int i=0;i<b[0].n;i++)for(int j=0;j<b[1].n;j++){float d=ss2(b[0].p[i],b[0].u[i],S[0]?32:36,b[1].p[j],b[1].u[j],S[1]?32:36,&s,&z);if(d<best){best=d;bi=i;bj=j;}}g[n++]=best/.365f;if(best/.365f>6){far++;if(strlen(ex)<250)sprintf(ex+strlen(ex)," %s%s@%d:%.0f",bt[k].k,bt[k].l,t,best/.365f);}
   // the side of the other blade: must not change before the touch
   int sg=0,hit=0;float dep=9e9;for(int i=t-14;i<=t-2;i+=2){Bl e[2];for(int q=0;q<2;q++)e[q]=blade(F[q],q,i,S[q]);for(int p=0;p<b[w].n;p++)for(int r=0;r<b[1-w].n;r++){V A=e[w].p[p],U=e[w].u[p],C=e[1-w].p[r],D=e[1-w].u[r];
      float d=ss2(A,U,S[w]?32:36,C,D,S[1-w]?32:36,&s,&z);if(i<t-2){Bl h[2];for(int q=0;q<2;q++)h[q]=blade(F[q],q,i+2,S[q]);float s2,z2;ss2(h[w].p[p],h[w].u[p],S[w]?32:36,h[1-w].p[r],h[1-w].u[r],S[1-w]?32:36,&s2,&z2);V n0=cross(U,D),n1=cross(h[w].u[p],h[1-w].u[r]);float v0=dot(sub(add(A,mul(U,s)),add(C,mul(D,z))),n0),v1=dot(sub(add(h[w].p[p],mul(h[w].u[p],s2)),add(h[1-w].p[r],mul(h[1-w].u[r],z2))),n1);float L=S[w]?32:36,K=S[1-w]?32:36;if(v0*v1*dot(n0,n1)<0&&s>1&&s<L-1&&z>1&&z<K-1&&s2>1&&s2<L-1&&z2>1&&z2<K-1)hit=1;}}
     for(int p=0;p<b[w].n;p++)for(int r=0;r<6;r++){V A=xf(mm(F[1-w],1-w,i,bo[2*r]),bs[bo[2*r]]),C=xf(mm(F[1-w],1-w,i,bo[2*r+1]),bs[bo[2*r+1]]),D=sub(C,A);float l=len(D);float d=ss2(e[w].p[p],e[w].u[p],S[w]?32:36,A,mul(D,1/l),l,&s,&z);if(d<dep)dep=d;}}
   thr+=hit;cut+=dep<1.8f;}
  for(int i=1;i<n;i++)for(int j=i;j&&g[j]<g[j-1];j--){float q=g[j];g[j]=g[j-1];g[j-1]=q;}
  int own=0;for(int w=0;w<2;w++)for(int i=0;i<N;i+=2){Bl b=blade(F[w],w,i,S[w]);float s,z;int h=0;for(int p=0;p<b.n;p++)for(int r=0;r<6;r++){V A=xf(mm(F[w],w,i,bo[2*r]),bs[bo[2*r]]),C=xf(mm(F[w],w,i,bo[2*r+1]),bs[bo[2*r+1]]),D=sub(C,A);float l=len(D);if(ss2(b.p[p],b.u[p],S[w]?32:36,A,mul(D,1/l),l,&s,&z)<2.6f)h=1;}own+=h;}
  printf("%4s %4s | %d  %.1f %.1f %.1f (%d over 6)%s | %d | %d | %d frames\n",a[x+2],a[y+2],n,g[n/2],g[(int)(n*.95)],g[n-1],far,ex,thr,cut,own);}
}
