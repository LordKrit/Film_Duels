# ident.py TAKE colA colB staff [three] : who is who, left and right, 3D directions, blades, camera -> /tmp/yp/T_obs.npz.  man 0 = blade of colour A
import sys;sys.path.insert(0,'/tmp/yp');sys.path.insert(0,'/tmp/duel');import cv2,numpy as np,pickle,subprocess
T,cA,cB,stf=sys.argv[1:5];stf=int(stf);R=pickle.load(open(f'/tmp/yp/{T}.pkl','rb'));N=len(R);c=cv2.VideoCapture(f'/tmp/moc/src/{T}.mp4');I=[]
while True:
    ok,im=c.read()
    if not ok:break
    I.append(im)
N=min(N,len(I));LUT=(255*(np.arange(256)/255.)**.5).astype('u1')
def hue(im):h=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);return [h[...,k].astype(int) for k in(0,1,2)]
CLR=dict(aqua=lambda H,s,v:(H>62)&(H<112)&(s>40)&(v>120)&~((H>104)&(s>150)),mag=lambda H,s,v:((H>140)|(H<8))&(s>45)&(v>140),green=lambda H,s,v:(H>40)&(H<88)&(s>60)&(v>170),blue=lambda H,s,v:(H>92)&(H<118)&(s>90)&(v>190),red=lambda H,s,v:((H>168)|(H<11))&(s>95)&(v>170))
if T[0]=='a':CLR['aqua']=lambda H,s,v:(H>35)&(H<100)&(s>45)&(v>120)
sel=[]        # candidates per frame
for i in range(N):
    H,s,v=hue(I[i]);m=[CLR[cA](H,s,v),CLR[cB](H,s,v)];Q=[]
    for k,q,b in zip(*R[i]):
        if q<.18 or k[[5,6,11,12],2].min()<.25:continue
        tor=np.linalg.norm(k[5:7,:2].mean(0)-k[11:13,:2].mean(0));tor=max(tor,.25*(b[3]-b[1]));f=[]
        for M in m:
            e=0
            for w in(9,10):
                x,y=k[w,:2].astype(int);r=int(.7*tor);e+=M[max(0,y-r):max(0,y+r),max(0,x-r):max(0,x+r)].sum()/tor
            f.append(e)
        Q.append(dict(k=k,q=q,b=b,t=tor,f=np.array(f)))
    sel.append(Q)
# best pair path: state = ordered pair of candidates (or none)
def st(i):
    n=len(sel[i]);return [(a,b) for a in list(range(n))+[-1] for b in list(range(n))+[-1] if a!=b or a==-1]
def ov(a,b):
    d=np.linalg.norm(a['k'][5:,:2]-b['k'][5:,:2],axis=1);return np.median(d)/a['t']
import json,os
HN=json.load(open('/tmp/yp/hints.json')).get(T,[]) if os.path.exists('/tmp/yp/hints.json') else []
HX={w:sorted((f,x) for v,f,x in HN if v==w) for w in(0,1)}
def hint(i,w):
    h=HX[w]
    if not h or i<h[0][0] or i>h[-1][0]:return None
    return np.interp(i,[a for a,_ in h],[b for _,b in h])
def un(i,s):
    e=0
    for w,a in enumerate(s):
        x=hint(i,w)
        if x is not None and a>=0:e+=min(9,3.5*max(0,abs(sel[i][a]['k'][11:13,0].mean()-x)/sel[i][a]['t']-.35))
    for w,a in enumerate(s):
        if a<0:e+=2.2;continue
        x=sel[i][a];f=x['f'];e-=1.3*(f[w]-f[1-w])/(f.sum()+4)+x['q']*1.4
    if min(s)>=0 and ov(sel[i][s[0]],sel[i][s[1]])<.22:e+=2.5
    return e
def mv(i,s,j,t):
    e=0
    for a,b in zip(s,t):
        if a<0 or b<0:e+=.25;continue
        x,y=sel[i][a],sel[j][b];p=[11,12,5,6];d=np.linalg.norm(x['k'][p,:2].mean(0)-y['k'][p,:2].mean(0))/x['t'];e+=min(d*3.2,4.)
    return e
S=[st(i) for i in range(N)];C=[un(0,s) for s in S[0]];bk=[]
for i in range(1,N):
    n=[];b=[]
    for t in S[i]:
        q=[C[j]+mv(i-1,s,i,t) for j,s in enumerate(S[i-1])];k=int(np.argmin(q));b.append(k);n.append(q[k]+un(i,t))
    C=n;bk.append(b)
k=int(np.argmin(C));path=[k]
for b in bk[::-1]:k=b[k];path.append(k)
path=path[::-1];K=np.zeros((N,2,17,3));tor=np.zeros((N,2))
for i in range(N):
    for w,a in enumerate(S[i][path[i]]):
        if a>=0:K[i,w]=sel[i][a]['k'];tor[i,w]=sel[i][a]['t']
print(T,'seen',(tor>0).mean(0).round(2))
from scipy.ndimage import gaussian_filter1d as gf,median_filter
for w in(0,1):
    ok=tor[:,w]>0;tor[:,w]=gf(median_filter(np.interp(np.arange(N),np.where(ok)[0],tor[ok,w]),7),3)
# left and right: the legs, and the arms with the shoulders, each keep their names (best path)
for w in(0,1):
    for L_,R_ in(([5,7,9],[6,8,10]),([11,13,15],[12,14,16])):
        X=K[:,w].copy();Y=X.copy();Y[:,L_],Y[:,R_]=X[:,R_],X[:,L_];Z=np.stack([X,Y],1)[:,:,L_+R_];c0=np.zeros(2);bk=[];pr=None;idx=[]
        for i in range(N):
            if K[i,w,5,2]==0:continue
            if pr is None:pr=Z[i];idx.append(i);bk.append([0,1]);c0=np.array([0,.6]);continue
            t=np.array([[c0[a]+(np.minimum(np.linalg.norm(pr[a,:,:2]-Z[i,b,:,:2],axis=-1)/tor[i,w],1.)*np.minimum(pr[a,:,2],Z[i,b,:,2])).sum() for a in(0,1)] for b in(0,1)]);bk.append(t.argmin(1));c0=t.min(1)+np.array([0,.10]);pr=Z[i];idx.append(i)
        k=int(c0.argmin());o=[k]
        for b in bk[:0:-1]:k=int(b[k]);o.append(k)
        o=o[::-1];n=0
        for i,a in zip(idx,o):
            if a:K[i,w][L_+R_]=X[i][R_+L_];n+=1
        print(' man',w,'arms' if L_[0]==5 else 'legs','swapped',n,end='')
print()
from poselib import run
W3=np.zeros((N,2,33,3));P2=np.zeros((N,2,33,5))
for i in range(N):
    im=cv2.LUT(I[i],LUT) if T[0]=='f' else I[i]
    for w in(0,1):
        k=K[i,w]
        if k[5,2]==0:continue
        cc=k[11:13,:2].mean(0);u=k[5:7,:2].mean(0)-cc;u=u/max(np.linalg.norm(u),1);p,w3,pr=run(im,cc,4.2*tor[i,w],np.arctan2(u[0],-u[1]));W3[i,w]=w3[:33];P2[i,w]=p[:33]
# mediapipe names the sides on its own: turn them to ours where they are swapped
MP=dict(zip([5,6,7,8,9,10,11,12,13,14,15,16],[11,12,13,14,15,16,23,24,25,26,27,28]));SW=[0,4,5,6,1,2,3,8,7,10,9,12,11,14,13,16,15,18,17,20,19,22,21,24,23,26,25,28,27,30,29,32,31];ag=np.zeros((N,2))
for i in range(N):
    for w in(0,1):
        if K[i,w,5,2]==0:continue
        a=list(MP);b=[MP[x] for x in a];d0=np.linalg.norm(K[i,w][a][:,:2]-P2[i,w][b][:,:2],axis=1)/tor[i,w];q=P2[i,w][SW];d1=np.linalg.norm(K[i,w][a][:,:2]-q[b][:,:2],axis=1)/tor[i,w]
        if np.median(d1)<np.median(d0)*.7:P2[i,w]=q;W3[i,w]=W3[i,w][SW]*1.;d0=d1
        ag[i,w]=np.median(d0)
print(' two trackers apart / torso',np.percentile(ag[ag>0],[50,90]).round(3))
# blades
inp=np.zeros((N,2,7),'f4')
for i in range(N):
    for w in(0,1):inp[i,w]=[*K[i,w,10,:2]/2,*K[i,w,9,:2]/2,tor[i,w]/2,K[i,w,5,2]>0,0]
inp.tofile(f'/tmp/yp/{T}.bin');p=subprocess.Popen(['/tmp/moc/bl3',f'/tmp/yp/{T}.bin',str(N),cA,cB,str(stf),f'/tmp/yp/{T}.bl'],stdin=subprocess.PIPE)
def ridge(im):
    # on the blue screen a fast blade is only a faint veil: what stands out from the blue around it, in green or in red
    q=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA)
    if T[0]!='a':return q
    sm=cv2.resize(q,(480,270),interpolation=cv2.INTER_AREA);bg=cv2.resize(cv2.medianBlur(sm,61),(960,540));f=q.astype(int)-bg.astype(int);blu=(q[...,0]>105)&(q[...,0].astype(int)>q[...,2].astype(int)+8)&(bg[...,0]>130)&(bg[...,0].astype(int)-bg[...,2]>60);g=(f[...,1]>9)&(f[...,1]>f[...,2]*1.05)&blu;r=(f[...,2]>9)&(f[...,2]>f[...,1]*1.05)&blu;cr=(r|g).sum(0);cx=np.where(np.convolve((cr>165).astype(int),np.ones(9),'same')>0)[0];r[:,cx]=False;g[:,cx]=False;bd=cv2.morphologyEx((~((q[...,0]>95)&(q[...,0].astype(int)>q[...,2].astype(int)+18))).astype('u1'),cv2.MORPH_OPEN,np.ones((7,7),'u1'));nb,lb,sx,_=cv2.connectedComponentsWithStats(bd);bd=np.isin(lb,[k for k in range(1,nb) if sx[k,4]>900]).astype('u1');bd=cv2.dilate(bd,np.ones((9,9),'u1'))>0;r&=~bd;g&=~bd;q=q.copy();q[g]=(200,255,0);q[r]=(120,0,255);q[:48,:290]=bg[:48,:290];return q
for im in I[:N]:p.stdin.write(cv2.cvtColor(ridge(im),cv2.COLOR_BGR2RGB).tobytes())
if T[0]=='a':cv2.imwrite(f'/tmp/yp/{T}_ridge.jpg',np.vstack([np.hstack([cv2.resize(ridge(I[k*max(1,N//16)+j]),(640,360)) for j in(0,)]) for k in range(0,0)] or [np.hstack([cv2.resize(ridge(I[min(N-1,(r*4+c_)*max(1,N//16))]),(640,360)) for c_ in range(4)]) for r in range(4)]))
p.stdin.close();p.wait();BL=np.fromfile(f'/tmp/yp/{T}.bl','f4').reshape(-1,2,10)
# camera from the background: shift, roll, zoom between two pictures
cam=np.zeros((N,4));pg=None;IN=[]
for i in range(N):
    g=cv2.cvtColor(cv2.resize(I[i],(960,540),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    g=cv2.equalizeHist(g) if T[0]=='f' else cv2.createCLAHE(6.,(12,8)).apply(g)
    if pg is not None:
        m=np.full(g.shape,255,'u1')
        for k,q,b in zip(*R[i-1]):
            if q>.2:x0,y0,x1,y1=(b/2).astype(int);m[max(0,y0-20):y1+20,max(0,x0-50):x1+50]=0
        for k in(0,1):
            b=BL[i-1,k]
            if b[4]>0:cv2.line(m,tuple((b[:2]/2).astype(int)),tuple((b[2:4]/2).astype(int)),0,40)
        if T[0]=='a':m[:40,:260]=0
        c_=cv2.goodFeaturesToTrack(pg,900,.002,7,mask=m);A=None
        if c_ is not None and len(c_)>8:
            n,s_,_=cv2.calcOpticalFlowPyrLK(pg,g,c_,None,winSize=(25,25),maxLevel=4);ok=s_[:,0]>0
            if ok.sum()>8:A,inl=cv2.estimateAffinePartial2D(c_[ok]-[480,270],n[ok]-[480,270],method=cv2.RANSAC,ransacReprojThreshold=1.0,maxIters=5000)
        IN.append(inl.mean() if A is not None else 0)
        if A is not None and inl.mean()>.25:cam[i]=[A[0,2]*2,A[1,2]*2,np.arctan2(A[1,0],A[0,0]),np.log(np.hypot(A[0,0],A[1,0]))]
        else:cam[i]=cam[i-1]*.8
    pg=g
print(' inliers',np.percentile(IN,[5,50]).round(2));print(' camera way px',np.cumsum(cam[:,:2],0)[-1].round(),'zoom x%.2f'%np.exp(cam[:,3].sum()))
np.savez(f'/tmp/yp/{T}_obs.npz',K=K,tor=tor,W3=W3,P2=P2,B=BL,cam=cam)
IM=[];st_=max(1,int(np.ceil(N/35)))
for i in range(0,N,st_):
    im=cv2.LUT(I[i],LUT) if T[0]=='f' else I[i].copy()
    from det import ED
    for w,cl in((0,(80,255,80)),(1,(80,80,255))):
        for a,b in ED:
            if min(K[i,w,a,2],K[i,w,b,2])>.25:cv2.line(im,tuple(K[i,w,a,:2].astype(int)),tuple(K[i,w,b,:2].astype(int)),(255,200,0) if a in(5,7,11,13) and b in(7,9,13,15) else cl,6)
        b=BL[i,w]
        if b[4]>0:cv2.line(im,tuple(b[:2].astype(int)),tuple(b[2:4].astype(int)),(0,255,255),4)
    cv2.putText(im,str(i),(20,90),0,3,(0,255,255),6);IM.append(cv2.resize(im,(480,270)))
IM+=[IM[0]*0]*(-len(IM)%7);cv2.imwrite(f'/tmp/yp/{T}_id.jpg',np.vstack([np.hstack(IM[k:k+7]) for k in range(0,len(IM),7)]),[1,84])
