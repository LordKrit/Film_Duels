# fixid.py TAKE : who is who by the colour of the blade at the hands (man 0 green/blue, man 1 pink/red), best path over the take
import cv2,numpy as np,sys
for T in sys.argv[1:]:
    L=[l.strip().split('|') for l in open('takes.txt') if l.startswith(T+'|')][0];z=dict(np.load(f't/{T}.npz'));P=z['P'];N=len(P);cap=cv2.VideoCapture(L[1]);S=np.zeros((N,2,2))
    for i in range(N):
        ok,im=cap.read()
        if not ok:break
        h=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);H,s,v=[h[...,k].astype(int) for k in(0,1,2)]
        if T[0]=='a':a=(H>35)&(H<100)&(s>45)&(v>120);b=((H>140)|(H<8))&(s>45)&(v>140)
        else:a=(H>35)&(H<125)&(s>60)&(v>190);b=((H>165)|(H<14))&(s>90)&(v>170)
        for w in(0,1):
            if z['Q'][i,w]<.3:continue
            t=np.linalg.norm(P[i,w,[11,12],:2].mean(0)-P[i,w,[23,24],:2].mean(0));r=int(t*.8)
            for q in(15,16):
                x,y=P[i,w,q,:2].astype(int);sl=np.s_[max(0,y-r):y+r,max(0,x-r):x+r]
                S[i,w,0]+=a[sl].sum()/t;S[i,w,1]+=b[sl].sum()/t
    n=lambda x:x/(x.sum()+3);un=np.array([[-(n(S[i,:,0])[0]+n(S[i,:,1])[1]),-(n(S[i,:,0])[1]+n(S[i,:,1])[0])] for i in range(N)]);c=un[0].copy();bk=[]
    # a change of place costs, unless both stand on one spot
    d=np.linalg.norm(P[:,0,[11,12,23,24],:2].mean(1)-P[:,1,[11,12,23,24],:2].mean(1),axis=-1)
    for i in range(1,N):
        k=6. if d[max(0,i-3):i+3].min()>160 else 1.5;t=np.array([[c[0],c[1]+k],[c[0]+k,c[1]]]);bk.append(t.argmin(1));c=t.min(1)+un[i]
    k=int(c.argmin());o=[k]
    for b in bk[::-1]:k=int(b[k]);o.append(k)
    o=np.array(o[::-1])
    for i in np.where(o==1)[0]:
        for q in('P','W','Q','C'):z[q][i]=z[q][i][::-1]
    np.savez(f't/{T}.npz',**z);print(T,'swapped',(o==1).sum(),'of',N)
    E=[(11,13),(13,15),(12,14),(14,16),(11,12),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28)];cap=cv2.VideoCapture(L[1]);I=[]
    for i in range(N):
        ok,im=cap.read()
        if i%max(1,N//32):continue
        for w,cl in((0,(80,255,80)),(1,(80,80,255))):
            for x,y in E:cv2.line(im,tuple(z['P'][i,w,x,:2].astype(int)),tuple(z['P'][i,w,y,:2].astype(int)),cl,5)
        cv2.putText(im,str(i),(20,90),0,3,(0,255,255),6);I.append(cv2.resize(im,(400,225)))
    I=I[:35]+[np.zeros_like(I[0])]*(35-len(I));cv2.imwrite(f'id_{T}.jpg',np.vstack([np.hstack(I[k:k+7]) for k in range(0,35,7)]))
