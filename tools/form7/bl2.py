import cv2,numpy as np,sys
COL={'red':[((0,85,175),(22,255,255)),((165,85,175),(180,255,255))],'cyan':[((74,60,160),(100,255,255))],'green':[((48,60,140),(84,255,255))],'purple':[((112,55,150),(147,255,255))]}
T=sys.argv[1];cols=dict(c=('red','cyan'),d=('purple','green'))[T[0]];z=np.load(T+'.npz');P=z['P'];a=int(z['a']);N=len(P)
A=np.radians(np.arange(0,360,3));out=np.zeros((N,2,8));K=14
for w in(0,1):
    C=[]
    for i in range(N):
        im=cv2.imread(f'{T}/{a+i:04d}.jpg');im=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA);hs=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);p=P[i,w,:,:2]/2;tor=max(np.linalg.norm(p[[11,12]].mean(0)-p[[23,24]].mean(0)),55)
        own=sum(cv2.inRange(hs,np.array(l),np.array(h)) for l,h in COL[cols[w]])>0;oth=sum(cv2.inRange(hs,np.array(l),np.array(h)) for l,h in COL[cols[1-w]])>0
        near=cv2.dilate((own|oth).astype('u1'),np.ones((7,7),'u1'))>0;core=(im.min(2)>205)&near
        S=np.where(own,1.,np.where(core,.6,np.where(oth,.25,-.55))).astype('f4')
        cand=[]
        g=[p[[16,18,20]].mean(0)]
        if np.linalg.norm(p[15]-p[16])<.55*tor:g.append((p[[15,17,19]].mean(0)+g[0])/2)
        r=np.arange(0,2.3*tor,2.)
        for h in g:
            for off in(-.12,0,.12):
                q=h+off*tor*np.stack([-np.sin(A),np.cos(A)],1);x=q[:,None,0]+np.cos(A)[:,None]*r;y=q[:,None,1]+np.sin(A)[:,None]*r
                v=np.max([cv2.remap(S,(x+dx).astype('f4'),(y+dy).astype('f4'),cv2.INTER_NEAREST,borderValue=-.1) for dx,dy in((0,0),(1.5,0),(0,1.5))],0)
                v[:,r<.35*tor]=np.maximum(v[:,r<.35*tor],-.12);cs=v.cumsum(1);e=cs.argmax(1);sc=cs.max(1)*2/tor
                for k in np.argsort(-sc)[:10]:
                    st=np.where(v[k,:e[k]+1]>.5)[0]
                    if len(st)<3 or st[0]*2>.95*tor:continue
                    cand.append((sc[k],A[k],*q[k],r[st[0]],r[e[k]]))
        cand.sort(key=lambda t:-t[0]);u=[]
        for c in cand:
            if all(abs((c[1]-d[1]+np.pi)%(2*np.pi)-np.pi)>.12 for d in u):u.append(c)
            if len(u)==K:break
        C.append((u,tor))
    # path
    prev=None;bk=[]
    for i,(u,tor) in enumerate(C):
        L=u+[None];un=np.array([-min(c[0],1.6)*2.2 if c else 0. for c in L])
        if prev is None:c_=un;b=None
        else:
            pc,PL,pt=prev;M=np.zeros((len(L),len(PL)))
            for x,c in enumerate(L):
                for y,d in enumerate(PL):
                    if c is None or d is None:M[x,y]=.35
                    else:
                        an=abs((c[1]-d[1]+np.pi)%(2*np.pi)-np.pi);tipd=np.hypot(c[2]+np.cos(c[1])*c[5]-d[2]-np.cos(d[1])*d[5],c[3]+np.sin(c[1])*c[5]-d[3]-np.sin(d[1])*d[5])/tor;M[x,y]=min(an*1.6,2.4)+min(tipd*.5,.8)
            t=M+pc[None];b=t.argmin(1);c_=un+t.min(1)
        bk.append(b);prev=(c_,L,tor)
    k=int(prev[0].argmin())
    for i in range(N-1,-1,-1):
        L=C[i][0]+[None];c=L[k]
        if c:
            q=np.array(c[2:4]);d=np.array([np.cos(c[1]),np.sin(c[1])]);out[i,w]=[*(q+d*c[4])*2,*(q+d*c[5])*2,c[0],c[1],c[5]*2,C[i][1]*2]
        if bk[i] is not None:k=bk[i][k]
np.save(T+'_b.npy',out);print(T,(out[...,4]>0).mean(0),flush=True)
