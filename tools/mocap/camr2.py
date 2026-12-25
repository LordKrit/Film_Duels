import cv2,numpy as np,sys,subprocess
T=sys.argv[1];L=[l.strip().split('|') for l in open('takes.txt') if l.startswith(T+'|')][0];f=1500.;K=np.array([[f/2,0,480],[0,f/2,270],[0,0,1]]);Ki=np.linalg.inv(K);P=np.load(f't/{T}.npz')['P'];N=len(P);R=[np.eye(3)];pg=None;q=[];tr=[0]
p=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-ss',L[2],'-t',L[3],'-i',L[1],'-vf',f'fps={L[4]},scale=960:540','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
def mask(i):
    m=np.full((540,960),255,'u1')
    for w in(0,1):
        p=P[i,w,:33,:2]/2;x0,y0=p.min(0)-45;x1,y1=p.max(0)+45;m[max(0,int(y0)):max(0,int(y1)),max(0,int(x0)):max(0,int(x1))]=0
    return m
for i in range(N):
    b=p.stdout.read(960*540)
    if len(b)<960*540:break
    g=np.frombuffer(b,np.uint8).reshape(540,960)
    if pg is not None:
        c=cv2.goodFeaturesToTrack(pg,400,.01,9,mask=mask(i-1));H=None
        if c is not None and len(c)>12:
            n,st,_=cv2.calcOpticalFlowPyrLK(pg,g,c,None,winSize=(21,21),maxLevel=4);ok=st[:,0]>0
            if ok.sum()>12:H,inl=cv2.findHomography(c[ok],n[ok],cv2.RANSAC,1.5)
        if H is None or inl.mean()<.25:R.append(R[-1]);q.append(0)
        else:
            q.append(inl.mean());M=Ki@H@K;M/=np.cbrt(np.linalg.det(M));u,_,v=np.linalg.svd(M);X=u@v;an=np.degrees(np.arccos(np.clip((np.trace(X)-1)/2,-1,1)));R.append(X@R[-1] if an<4 else R[-1])
    pg=g
R=np.array(R)
while len(R)<N:R=np.concatenate([R,R[-1:]])
np.save(f't/{T}_R.npy',R);from scipy.spatial.transform import Rotation as Q
print(T,'inlier',np.percentile(q,[1,10,50]).round(2),'turn deg',np.degrees(Q.from_matrix(R[::60]).as_rotvec()).round(1).tolist())
