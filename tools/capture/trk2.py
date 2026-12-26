# like trk.py, but looks only at the part of the picture where the men are
import sys;sys.path.insert(0,'/tmp/yp');import cv2,numpy as np,pickle
from det import *
lut=(255*(np.arange(256)/255.)**.5).astype('u1')
for T in sys.argv[1:]:
    c=cv2.VideoCapture(f'/tmp/moc/src/{T}.mp4');R=[];bx=None
    while True:
        ok,im=c.read()
        if not ok:break
        if T[0]=='f':im=cv2.LUT(im,lut)
        x0=y0=0;sub=im
        if bx is not None:
            w=max((bx[2]-bx[0])*1.3+160,(bx[3]-bx[1])*1.15*1.6,700);w=min(1920,int(w));h=min(1080,int(w*.625))
            if w<1500:cx,cy=(bx[0]+bx[2])/2,(bx[1]+bx[3])/2;x0=int(np.clip(cx-w/2,0,1920-w));y0=int(np.clip(cy-h/2,0,1080-h));sub=im[y0:y0+h,x0:x0+w]
        K,C,B=detect(sub,w=960 if sub is not im else 1280,conf=.10,iou=.8);K[...,:2]+=[x0,y0];B=B+[x0,y0,x0,y0];R.append((K,C,B));g=C>.45
        bx=np.r_[B[g][:,:2].min(0),B[g][:,2:].max(0)] if g.sum()>=2 else None
        if len(R)%40==0:print(T,len(R),sub.shape,flush=True)
    pickle.dump(R,open(f'/tmp/yp/{T}.pkl','wb'));print(T,'done',len(R),flush=True)
