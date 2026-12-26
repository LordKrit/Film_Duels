// is there weight in it? usage: mass SET [out]. what the ground would have to do for this motion to be real
#include "mass.h"
static int cmp(const void*a,const void*b){float d=*(float*)a-*(float*)b;return d<0?-1:d>0;}
static float buf[400000];static int nb_;static void put(float x){if(nb_<400000)buf[nb_++]=x;}static float pc(float p){if(!nb_)return 0;qsort(buf,nb_,4,cmp);return buf[(int)(p*(nb_-1))];}
typedef struct{char k[8];float s,b;int n;}Bad;static Bad bad[200];static int nbad;
int main(int c,char**a){load(a[1]);if(c>2){char f[256];sprintf(f,"%s.out",a[1]);FILE*h=fopen(f,"rb");size_t k=fread(P,sizeof(M34),(size_t)2*N*NB,h);fclose(h);if(k!=(size_t)2*N*NB)return puts("short"),1;}
 bones();parts();const float G=800.f*0+9.81f*U_,DT=1/60.f;float floor_=1e9f;for(int w=0;w<2;w++)for(int i=0;i<N;i++)for(int f=0;f<2;f++)floor_=fminf(floor_,fminf(sole(w,i,f,0).z,sole(w,i,f,1).z));printf("lowest sole %.1f ",floor_);{nb_=0;for(int w=0;w<2;w++)for(int i=0;i<N;i+=2)for(int f=0;f<2;f++)put(fminf(sole(w,i,f,0).z,sole(w,i,f,1).z));floor_=pc(.10f);printf("floor %.1f\n",floor_);nb_=0;}
 float*of=calloc(2*N,4),*fz=calloc(2*N,4);char*air=calloc(2*N,1);V*C=calloc(2*N,sizeof(V)),*A=calloc(2*N,sizeof(V));
 for(int w=0;w<2;w++){float*x[3];for(int k=0;k<3;k++)x[k]=calloc(N,4);for(int i=0;i<N;i++){V q=com(w,i);C[w*N+i]=q;x[0][i]=q.x;x[1][i]=q.y;x[2][i]=q.z;}for(int k=0;k<3;k++)smooth(x[k],N,2.0f);
  for(int i=1;i<N-1;i++){V q=v((x[0][i+1]-2*x[0][i]+x[0][i-1])/(DT*DT),(x[1][i+1]-2*x[1][i]+x[1][i-1])/(DT*DT),(x[2][i+1]-2*x[2][i]+x[2][i-1])/(DT*DT));A[w*N+i]=q;V p[4];int n=0;for(int f=0;f<2;f++)for(int e=0;e<2;e++){V s=sole(w,i,f,e);if(s.z<floor_+1.3f){p[n++]=s;}}
   float g=(G+q.z);fz[w*N+i]=g/G;if(!n){air[w*N+i]=1;of[w*N+i]=0;continue;}float h=(C[w*N+i].z-floor_)/fmaxf(g,.35f*G);V z=v(C[w*N+i].x-h*q.x,C[w*N+i].y-h*q.y,floor_);of[w*N+i]=outside(z,p,n)/CM;}
  for(int k=0;k<3;k++)free(x[k]);}
 nb_=0;for(int i=0;i<2*N;i++)if(!air[i])put(of[i]);float m_=pc(.5f),h_=pc(.8f),n_=pc(.95f);int o5=0,o15=0,al=0;for(int i=0;i<2*N;i++)if(!air[i]){al++;o5+=of[i]>5;o15+=of[i]>15;}
 printf("%s balance: pressure point outside the feet %.1f / %.1f / %.1f cm (50 80 95 %%), over 5 cm %.1f %%, over 15 cm %.1f %% of the time\n",a[1],m_,h_,n_,100.f*o5/al,100.f*o15/al);
 nb_=0;int fl=0;for(int i=0;i<2*N;i++)if(air[i]){put(fz[i]);fl++;}if(fl){m_=pc(.5f);n_=pc(.9f);printf("  in the air %d samples: carried by nothing %.2f / %.2f of his weight (should be 0)\n",fl,m_,n_);}
 nb_=0;for(int i=0;i<2*N;i++)if(!air[i])put(fz[i]);m_=pc(.01f);h_=pc(.05f);n_=pc(.95f);printf("  weight on the ground %.2f (1 %%) %.2f (5 %%) %.2f (95 %%) %.2f (99 %%)\n",m_,h_,n_,pc(.99f));
 for(int k=0;k<nbt;k++)for(int w=0;w<2;w++){char nm_[8];snprintf(nm_,8,"%.4s%c",bt[k].k,(w==bt[k].att)?'s':'o');int j=0;while(j<nbad&&strcmp(bad[j].k,nm_))j++;if(j==nbad&&nbad<199)strcpy(bad[nbad++].k,nm_);for(int i=bt[k].t0+1;i<=bt[k].t1&&i<N;i++)if(!air[w*N+i]){bad[j].s+=of[w*N+i];bad[j].b+=of[w*N+i]>8;bad[j].n++;}}
 printf("  by kind (cm mean, %% over 8):");for(int j=0;j<nbad;j++)if(bad[j].n>60)printf(" %s %.0f/%.0f%%",bad[j].k,bad[j].s/bad[j].n,100*bad[j].b/bad[j].n);puts("");
 // strikes: way of the pelvis, drop after the touch, share of the weight on the front foot, body's way after the touch, blade speeds
 float s1=0,s2=0,s3=0,s4=0;int n=0;for(int k=0;k<nbt;k++)if(!strcmp(bt[k].k,"s")){int w=bt[k].att,t=bt[k].t1;if(t+14>=N)continue;V p0=jt(w,bt[k].t0,bP),p1=jt(w,t,bP);V d=sub(p1,p0);d.z=0;s1+=len(d);float lo=1e9;for(int i=t;i<t+10;i++)lo=fminf(lo,jt(w,i,bP).z);s2+=p1.z-lo;float hi=-1e9;for(int i=bt[k].t0;i<t;i++)hi=fmaxf(hi,jt(w,i,bP).z);s3+=hi-p1.z;V q=com(w,t),r=jt(w,t,fA[0]),f=jt(w,t,fA[1]);V b=sub(f,r);b.z=0;V e=sub(q,r);e.z=0;s4+=dot(e,b)/fmaxf(dot(b,b),1);n++;}
 printf("  strike: hips travel %.0f cm, come down %.1f cm into it, %.1f cm more after the touch, weight on the front foot %.0f %%\n",s1/n/CM,s3/n/CM,s2/n/CM,100*s4/n);
 return 0;}
