// last pass over the clips, by the guide: elbows free of the body (p. 64-78), breath in the pauses (p. 38-47), then the checks
#include "rig.h"
static float*W1(void){return calloc(N,4);}
static int guard(const char*k){return !strcmp(k,"G")||!strcmp(k,"C")||!strcmp(k,"A")||k[0]=='H'||k[0]=='K'||k[0]=='X';}
// turn a bone and what hangs on it so that the point p comes into the direction of q, seen from its joint J
static void aim(int w,int i,int b,V J,V p,V q){V a=nrm(sub(p,J)),d=nrm(sub(q,J)),x=cross(a,d);float l=len(x);if(l<1e-6f)return;turn(w,i,b,x,atan2f(l,dot(a,d)),J);}
// the hips rise and sink by dz, the feet stay where they are (the knee gives)
static int LH[2],LK[2],LA[2];
static void rise(int w,int i,float dz){M34 keep[2][16];int id[2][16],n[2]={0,0};V A[2];for(int f=0;f<2;f++){A[f]=jt(w,i,LA[f]);for(int b=0;b<NB;b++)if(below(b,LA[f])&&n[f]<16){id[f][n[f]]=b;memcpy(keep[f][n[f]++],m(w,i,b),sizeof(M34));}}
 shift(w,i,bP,v(0,0,dz));
 for(int f=0;f<2;f++){V H=jt(w,i,LH[f]),K=jt(w,i,LK[f]),T=jt(w,i,LA[f]);float U=len(sub(K,H)),L=len(sub(T,K));V h=sub(A[f],H);float d=fminf(len(h),.996f*(U+L));V n_=nrm(h);float x=(U*U-L*L+d*d)/(2*d),r=sqrtf(fmaxf(U*U-x*x,.001f));V o=sub(K,H);o=nrm(sub(o,mul(n_,dot(o,n_))));V k=add(H,add(mul(n_,x),mul(o,r)));
  aim(w,i,LH[f],H,K,k);aim(w,i,LK[f],jt(w,i,LK[f]),jt(w,i,LA[f]),A[f]);for(int j=0;j<n[f];j++)memcpy(m(w,i,id[f][j]),keep[f][j],sizeof(M34));}}
// the elbow on its circle: the way with the least movement that stays near the wanted direction and out of the body (best path over the whole clip)
#define KA 72
static void path(int w,int s,float*t,V*D0,V*D1){float*C=malloc(4*KA),*C2=malloc(4*KA);signed char*bk=malloc((size_t)N*KA);static V E0[KA],E1[KA];float ca[KA],sa[KA];for(int k=0;k<KA;k++)ca[k]=cosf(k*6.283185f/KA),sa[k]=sinf(k*6.283185f/KA);
 for(int i=0;i<N;i++){Arm x=arm(w,i,s,6);V h=sub(x.H,x.S),n=nrm(h);float U=len(sub(x.E,x.S)),L=len(sub(x.H,x.E)),d=fminf(len(h),.995f*(U+L)),mm=(U*U-L*L+d*d)/(2*d),r=sqrtf(fmaxf(U*U-mm*mm,.01f));V so=sub(x.S,x.mid);
  for(int k=0;k<KA;k++){V e=add(add(so,mul(n,mm)),mul(add(mul(D0[i],ca[k]),mul(D1[i],sa[k])),r));e=v(dot(e,x.out)/CM,dot(e,x.up)/CM,dot(e,x.fw)/CM);E1[k]=e;float dv=1-cosf(k*6.283185f/KA-t[i]),rr=r/CM;float in=0;if(e.y<-6){float q=sqrtf(e.x*e.x/(24*24.f)+e.z*e.z/(19*19.f));if(q<1)in=(1-q)*(1-q)*260;}
   float up=fmaxf(0,e.y-6);C2[k]=7.f*dv*rr*rr/150+in+up*up*.02f;}
  if(!i){memcpy(C,C2,4*KA);memcpy(E0,E1,sizeof E1);continue;}
  float C3[KA];for(int k=0;k<KA;k++){float b=1e30f;int bi=0;for(int j=0;j<KA;j++){V q=sub(E1[k],E0[j]);float z=C[j]+.45f*dot(q,q);if(z<b){b=z;bi=j;}}C3[k]=b+C2[k];bk[(size_t)i*KA+k]=bi;}memcpy(C,C3,4*KA);memcpy(E0,E1,sizeof E1);}
 int k=0;for(int j=1;j<KA;j++)if(C[j]<C[k])k=j;for(int i=N-1;i>=0;i--){t[i]=k*6.283185f/KA;if(i)k=bk[(size_t)i*KA+k];}
 for(int i=1;i<N;i++)t[i]=t[i-1]+remainderf(t[i]-t[i-1],6.283185f);free(C);free(C2);free(bk);}
int main(int c,char**a){load(a[1]);bones();int hang[2]={B("rhang_tag_bone"),B("lhang_tag_bone")};   // the hilt hangs from the forearm in this skeleton, not from the hand
 LH[0]=B("lfemurYZ");LH[1]=B("rfemurYZ");LK[0]=B("ltibia");LK[1]=B("rtibia");LA[0]=B("ltalus");LA[1]=B("rtalus");int cran=B("cranium"),cerv=B("cervical");
 int touch[4096],nt=0;for(int k=0;k<nbt;k++)if(strchr("skpq",bt[k].k[0])&&(!bt[k].k[1]||!strcmp(bt[k].k,"kh")))touch[nt++]=bt[k].t1;
 float*free_=W1();                                             // 1 in a strike, 0 in the guard: there the arm may rest
 for(int k=0;k<nbt;k++)for(int i=bt[k].t0+1;i<=bt[k].t1&&i<N;i++)free_[i]=!guard(bt[k].k);
 float*keep=W1();for(int k=0;k<nbt;k++)if(!strcmp(bt[k].k,"Yf"))for(int i=bt[k].t0+1;i<=bt[k].t1&&i<N;i++)keep[i]=1;smooth(keep,N,5);   // out of the film: the elbow stays where it was seen
 float*slow=W1();memcpy(slow,free_,4*N);smooth(free_,N,4);smooth(slow,N,10);
 float most=0,moved=0;long cnt=0;
 for(int w=0;w<2;w++){
  // ---- elbows: shoulder and hand stay, the elbow stands on its circle where the guide puts it (p. 69). two hands on the grip:
  // front arm 10 degrees out, rear arm 0; one hand: the natural direction; and always far enough out for 35 degrees at the armpit
  for(int s=0;s<2;s++){float*t=W1(),*w_=W1();V*D0=calloc(N,sizeof(V)),*D1=calloc(N,sizeof(V));
   for(int i=0;i<N;i++){Arm x=arm(w,i,s,6);V h=sub(x.H,x.S);float U=len(sub(x.E,x.S)),L=len(sub(x.H,x.E)),d=fminf(len(h),.995f*(U+L));V n=nrm(h);float mm=(U*U-L*L+d*d)/(2*d),r=sqrtf(fmaxf(U*U-mm*mm,.01f));
    float nu=dot(n,x.up),b=ss((nu-.30f)/.45f);V ref=add(mul(x.up,-(1-b)),mul(add(mul(x.out,.75f),mul(x.fw,.66f)),b));float hang=ss((-nu-.78f)/.20f);ref=add(ref,mul(add(mul(x.fw,-.85f),mul(x.out,.45f)),1.6f*hang));   // the hand hangs under the shoulder: "down" says nothing there, the elbow points back and out
    ref=sub(ref,mul(n,dot(ref,n)));float k=len(ref);V w0=nrm(ref),w1=mul(cross(n,w0),s?1:-1);D0[i]=w0;D1[i]=w1;
    float a_=dot(h,x.out)/(U+L),o=dot(h,x.up)/(U+L),v_=dot(h,x.fw)/(U+L);V p=add(add(mul(x.out,.7f+.3f*a_+.7f*o),mul(x.up,-1-.5f*a_-.7f*o-.2f*v_)),mul(x.fw,-.5f-.7f*a_-.2f*o+.4f*v_));
    float one=ss((len(sub(jt(w,i,bW[0]),jt(w,i,bW[1])))-8)/5),want=(1-one)*(s?0:10*.0174533f)+one*clampf(atan2f(dot(p,w1),dot(p,w0)),-.6f,1.4f);
    {V pg=add(add(mul(x.out,.6f-.25f*a_+.1f*v_),mul(x.up,-.35f-.2f*a_-.3f*v_)),mul(x.fw,-.1f-.5f*a_+.75f*o+.25f*v_));float g_=clampf(atan2f(dot(pg,w1),dot(pg,w0)),-.5f,1.75f);want+=(g_-want)*slow[i]*.85f;}   // the strike: the direction measured on the professional clips (p. 99)
    float A=(20+25*free_[i])*.0174533f,kk=sqrtf(fmaxf(1-nu*nu,1e-4f)),q=(mm*nu+U*cosf(A))/(r*kk);float lo=b>.2f||q>=1?0:q<=-1?1.6f:acosf(q);lo=fminf(lo,1.6f)*ss((x.flex-22)/18)*(1-hang);if(want<lo)want=lo;t[i]=want;w_[i]=ss((x.flex-6)/14);}
   path(w,s,t,D0,D1);
   // where the hand passes close to the shoulder the circle turns wildly: there the elbow itself takes the short, smooth way (seen from the chest)
   V*W_=calloc(N,sizeof(V)),*Z=calloc(N,sizeof(V));float*fo=W1();
   for(int i=0;i<N;i++){Arm x=arm(w,i,s,6);V h=sub(x.H,x.S),n=nrm(h);float U=len(sub(x.E,x.S)),L=len(sub(x.H,x.E)),d=fminf(len(h),.995f*(U+L)),mm=(U*U-L*L+d*d)/(2*d),r=sqrtf(fmaxf(U*U-mm*mm,.01f));V go=add(mul(D0[i],cosf(t[i])),mul(D1[i],sinf(t[i])));go=nrm(sub(go,mul(n,dot(go,n))));V e=add(mul(n,mm),mul(go,r));Z[i]=v(dot(e,x.out),dot(e,x.up),dot(e,x.fw));if(keep[i]>.01f){V f_=sub(x.E,x.S);V zf=v(dot(f_,x.out),dot(f_,x.up),dot(f_,x.fw));float q=.72f*keep[i];Z[i]=add(mul(Z[i],1-q),mul(zf,q));}fo[i]=ss((.72f-x.reach)/.30f);}
   {float*k=W1();for(int i=0;i<N;i++)for(int j=-7;j<=7;j++)if(i+j>=0&&i+j<N&&fo[i+j]>k[i])k[i]=fo[i+j];memcpy(fo,k,4*N);free(k);}smooth(fo,N,3);
   for(int i=0;i<N;i++){float sg=2.2f+2.0f*fo[i],t_=0;V q=v(0,0,0);int R=(int)(3*sg)+1;for(int j=-R;j<=R;j++){int q_=i+j<0?0:i+j>=N?N-1:i+j;float k=expf(-.5f*j*j/(sg*sg));q=add(q,mul(Z[q_],k));t_+=k;}W_[i]=mul(q,1/t_);}
   for(int i=0;i<N;i++){Arm x=arm(w,i,s,6);V n=nrm(sub(x.H,x.S)),u=sub(x.E,x.S);u=sub(u,mul(n,dot(u,n)));if(len(u)<.05f)continue;V go=add(add(mul(x.out,W_[i].x),mul(x.up,W_[i].y)),mul(x.fw,W_[i].z));go=sub(go,mul(n,dot(go,n)));if(len(go)<.02f)continue;go=nrm(go);float an=atan2f(dot(cross(u,go),n),dot(u,go));
     M34 keep[64];int id[64],q=0;for(int b=0;b<NB;b++)if(below(b,bW[s])||b==hang[s]||below(b,hang[s])){id[q]=b;memcpy(keep[q++],m(w,i,b),sizeof(M34));}
     turn(w,i,bH[s],n,an,x.S);for(int j=0;j<q;j++)memcpy(m(w,i,id[j]),keep[j],sizeof(M34));if(fabsf(an)>most)most=fabsf(an);moved+=fabsf(an);cnt++;}
   free(t);free(w_);free(W_);free(Z);free(fo);free(D0);free(D1);}
  // ---- breath as in the stances of the professional clips (p. 57-64): in and out equally long, 20 a minute in the guard, no two alike.
  // the whole man rises: hips first, then the shoulders, the hands last; the head rises less than the shoulders. out with every touch
  float*br=W1(),*on=W1();for(int k=0;k<nbt;k++)if(!strcmp(bt[k].k,"G")||bt[k].k[0]=='H'||!strcmp(bt[k].k,"C")||!strcmp(bt[k].k,"A")||!strcmp(bt[k].k,"L"))for(int i=bt[k].t0+4;i<=bt[k].t1&&i<N;i++)on[i]=1;smooth(on,N,6);
  float ph=w?.37f:0;for(int i=0;i<N;i++){float rate=21*(1+.12f*sinf(i*.0031f+w));ph+=rate/60/60;for(int k=0;k<nt;k++)if(touch[k]==i)ph=floorf(ph)+.55f;float p=ph-floorf(ph);br[i]=powf(sinf(3.14159f*p),2)*(1+.18f*sinf(i*.0047f+2*w))*on[i];}
  smooth(br,N,1.5f);
  for(int i=0;i<N;i++){float hp=br[i+4<N?i+4:N-1],ch=br[i>3?i-3:0],sh=br[i];if(hp<.004f&&ch<.004f&&sh<.004f)continue;rise(w,i,.9f*CM*hp);M34*q=m(w,i,bT);V o=col(q,0),up=col(q,2),J=jt(w,i,bT);
    turn(w,i,bT,o,-1.5f*.0174533f*ch,J);                                    // the chest opens by 1.5 degrees
    V J2=jt(w,i,cerv);turn(w,i,cerv,o,1.2f*.0174533f*ch,J2);                // the neck turns back: the eyes stay level
    for(int s=0;s<2;s++)shift(w,i,bH[s],mul(up,1.2f*CM*sh));}
  free(br);free(on);}
 printf("%s: elbows turned in %.1f %% of the frames, %.0f degrees on average, %.0f at most\n",a[1],100.f*cnt/(4*N),cnt?moved/cnt*57.3f:0,most*57.3f);
 // ---- checks
 float ej=0;int bad=0,run=0,worst=0;for(int w=0;w<2;w++)for(int s=0;s<2;s++)for(int i=2;i<N;i++){V d=sub(jt(w,i,bE[s]),jt(w,i-2,bE[s]));V b=sub(jt(w,i,bT),jt(w,i-2,bT));float l=len(sub(d,b))/CM;if(l>ej)ej=l;bad+=l>12;}
 for(int w=0;w<2;w++)for(int s=0;s<2;s++)for(int i=0;i<N;i++){Arm x=arm(w,i,s,6);if(x.pit<33&&x.flex>62&&free_[i]>.9f){if(++run>worst)worst=run;}else run=0;}
 printf("elbow against the chest: at most %.1f cm a frame (%d over 12), longest stuck arm in a strike %d frames\n",ej,bad,worst/2);
 char f[256];sprintf(f,"%s.out",a[1]);FILE*h=fopen(f,"wb");fwrite(P,sizeof(M34),(size_t)2*N*NB,h);fclose(h);}
