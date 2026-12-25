import cv2,numpy as np,sys
T,fr,o=sys.argv[1],eval(sys.argv[2]),sys.argv[3];c=int(sys.argv[4]) if len(sys.argv)>4 else 6;z=np.load(T+'.npz');P=z['P'];a=int(z['a']);R=[]
for f in fr:
    im=cv2.imread(f'{T}/{f:04d}.jpg');q=P[f-a,:,:29,:2].reshape(-1,2);x0,y0=q.min(0);x1,y1=q.max(0);cx=(x0+x1)/2;w=max(x1-x0+500,(y1-y0+200)*1.25);w=min(w,1500);h=w/1.25;y0=max(0,y0-240);X0=int(np.clip(cx-w/2,0,1920-w));Y0=int(np.clip(y0,0,max(0,1080-h)));I=im[Y0:int(Y0+h),X0:int(X0+w)]
    I=cv2.resize(I,(320,256),interpolation=cv2.INTER_AREA);cv2.putText(I,str(f),(4,18),0,.6,(0,0,255),2);R.append(I)
while len(R)%c:R.append(R[-1]*0)
cv2.imwrite(o,np.vstack([np.hstack(R[i:i+c]) for i in range(0,len(R),c)]))
