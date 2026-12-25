import cv2,numpy as np,sys
COL={'red':[((0,95,170),(20,255,255)),((165,95,170),(180,255,255))],'cyan':[((76,70,150),(100,255,255))],'green':[((50,70,140),(82,255,255))],'purple':[((112,60,140),(145,255,255))]}
T=sys.argv[1];cols=dict(c=('red','cyan'),d=('purple','green'))[T[0]];z=np.load(T+'.npz');P=z['P'];a=int(z['a']);N=len(P);B=np.zeros((N,2,6));rng=np.random.default_rng(0)
for i in range(N):
    im=cv2.imread(f'{T}/{a+i:04d}.jpg');hs=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    for w in(0,1):
        p=P[i,w];h=p[[15,16,19,20],:2].mean(0) if np.linalg.norm(p[15,:2]-p[16,:2])<140 else p[[16,20],:2].mean(0);tor=np.linalg.norm(p[[11,12],:2].mean(0)-p[[23,24],:2].mean(0));tor=max(tor,120);R=2.6*tor
        x0,y0,x1,y1=[int(v) for v in(max(0,h[0]-R),max(0,h[1]-R),min(1920,h[0]+R),min(1080,h[1]+R))];q=hs[y0:y1,x0:x1];m=sum(cv2.inRange(q,np.array(lo),np.array(hi)) for lo,hi in COL[cols[w]])>0
        ys,xs=np.nonzero(m);pt=np.c_[xs+x0,ys+y0].astype(float);d=np.linalg.norm(pt-h,axis=1);pt=pt[d<R]
        if len(pt)<60:continue
        s=pt[rng.integers(0,len(pt),(260,2))];v=s[:,1]-s[:,0];l=np.linalg.norm(v,axis=1);ok=l>.25*tor;s=s[ok];v=v[ok]/l[ok][:,None]
        if not len(s):continue
        nrm=np.c_[-v[:,1],v[:,0]];hd=np.abs(((h-s[:,0])*nrm).sum(1));sub=pt[rng.integers(0,len(pt),900)];D=np.abs(((sub[None]-s[:,:1])*nrm[:,None]).sum(-1))<.035*tor
        sc=D.sum(1)*np.exp(-(hd/(.22*tor))**2);k=sc.argmax();inl=np.abs((pt-s[k,0])@nrm[k])<.045*tor;q=pt[inl];c=q.mean(0);u,S,vt=np.linalg.svd(q[::max(1,len(q)//3000)]-c,full_matrices=False);ax=vt[0]
        t=(q-c)@ax;t0=(h-c)@ax
        # contiguous run
        hi,ed=np.histogram(t,bins=max(8,int(np.ptp(t)/(.06*tor))));g=hi>max(2,.12*np.median(hi[hi>0]));lab=np.cumsum(np.r_[1,np.diff(g.astype(int))!=0]);best=max((l for l in set(lab) if g[lab==l][0]),key=lambda l:hi[lab==l].sum());j=np.where(lab==best)[0];lo_,hi_=ed[j[0]],ed[j[-1]+1]
        A=c+ax*lo_;E=c+ax*hi_
        if np.linalg.norm(A-h)>np.linalg.norm(E-h):A,E=E,A
        B[i,w]=[*A,*E,inl.sum(),np.linalg.norm(E-A)/tor]
np.save(T+'_b.npy',B);print(T,[(np.mean(B[:,w,4]>0).round(2),np.percentile(B[:,w,5],[10,50,90]).round(2)) for w in(0,1)])
