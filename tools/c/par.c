#include "rig.h"
int main(int c,char**a){load(a[1]);for(int i=0;i<NB;i++)if(strstr(nm[i],"hang")||strstr(nm[i],"hand")||strstr(nm[i],"radius")||strstr(nm[i],"humerus"))printf("%s <- %s\n",nm[i],nm[par[i]]);}
