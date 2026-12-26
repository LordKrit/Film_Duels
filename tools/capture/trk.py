# trk.py TAKE... : all people in every frame -> /tmp/yp/T.npz (list of K,C)
import sys;sys.path.insert(0,'/tmp/yp');import cv2,numpy as np,pickle
from det import *
lut=(255*(np.arange(256)/255.)**.5).astype('u1')
for T in sys.argv[1:]:
    c=cv2.VideoCapture(f'/tmp/moc/src/{T}.mp4');R=[]
    while True:
        ok,im=c.read()
        if not ok:break
        if T[0]=='f':im=cv2.LUT(im,lut)
        K,C,B=detect(im,conf=.10,iou=.8);R.append((K,C,B))
        if len(R)%20==0:print(T,len(R),flush=True)
    pickle.dump(R,open(f'/tmp/yp/{T}.pkl','wb'));print(T,'done',len(R),flush=True)
