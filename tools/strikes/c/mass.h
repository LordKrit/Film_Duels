// the weight of the body: 15 parts, their masses (guide, Winter), centre of mass, and what the ground has to carry
#include "rig.h"
#define NP 16
static int pa[NP],pb[NP];static float pm[NP],pf[NP];static int npart;static int fA[2],hA;
static void part(const char*a,const char*b,float m,float f){pa[npart]=B(a);pb[npart]=B(b);pm[npart]=m;pf[npart++]=f;}
static void parts(void){npart=0;part("pelvis","thoracic",.30f,.35f);part("thoracic","cervical",.20f,.55f);part("cervical","cranium",.081f,1.3f);
 part("lfemurYZ","ltibia",.10f,.433f);part("rfemurYZ","rtibia",.10f,.433f);part("ltibia","ltalus",.0465f,.433f);part("rtibia","rtalus",.0465f,.433f);part("ltalus","ltalus",.0145f,0);part("rtalus","rtalus",.0145f,0);
 part("lhumerus","lradius",.028f,.436f);part("rhumerus","rradius",.028f,.436f);part("lradius","lhand",.016f,.43f);part("rradius","rhand",.016f,.43f);part("lhand","lhand",.006f,0);part("rhand","rhand",.006f+.016f,0);fA[0]=B("ltalus");fA[1]=B("rtalus");hA=B("rhand");
 float t=0;for(int i=0;i<npart;i++)t+=pm[i];for(int i=0;i<npart;i++)pm[i]/=t;}
static V com(int w,int i){V c=v(0,0,0);for(int k=0;k<npart;k++){V a=jt(w,i,pa[k]),b=jt(w,i,pb[k]);c=add(c,mul(add(a,mul(sub(b,a),pf[k])),pm[k]));}return c;}
static const V HEEL={0,2.2f,-4.5f},BALL={0,-6.5f,-4.5f};
static V sole(int w,int i,int f,int e){return xf(m(w,i,fA[f]),add(bs[fA[f]],e?BALL:HEEL));}
// distance (units) of a point on the floor from what the soles on the ground span; 0 inside. feet are 9 cm wide
static float outside(V p,V*q,int n){float best=1e9f;for(int a=0;a<n;a++)for(int b=a;b<n;b++){V d=sub(q[b],q[a]);d.z=0;V e=sub(p,q[a]);e.z=0;float t=dot(d,d)>1e-6f?clampf(dot(e,d)/dot(d,d),0,1):0;float l=len(sub(e,mul(d,t)));if(l<best)best=l;}
 // inside the polygon of all points? (every point pair as an edge)
 int out=0;for(int a=0;a<n&&!out;a++)for(int b=0;b<n;b++)if(a!=b){V d=sub(q[b],q[a]);int side=1;for(int k=0;k<n;k++){V e=sub(q[k],q[a]);if(d.x*e.y-d.y*e.x<-1e-4f){side=0;break;}}if(side){V e=sub(p,q[a]);if(d.x*e.y-d.y*e.x<0){out=1;break;}}}
 if(!out&&n>2)return 0;return fmaxf(0,best-1.6f);}
