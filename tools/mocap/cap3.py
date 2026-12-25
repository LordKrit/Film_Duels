import sys;sys.path.insert(0,'/tmp/duel');from poselib import *;import subprocess
# name file start length fps mode(trouser|sleeve)
N,F,a,l,fps,mode=sys.argv[1:7];a=float(a);l=float(l);W_,H_=1280,720
p_=subprocess.Popen(['ffmpeg','-loglevel','error','-ss',str(a),'-t',str(l),'-i',F,'-vf',f'fps={fps},scale={W_}:{H_}','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
Ps=[];Ws=[];Qs=[];Cs=[];rs=[None,None];i=0;t0=time.time()
def col(img,p):
    v=[]
    for a_,b_,k in((23,25,.6),(24,26,.6),(13,15,.35),(14,16,.35)):
        x,y=(p[a_,:2]*(1-k)+p[b_,:2]*k).astype(int);q=img[max(0,y-5):y+6,max(0,x-5):x+6];v.append(np.median(q.reshape(-1,3),0) if q.size else np.zeros(3))
    return np.array(v)
def score(c):   # high = Obi (tan trousers) / Anakin (bare arms)
    return c[:2].mean() if mode=='trouser' else (c[2:,2]-c[2:,0]).mean()
while True:
    b=p_.stdout.read(W_*H_*3)
    if len(b)<W_*H_*3:break
    img=np.frombuffer(b,np.uint8).reshape(H_,W_,3)
    if None in rs or i%20==0:
        c=[]
        for x0,w in((0,1280),(0,720),(280,720),(560,720)):
            sm=cv2.resize(img[:,x0:x0+w],(w//2,360),interpolation=cv2.INTER_AREA);c+=[roi(p*2+[x0,0],q*2+[x0,0]) for p,q,s in detect(sm)]
        k=[]
        for r in c+[r for r in rs if r]:
            p,w,pr=run(img,*r)
            if pr<.5:continue
            p,w,pr=run(img,*roi(p[33,:2],p[34,:2]))
            if pr<.5:continue
            k.append((np.linalg.norm(p[[11,12],:2].mean(0)-p[[23,24],:2].mean(0)),p))
        k.sort(key=lambda t:-t[0]);u=[]
        for h,p in k:
            if h>50 and all(np.hypot(*(p[[11,12],:2].mean(0)-q[[11,12],:2].mean(0)))+np.hypot(*(p[[25,26],:2].mean(0)-q[[25,26],:2].mean(0)))>.55*h for q in u):u.append(p)
            if len(u)==2:break
        if len(u)==2:
            s=[score(col(img,p)) for p in u]
            if s[0]<s[1]:u=u[::-1]
            if None in rs or abs(s[0]-s[1])>25:rs=[roi(p[33,:2],p[34,:2]) for p in u]
    P=np.zeros((2,39,5));W=np.zeros((2,39,3));Q=np.zeros(2);C=np.zeros((2,4,3))
    for w_ in(0,1):
        if rs[w_] is None:continue
        p,w,pr=run(img,*rs[w_]);P[w_]=p;W[w_]=w;Q[w_]=pr;C[w_]=col(img,p)
        if pr>.3:rs[w_]=roi(p[33,:2],p[34,:2])
        else:rs[w_]=None
    P[...,:2]*=1.5;P[...,2]*=1.5;Ps.append(P);Ws.append(W);Qs.append(Q);Cs.append(C);i+=1
    if i%150==0:print(N,i,Q.round(2),round(time.time()-t0),flush=True)
np.savez(f't/{N}.npz',P=np.array(Ps),W=np.array(Ws),Q=np.array(Qs),C=np.array(Cs),a=0,t0=a,fps=float(fps));print(N,'frames',i,'low',(np.array(Qs).min(1)<.5).sum())
