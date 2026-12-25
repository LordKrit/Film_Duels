# demo9.py OUT LOG T0 T1 [LOG T0 T1 ...] : fights out of the test program (sim2), two or three men, onto the skeleton -> /tmp/hx9/OUT.npz (poses, places, blades, 30 frames a second)
import sys,re,json;import build as B;from build import *;from jk import GLA;import struct as st
from strikes import nrm
CF_=open('/tmp/duel/out/models/players/_humanoid/animation.cfg',encoding='latin1').read();Gn=GLA('/tmp/duel/out/models/players/_humanoid/_humanoid.gla');first=lambda n:int(re.search(r'(?m)^\s*'+n+r'\s+(\d+)',CF_).group(1))
bb=np.asarray(base)[:53];PR=np.array(PAR[:53]);inv=np.linalg.inv
def loc(A):
    o=A.copy();m=PR>=0;o[m]=inv(A[PR[m]])@A[m];return o
def glob(m):
    o=np.zeros_like(m)
    for b in GL.ord:
        if b<53:o[b]=o[PR[b]]@m[b] if PR[b]>=0 else m[b]
    return o
jj=lambda M:np.einsum('bij,bj->bi',M[:,:3,:3],bb)+M[:,:3,3]
def mixpose(A,Bm,k):
    LA_,LB=loc(A),loc(Bm);q0=R.from_matrix(nrm(LA_[:,:3,:3]));q1=R.from_matrix(nrm(LB[:,:3,:3]));q=(q0*R.from_rotvec((q0.inv()*q1).as_rotvec()*k)).as_matrix();j=jj(LA_)*(1-k)+jj(LB)*k;m=np.tile(np.eye(4),(53,1,1));m[:,:3,:3]=q;m[:,:3,3]=j-np.einsum('bij,bj->bi',q,bb);return glob(m)
cache={}
def P0(i):
    if i not in cache:cache[i]=Gn.pose(i)[:53]
    return cache[i]
def frpose(x):
    i=int(np.floor(x));k=x-i;return P0(i) if k<.02 else mixpose(P0(i),P0(i+1),k)
OUT=sys.argv[1];sc=[];stand=P0(first('BOTH_STAND2'))
for fn,T0,T1 in zip(*[iter(sys.argv[2:])]*3):
    T0,T1=int(T0),int(T1);W={};P={};A=[];Bk=[];F_=[];nm={}
    for l in open('/tmp/simt/'+fn):
        w=l.split()
        if not w:continue
        if w[0]=='W':W[int(w[1])]=w[3]
        elif w[0]=='P' and T0-60<=int(w[1])<=T1+60:nm['last']=int(w[1]);P[int(w[1])]=[float(x) for x in w[4:]];rest=int(w[1])
        elif w[0].replace('.','').replace('-','').isdigit() and P and len(P[rest])<7*len(W):P[rest]+=[float(x) for x in w]
        elif w[0]=='A':A.append((int(w[2]),int(w[1]),float(w[3]),float(w[4]),int(w[5])))
        elif w[0]=='B':Bk.append((int(w[1]),int(w[2])))
        elif w[0]=='F':F_.append((int(w[1]),[float(x) for x in w[3:6]]))
    n=len(W);ts=np.array(sorted(P));ts=ts[[len(P[t])==7*n for t in ts]];hist=[[(t,f,s,b) for t,k,f,s,b in A if k==i] for i in range(n)];pr=[stand]*n;last=[None]*n;snap=[stand]*n;FR=[]
    for t in np.arange(T0-500,T1,1000/30):
        ps=[]
        for k in range(n):
            h=[x for x in hist[k] if x[0]<=t+.5]
            if not h:ps.append(stand);continue
            a=h[-1]
            if a!=last[k]:snap[k]=pr[k];last[k]=a
            q=frpose(a[1]+(t-a[0])/50.*a[2]);b=a[3]
            if b and t-a[0]<b:q=mixpose(snap[k],q,(t-a[0])/b)
            ps.append(q)
        pr=ps
        if t<T0:continue
        j=np.clip(np.searchsorted(ts,t),1,len(ts)-1);w0,w1=P[ts[j-1]],P[ts[j]];kk=np.clip((t-ts[j-1])/(ts[j]-ts[j-1]),0,1);o=[];y=[]
        for k in range(n):o.append([w0[7*k+z]*(1-kk)+w1[7*k+z]*kk for z in(0,1)]);u,v=w0[7*k+3],w1[7*k+3];y.append(u+((v-u+180)%360-180)*kk)
        FR.append((np.array(ps),np.array(o),np.array(y),np.array([int(w0[7*k+6]) for k in range(n)]),[p for tt,p in F_ if t-16<tt<=t+17]))
    sc.append(dict(n=n,who=[W[k] for k in range(n)],P=np.array([f[0] for f in FR]),o=np.array([f[1] for f in FR]),y=np.array([f[2] for f in FR]),nb=np.array([f[3] for f in FR]),fl=[f[4] for f in FR]));print(fn,T0,T1,sc[-1]['who'],len(FR),'frames')
import pickle;pickle.dump(sc,open('/tmp/hx9/%s.pkl'%OUT,'wb'))
