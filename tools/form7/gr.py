import cv2,numpy as np,sys
T,fr,w,o=sys.argv[1],eval(sys.argv[2]),int(sys.argv[3]),sys.argv[4];z=np.load(T+'.npz');P=z['P'];a=int(z['a']);R=[]
for f in fr:
    im=cv2.imread(f'{T}/{f:04d}.jpg');c=P[f-a,w,[11,12,15,16],:2].mean(0);S=720;x0=int(np.clip(c[0]-S/2,0,1920-S));y0=int(np.clip(c[1]-S/2+40,0,1080-S));x0-=x0%100;y0-=y0%20
    I=im[y0:y0+S,x0:x0+S].copy()
    for v in range(0,S,100):
        cv2.line(I,(v,0),(v,S),(255,255,255),1);cv2.putText(I,str(x0+v),(v+2,S-6),0,.75,(0,255,255),2)
    for v in range((100-y0%100)%100,S,100):cv2.line(I,(0,v),(S,v),(255,255,255),1);cv2.putText(I,str(y0+v),(2,v-3),0,.75,(0,255,255),2)
    cv2.putText(I,'#%d'%f,(560,40),0,1.2,(0,0,255),3);R.append(cv2.resize(I,(480,480),interpolation=cv2.INTER_AREA))
while len(R)%4:R.append(R[-1]*0)
cv2.imwrite(o,np.vstack([np.hstack(R[i:i+4]) for i in range(0,len(R),4)]))
