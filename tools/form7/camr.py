# camera turn per frame from the background (people masked)
import cv2,numpy as np,sys
T=sys.argv[1];f=1500.;K=np.array([[f/2,0,480],[0,f/2,270],[0,0,1]]);Ki=np.linalg.inv(K);z=np.load(T+'.npz');P=z['P'];a=int(z['a']);N=len(P);R=[np.eye(3)];pg=None;q=[]
def mask(i):
    m=np.full((540,960),255,'u1')
    for w in(0,1):
        p=P[i,w,:33,:2]/2;x0,y0=p.min(0)-45;x1,y1=p.max(0)+45;m[max(0,int(y0)):max(0,int(y1)),max(0,int(x0)):max(0,int(x1))]=0
    return m
for i in range(N):
    g=cv2.cvtColor(cv2.resize(cv2.imread(f'{T}/{a+i:04d}.jpg'),(960,540),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    if pg is not None:
        c=cv2.goodFeaturesToTrack(pg,500,.01,9,mask=mask(i-1));n,st,_=cv2.calcOpticalFlowPyrLK(pg,g,c,None,winSize=(21,21),maxLevel=4);ok=st[:,0]>0
        H=None
        if ok.sum()>12:H,inl=cv2.findHomography(c[ok],n[ok],cv2.RANSAC,1.5)
        if H is None:R.append(R[-1]);q.append(0)
        else:
            q.append(inl.mean());M=Ki@H@K;M/=np.cbrt(np.linalg.det(M));u,_,v=np.linalg.svd(M);R.append(u@v@R[-1])
    pg=g
R=np.array(R);np.save(T+'_R.npy',R);from scipy.spatial.transform import Rotation as Q
print(T,'inlier',np.percentile(q,[1,10,50]).round(2),'turn deg',np.degrees(Q.from_matrix(R[::40]).as_rotvec()).round(1).tolist())
