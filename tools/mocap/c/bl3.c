// blades out of the picture: rgb24 960x540 on stdin, hands and torso from FILE (floats), one colour test per man, best path over the take
// bl3 pose.bin N colA colB staff(0/1 for man B) out.bin
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define W 960
#define H 540
#define NA 120
#define K 14
typedef struct{float s,a,x,y,r0,r1,b0,b1;}C;   // score, angle, origin, start, end, the other blade's start and end (staff)
static unsigned char im[W*H*3];static signed char mk[2][W*H];
static void hsv(const unsigned char*p,int*h,int*s,int*v){int r=p[0],g=p[1],b=p[2],M=r>g?(r>b?r:b):(g>b?g:b),m=r<g?(r<b?r:b):(g<b?g:b),d=M-m;*v=M;*s=M?255*d/M:0;float x=0;if(d){if(M==r)x=60.f*(g-b)/d;else if(M==g)x=120+60.f*(b-r)/d;else x=240+60.f*(r-g)/d;if(x<0)x+=360;}*h=(int)x;}
static int col(const char*c,const unsigned char*p){int h,s,v;hsv(p,&h,&s,&v);
  if(!strcmp(c,"red"))return (h>=338||h<=22)&&s>110&&v>150;
  if(!strcmp(c,"blue"))return h>=185&&h<=245&&s>95&&v>150;
  if(!strcmp(c,"yellow"))return h>=26&&h<=64&&s>110&&v>205;
  if(!strcmp(c,"green"))return h>=80&&h<=165&&s>60&&v>150;
  if(!strcmp(c,"aqua"))return h>=130&&h<=219&&s>40&&v>105;
  if(!strcmp(c,"mag"))return (h>=252||h<=14)&&s>45&&v>105;
  if(!strcmp(c,"pink"))return (h>=300||h<=14)&&s>70&&v>140;return 0;}
static float smp(const float*S,float x,float y){int i=(int)(x+.5f),j=(int)(y+.5f);return i<0||j<0||i>=W||j>=H?-.1f:S[j*W+i];}
static float ray(const float*S,float qx,float qy,float a,float tor,float gap,float*r0,float*r1,float maxl){
  float ca=cosf(a),sa=sinf(a),cs=0,best=0,e=0;int st=-1;float st_=0;*r0=*r1=0;
  for(float r=0;r<maxl*tor;r+=2){float x=qx+ca*r,y=qy+sa*r,v=fmaxf(smp(S,x,y),fmaxf(smp(S,x-sa*1.5f,y+ca*1.5f),smp(S,x+sa*1.5f,y-ca*1.5f)));if(r<gap*tor&&v<-.12f)v=-.12f;if(v>.5f&&st<0){st=1;st_=r;}cs+=v;if(cs>best){best=cs;e=r;}}
  if(st<0||st_>(gap+.6f)*tor||e<=st_)return 0;*r0=st_;*r1=e;return best*2/tor;}
int cmp(const void*a,const void*b){float x=((C*)a)->s,y=((C*)b)->s;return x<y?1:x>y?-1:0;}
int main(int c,char**v){int N=atoi(v[2]);const char*cl[2]={v[3],v[4]};int stf=atoi(v[5]);FILE*f=fopen(v[1],"rb");float*P=malloc(N*2*7*4);if(fread(P,4,N*14,f)!=(size_t)N*14)return 1;fclose(f);
  C*D=calloc(N*2*(K+1),sizeof(C));int*M=calloc(N*2,4);float*S=malloc(W*H*4);C cand[8000];
  for(int i=0;i<N;i++){if(fread(im,1,sizeof im,stdin)!=sizeof im){N=i;break;}
    for(int w=0;w<2;w++)for(int j=0;j<W*H;j++)mk[w][j]=col(cl[w],im+3*j);
    static unsigned char nr[W*H];memset(nr,0,sizeof nr);for(int y=3;y<H-3;y++)for(int x=3;x<W-3;x++)if(mk[0][y*W+x]|mk[1][y*W+x])for(int q=-3;q<=3;q++)memset(nr+(y+q)*W+x-3,1,7);
    for(int w=0;w<2;w++){float*p=P+(i*2+w)*7;float tor=fmaxf(p[4],40);   // right hand xy, left hand xy, torso, valid, 0 
      for(int j=0;j<W*H;j++){int mn=im[3*j]<im[3*j+1]?im[3*j]:im[3*j+1];if(im[3*j+2]<mn)mn=im[3*j+2];S[j]=mk[w][j]?1:(mn>200&&nr[j])?.6f:mk[1-w][j]?.25f:-.55f;}
      int n=0;if(p[5]>0){int nh=1;float hx[3]={p[0]},hy[3]={p[1]};float dh=hypotf(p[0]-p[2],p[1]-p[3]);int sf=stf&&w==1;if(dh<(sf?1.5f:.6f)*tor){hx[nh]=(p[0]+p[2])/2;hy[nh++]=(p[1]+p[3])/2;}if(sf||dh>=.6f*tor){hx[nh]=p[2];hy[nh++]=p[3];}
        for(int h=0;h<nh;h++)for(int o=-2;o<=2;o++)for(int a=0;a<NA;a++){float A=a*2*M_PI/NA,of=o*.08f*tor,qx=hx[h]-sinf(A)*of,qy=hy[h]+cosf(A)*of,r0,r1,b0=0,b1=0;float s=ray(S,qx,qy,A,tor,sf?.75f:.35f,&r0,&r1,sf?3.f:2.4f);if(s<=0)continue;if(sf){float t=ray(S,qx,qy,A+M_PI,tor,.75f,&b0,&b1,3.f);s=s+t;if(a>=NA/2&&t>0)continue;}
          if(h==2&&!sf)s*=.8f;s-=.04f*abs(o);if(n<8000)cand[n++]=(C){s,A,qx,qy,r0,r1,b0,b1};}}
      qsort(cand,n,sizeof(C),cmp);C*u=D+(i*2+w)*(K+1);int m=0;
      for(int j=0;j<n&&m<K;j++){int ok=1;for(int k=0;k<m;k++){float d=fabsf(remainderf(cand[j].a-u[k].a,2*M_PI));if(d<.12f)ok=0;}if(ok)u[m++]=cand[j];}M[i*2+w]=m;}}
  float*O=calloc(N*2*10,4);
  for(int w=0;w<2;w++){int sf=stf&&w==1;float*pc=calloc(K+1,4),*nc=calloc(K+1,4);int*B=calloc(N*(K+1),4);
    for(int i=0;i<N;i++){int m=M[i*2+w];C*u=D+(i*2+w)*(K+1);
      for(int x=0;x<=m;x++){float un=x<m?-fminf(u[x].s,sf?2.8f:1.6f)*2.2f:0;if(!i){nc[x]=un;continue;}int pm=M[(i-1)*2+w];C*d=D+((i-1)*2+w)*(K+1);float bs=1e9;int bi=0;float tor=fmaxf(P[(i*2+w)*7+4],40);
        for(int y=0;y<=pm;y++){float t;if(x==m||y==pm)t=.35f;else{float an=fabsf(remainderf(u[x].a-d[y].a,sf?M_PI:2*M_PI));float td=hypotf(u[x].x-d[y].x,u[x].y-d[y].y)/tor;t=fminf(an*1.6f,2.4f)+fminf(td*.5f,.8f);}t+=pc[y];if(t<bs){bs=t;bi=y;}}
        nc[x]=un+bs;B[i*(K+1)+x]=bi;}
      memcpy(pc,nc,(K+1)*4);}
    int k=0,m=M[(N-1)*2+w];for(int x=1;x<=m;x++)if(pc[x]<pc[k])k=x;
    for(int i=N-1;i>=0;i--){int m_=M[i*2+w];C*u=D+(i*2+w)*(K+1);if(k<m_){C q=u[k];float*o=O+(i*2+w)*10,ca=cosf(q.a),sa=sinf(q.a);o[0]=(q.x+ca*q.r0)*2;o[1]=(q.y+sa*q.r0)*2;o[2]=(q.x+ca*q.r1)*2;o[3]=(q.y+sa*q.r1)*2;o[4]=q.s;o[5]=q.a;if(q.b1>0){o[6]=(q.x-ca*q.b0)*2;o[7]=(q.y-sa*q.b0)*2;o[8]=(q.x-ca*q.b1)*2;o[9]=(q.y-sa*q.b1)*2;}}if(i)k=B[i*(K+1)+k];}
    free(pc);free(nc);free(B);}
  f=fopen(v[6],"wb");fwrite(O,4,N*20,f);fclose(f);int a=0,b=0;for(int i=0;i<N;i++){a+=O[i*20+4]>0;b+=O[i*20+14]>0;}printf("frames %d seen %.2f %.2f\n",N,a/(float)N,b/(float)N);}
