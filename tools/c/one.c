#include "rig.h"
int main(int c,char**a){load(a[1]);bones();int w=atoi(a[2]),s=atoi(a[3]),t=atoi(a[4]);M34*R=malloc((size_t)2*N*NB*sizeof(M34));char f[99];sprintf(f,"%s.out",a[1]);FILE*h=fopen(f,"rb");fread(R,sizeof(M34),(size_t)2*N*NB,h);fclose(h);
for(int i=t-8;i<=t+6;i++){printf("%d",i);for(int k=0;k<2;k++){if(k){M34*q=P;P=R;R=q;}Arm x=arm(w,i,s,6);V o=x.S;V e=sub(x.E,o),hh=sub(x.H,o);printf(" | elbow %4.0f %4.0f %4.0f hand %4.0f %4.0f %4.0f",dot(e,x.out)/CM,dot(e,x.up)/CM,dot(e,x.fw)/CM,dot(hh,x.out)/CM,dot(hh,x.up)/CM,dot(hh,x.fw)/CM);if(k){M34*q=P;P=R;R=q;}}puts("");}}
