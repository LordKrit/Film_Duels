import sys;sys.path.insert(0,'/tmp/duel');from poselib import *
T,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])   # take, first, last;  two people = the two largest at the start
P=np.zeros((b-a+1,2,39,5));W=np.zeros((b-a+1,2,39,3));Q=np.zeros((b-a+1,2));rs=None;t0=time.time()
def hair(img,p):   # which one: tank top D has black hair and bare shoulders -> skin at the shoulder
    c=p[[11,12],:2].mean(0);r=np.linalg.norm(p[11,:2]-p[23,:2])*.12;v=[]
    for k in(11,12):
        x,y=(p[k,:2]*.75+p[13 if k==11 else 14,:2]*.25).astype(int);q=img[max(0,y-6):y+7,max(0,x-6):x+7]
        if q.size:v.append(np.median(q.reshape(-1,3),0))
    v=np.mean(v,0);return v[2]-v[0]   # skin: red over blue
for f in range(a,b+1):
    img=cv2.imread(f'/tmp/vp/{T}/{f:04d}.jpg')
    if rs is None or (f-a)%40==0:
        c=[]
        for x0,w in((0,1920),(0,1080),(420,1080),(840,1080)):
            sm=cv2.resize(img[:,x0:x0+w],(w//2,540),interpolation=cv2.INTER_AREA);c+=[roi((p*2+[x0,0]),(q*2+[x0,0])) for p,q,s in detect(sm)]
        k=[]
        for r in c:
            p,w,pr=run(img,*r)
            if pr<.5:continue
            p,w,pr=run(img,*roi(p[33,:2],p[34,:2]))
            if pr<.5:continue
            h=np.linalg.norm(p[[11,12],:2].mean(0)-p[[23,24],:2].mean(0));k.append((h,p))
        k.sort(key=lambda t:-t[0]);u=[]
        for h,p in k:
            if all(np.hypot(*(p[[11,12],:2].mean(0)-q[[11,12],:2].mean(0)))>.35*h for q in u):u.append(p)
            if len(u)==2:break
        if rs is None:
            assert len(u)==2;s=[hair(img,p) for p in u];print('skin',s);u=u if s[0]>s[1] else u[::-1];rs=[roi(p[33,:2],p[34,:2]) for p in u]
    for w_ in(0,1):
        p,w,pr=run(img,*rs[w_]);p2,w2,pr2=run(img,*rs[w_],True);p=(p+p2)/2;w=(w+w2)/2;P[f-a,w_]=p;W[f-a,w_]=w;Q[f-a,w_]=(pr+pr2)/2
        rs[w_]=roi(p[33,:2],p[34,:2])
    if (f-a)%60==0:print(f,Q[f-a].round(2),round(time.time()-t0),flush=True)
np.savez(f'/tmp/vp/{T}.npz',P=P,W=W,Q=Q,a=a);print('low',[(a+i) for i in np.where(Q.min(1)<.5)[0]])
