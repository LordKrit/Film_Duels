// twin strikes.fdl : for every touch where the man with the staff strikes, find the strike of a second man (out of the guard) that meets the other end
#include "rig.h"
static int bHB;static V BA0={-20.079641f,-3.504111f,37.484693f},BA1={-20.143368f,-4.489259f,37.644138f};
#define DZ -27.53f
static float ss2(V p,V u,float l,V q,V v_,float k){V w=sub(p,q);float b=dot(u,v_),d=dot(u,w),e=dot(v_,w),D=fmaxf(1-b*b,1e-4f);float s=clampf((b*e-d)/D,0,l),t=clampf(e+b*s,0,k);s=clampf(b*t-d,0,l);return len(sub(add(p,mul(u,s)),add(q,mul(v_,t))));}
typedef struct{int l,from,sw,part,f,t,e;}Mv;static Mv g[8];static Mv mv[4096];static int nm_=0;static float path[20000][8];static float con[20000][3];static char hc[20000];
static M34*S[2],*G;static int n0,n1;
static M34*st(int w,int fr,int b){int k=fr*2;int s=k>=n0;if(s)k-=n0;return &S[s][((size_t)w*(s?n1:n0)+k)*NB+b];}
int main(int c,char**a){load("q10");n0=N;G=P;bHB=B("rhang_tag_bone");M34*keep=P;{FILE*h=fopen("r10.bin","rb");int q[2];fread(q,4,2,h);n1=q[0];fclose(h);}
 const char*fn[2]={"qst.out","rst.out"};for(int s=0;s<2;s++){size_t z=(size_t)2*(s?n1:n0)*NB;S[s]=malloc(z*sizeof(M34));FILE*h=fopen(fn[s],"rb");if(!h){perror(fn[s]);return 1;}fread(S[s],sizeof(M34),z,h);fclose(h);}{FILE*h=fopen("q10.out","rb");fread(G,sizeof(M34),(size_t)2*n0*NB,h);fclose(h);}
 FILE*f=fopen(a[1],"r");char L[400],k[32];Mv m;while(fgets(L,400,f)){int i,w,q;float p[8];if(sscanf(L,"p %d %f %f %f %f %f %f %f %f",&i,p,p+1,p+2,p+3,p+4,p+5,p+6,p+7)==9)memcpy(path[i],p,32);else if(sscanf(L,"contact %d %d %f %f %f %d",&i,&w,p,p+1,p+2,&q)==6){memcpy(con[i],p,12);hc[i]=1;}
  else if(sscanf(L,"%31s %d %d %d %d %d %d %d",k,&m.l,&m.from,&m.sw,&m.part,&m.f,&m.t,&m.e)==8){if(!strcmp(k,"strike")&&m.from==-1&&!m.sw)g[m.l]=m;if(!strcmp(k,"strike")||!strcmp(k,"press")||!strncmp(k,"step",4)||!strncmp(k,"side",4)||!strcmp(k,"riposte")||!strcmp(k,"answer"))mv[nm_++]=m;}}fclose(f);
 int bo[]={B("cranium"),B("cervical"),B("cervical"),B("pelvis"),B("lfemurYZ"),B("ltibia"),B("rfemurYZ"),B("rtibia"),B("lhumerus"),B("lradius"),B("rhumerus"),B("rradius")};
 f=fopen(a[1],"a");int ok=0,left=0;static char done[20000];
 for(int i=0;i<nm_;i++){m=mv[i];if(done[m.t]||!hc[m.t]||m.t*2>=n0+n1)continue;int w=m.part;M34*h=st(w,m.t,bHB);V A=xf(h,BA0),U=nrm(sub(xf(h,BA1),A));V X=v(con[m.t][0],con[m.t][1],con[m.t][2]-DZ);if(dot(sub(X,A),U)>0)U=mul(U,-1);   // U: along the end that is free
  V root=v(path[m.t][w*4],path[m.t][w*4+1],0),foe=v(path[m.t][(1-w)*4],path[m.t][(1-w)*4+1],0);V fw=nrm(sub(foe,root));float best=1e9;float o[3];int bl=-1;
  for(float s=16;s<=40;s+=2){V Y=add(A,mul(U,s));for(int l=0;l<8;l++){Mv*q=&g[l];int p=q->part;float hz=fabsf(con[q->t][2]-(Y.z+DZ));if(hz>5)continue;
    for(int d=0;d<360;d+=3){float r=d*.0174533f,cs=cosf(r),sn=sinf(r);float cx=con[q->t][0],cy=con[q->t][1];float tx=Y.x-(cx*cs-cy*sn),ty=Y.y-(cx*sn+cy*cs);float*pp=path[q->t]+p*4;V R=v(tx+pp[0]*cs-pp[1]*sn,ty+pp[0]*sn+pp[1]*cs,0);float yaw=(pp[2]+d)*.0174533f;V to=sub(root,R);float dist=len(to);to=nrm(to);float face=acosf(clampf(cosf(yaw)*to.x+sinf(yaw)*to.y,-1,1))*57.3f;
     float back=dot(nrm(sub(R,root)),fw);if(dist<36||dist>78||face>38||back>-.05f||len(sub(R,foe))<62)continue;
     // his blade must stop at the staff and not in the man
     M34*b=&G[((size_t)p*n0+q->t*2)*NB+bHB];V ba=xf(b,BA0),bu=nrm(sub(xf(b,BA1),ba));ba=v(tx+ba.x*cs-ba.y*sn,ty+ba.x*sn+ba.y*cs,ba.z);bu=v(bu.x*cs-bu.y*sn,bu.x*sn+bu.y*cs,bu.z);float cl=1e9;for(int z=0;z<6;z++){V E=xf(st(w,m.t,bo[2*z]),bs[bo[2*z]]),F=xf(st(w,m.t,bo[2*z+1]),bs[bo[2*z+1]]);V D=sub(F,E);float ln=len(D);float x=ss2(ba,bu,36,E,mul(D,1/ln),ln);if(x<cl)cl=x;}if(cl<3.2f)continue;
     float cost=hz*1.2f+face*.12f+fabsf(s-26)*.15f+fabsf(dist-52)*.10f+(back+1)*2+fmaxf(0,6-cl)*1.5f+fabsf(dot(bu,U))*4;if(cost<best){best=cost;bl=l;o[0]=tx;o[1]=ty;o[2]=d;}}}}
  if(bl<0){left++;continue;}done[m.t]=1;ok++;fprintf(f,"twin %d %d %.2f %.2f %.0f\n",m.t,bl,o[0],o[1],o[2]);}
 fclose(f);printf("touches with a second man on the other end: %d, without: %d\n",ok,left);}
