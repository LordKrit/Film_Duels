import cv2,numpy as np,sys,time,pickle
from ai_edge_litert.interpreter import Interpreter
F0,F1=int(sys.argv[1]),int(sys.argv[2])
det=Interpreter('det.tflite',num_threads=1);det.allocate_tensors()
lm=Interpreter('np/mp/package/pose_landmark_heavy.tflite',num_threads=1);lm.allocate_tensors()
di=det.get_input_details()[0]['index'];do=[d['index'] for d in det.get_output_details()]
li=lm.get_input_details()[0]['index'];lo={d['name']:d['index'] for d in lm.get_output_details()}
anc=[]
for s,n in ((8,2),(16,2),(32,6)):
    g=224//s
    for y in range(g):
        for x in range(g):
            anc+= [((x+.5)/g,(y+.5)/g)]*n
anc=np.array(anc)
sig=lambda x:1/(1+np.exp(-np.clip(x,-50,50)))
def detect(img):
    h,w=img.shape[:2];S=max(h,w);pad=np.zeros((S,S,3),np.uint8);oy=(S-h)//2;pad[oy:oy+h]=img
    x=cv2.resize(pad,(224,224),interpolation=cv2.INTER_AREA).astype(np.float32)/127.5-1
    det.set_tensor(di,x[None]);det.invoke()
    o=[det.get_tensor(k)[0] for k in do]
    if o[0].shape[-1]==1:o=o[::-1]
    sc=sig(o[1][:,0]);r=[]
    for k in np.argsort(-sc)[:60]:
        if sc[k]<.3:break
        b=o[0][k];kp=b[4:12].reshape(4,2)/224+anc[k]
        c=kp[0]*S-[0,oy];e=kp[1]*S-[0,oy];R=np.hypot(*(e-c))
        if any(np.hypot(*(c-q[0]))<.35*R for q in r):continue
        r.append((c,e,sc[k]))
    return r
def roi(c,e):
    d=e-c;R=np.hypot(*d);return c,2*R*1.25,np.arctan2(d[0],-d[1])
def run(img,c,S,a,flip=False):
    ca,sa=np.cos(a),np.sin(a);k=S/256
    M=np.array([[ca*k,-sa*k,c[0]-128*k*(ca-sa)],[sa*k,ca*k,c[1]-128*k*(sa+ca)]])
    if flip:
        M=M@np.array([[-1,0,255],[0,1,0],[0,0,1.]])
    im=cv2.warpAffine(img,M,(256,256),flags=cv2.INTER_AREA|cv2.WARP_INVERSE_MAP) if k<1 else cv2.warpAffine(cv2.GaussianBlur(img,(0,0),max(.01,.35*k)),M,(256,256),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
    lm.set_tensor(li,(im.astype(np.float32)/255)[None]);lm.invoke()
    p=lm.get_tensor(lo['Identity'])[0].reshape(39,5).copy();pr=float(sig(lm.get_tensor(lo['Identity_1'])[0,0]) if lm.get_tensor(lo['Identity_1'])[0,0]>1 or lm.get_tensor(lo['Identity_1'])[0,0]<0 else lm.get_tensor(lo['Identity_1'])[0,0])
    w=lm.get_tensor(lo['Identity_4'])[0].reshape(39,3).copy()
    if flip:
        P=[0,4,5,6,1,2,3,8,7,10,9,12,11,14,13,16,15,18,17,20,19,22,21,24,23,26,25,28,27,30,29,32,31,33,34,35,36,37,38]
        q=p[P].copy();w=w[P].copy();w[:,0]*=-1;xy=np.c_[q[:,:2],np.ones(39)]@M.T;p=q
    else: xy=np.c_[p[:,:2],np.ones(39)]@M.T
    w=np.c_[w[:,0]*ca-w[:,1]*sa,w[:,0]*sa+w[:,1]*ca,w[:,2]]
    return np.c_[xy,p[:,2]*k,sig(p[:,3]),sig(p[:,4])],w,pr
def cream(img,hsv,p):
    # median colour of the torso quad: cream (0) or grey robe (1)
    q=p[[11,12,24,23],:2];m=np.zeros(img.shape[:2],np.uint8);c=q.mean(0);q=c+(q-c)*.75
    cv2.fillConvexPoly(m,q.astype(np.int32),1);v=img[m>0]
    if len(v)<50:return None
    v=np.median(v.astype(float),0);b,g,r=v
    return v
out={}
prev=[None,None]
for f in range(F0,F1):
    img=cv2.imread(f'f/{f:04d}.jpg');H,W=img.shape[:2]
    small=cv2.resize(img,(960,540),interpolation=cv2.INTER_AREA)
    c=[roi(a*2,b*2) for a,b,s in detect(small)]
    # crops of the two halves find people the full view misses
    for x0 in (0,210,420):
        c+=[roi((a+[x0,0])*2,(b+[x0,0])*2) for a,b,s in detect(small[:,x0:x0+540])]
    c+=[p for p in prev if p is not None]
    cand=[]
    for r in c:
        if not 60<r[1]<9000:continue
        p,w,pr=run(img,*r)
        if pr<.4:continue
        r2=roi(p[33,:2],p[34,:2]);p,w,pr=run(img,*r2)
        if pr<.4:continue
        v=cream(img,None,p)
        if v is None:continue
        cand.append((pr*p[11:17,3].mean(),r2,p,v))
    out[f]=[(s,r,v,p) for s,r,p,v in cand]
    # who is who is settled later; keep best two apart for tracking
    cand.sort(key=lambda t:-t[0]);prev=[None,None];k=[]
    for t in cand:
        if all(np.hypot(*(t[2][11:13,:2].mean(0)-u[2][11:13,:2].mean(0)))>.12*t[1][1] for u in k):
            k.append(t)
        if len(k)==3:break
    prev=[roi(t[2][33,:2],t[2][34,:2]) for t in k]
    if f%50==0:print(f,len(cand),len(k),[np.round(t[3]) for t in k],flush=True)
pickle.dump(out,open(f'cand_{F0}.pkl','wb'))
