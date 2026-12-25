#include "rig.h"
#include <strings.h>
static int cmp(const void*a,const void*b){float d=*(float*)a-*(float*)b;return d<0?-1:d>0;}
int main(int c,char**a){load(a[1]);bones();const char*set[]={"s","G","h","R","K","X","p","q","A",0};
 printf("%s, %d samples. right arm (front hand) / left arm (rear hand)\n",a[1],N);
 for(int g=0;set[g];g++)for(int role=0;role<2;role++){static float pit[2][60000],fl[2][60000],R[2][60000],rc[2][60000];int n=0,stuck[2]={0},near_[2]={0};
  for(int k=0;k<nbt;k++){if(set[g][0]=='K'?bt[k].k[0]!='K':strcmp(bt[k].k,set[g]))continue;int w=role?1-bt[k].att:bt[k].att;for(int i=bt[k].t0+1;i<=bt[k].t1;i++){for(int s=0;s<2;s++){Arm x=arm(w,i,s,6);pit[s][n]=x.pit;fl[s][n]=x.flex;R[s][n]=(x.R-x.Rmin)/CM+6;rc[s][n]=x.reach*100;stuck[s]+=x.pit<35&&x.flex>60;near_[s]+=x.R<x.Rmin;}n++;}}
  if(!n)continue;printf("%-2s %-8s",set[g],role?"parries":"strikes");for(int s=0;s<2;s++){qsort(pit[s],n,4,cmp);qsort(fl[s],n,4,cmp);qsort(R[s],n,4,cmp);qsort(rc[s],n,4,cmp);printf(" | armpit %3.0f %3.0f %3.0f  elbow %3.0f %3.0f %3.0f  reach %3.0f-%3.0f air cm %4.0f %4.0f  stuck %2.0f%% near %2.0f%%",pit[s][n/10],pit[s][n/2],pit[s][n*9/10],fl[s][n/10],fl[s][n/2],fl[s][n*9/10],rc[s][n/20],rc[s][n*19/20],R[s][n/10],R[s][n/2],100.*stuck[s]/n,100.*near_[s]/n);}puts("");}
}
