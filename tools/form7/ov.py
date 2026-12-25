import cv2,numpy as np,sys
T,s,o=sys.argv[1],int(sys.argv[2]),sys.argv[3];z=np.load(T+'.npz');P=z['P'];a=int(z['a']);B=np.load(T+'_b.npy');R=[]
E_=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28),(27,31),(28,32)]
for i in range(0,len(P),s):
    im=cv2.imread(f'{T}/{a+i:04d}.jpg')
    for w,c in((0,(0,255,255)),(1,(255,255,0))):
        for x,y in E_:cv2.line(im,tuple(P[i,w,x,:2].astype(int)),tuple(P[i,w,y,:2].astype(int)),c if x%2 else tuple(int(v*.55) for v in c),7)
        if B[i,w,4]>0:cv2.line(im,tuple(B[i,w,:2].astype(int)),tuple(B[i,w,2:4].astype(int)),(255,0,255) if w==0 else (0,0,0),6);cv2.circle(im,tuple(B[i,w,2:4].astype(int)),12,(255,255,255),-1)
    im=cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA);cv2.putText(im,str(a+i),(4,16),0,.5,(0,0,255),1);R.append(im)
while len(R)%4:R.append(R[-1]*0)
cv2.imwrite(o,np.vstack([np.hstack(R[i:i+4]) for i in range(0,len(R),4)]))
