# people and their joints in a picture (17 joints, x y confidence)
import onnxruntime as ort,numpy as np,cv2
so=ort.SessionOptions();so.intra_op_num_threads=2;S=ort.InferenceSession('/tmp/yp/p6.onnx',so,providers=['CPUExecutionProvider']);sg=lambda v:1/(1+np.exp(-v))
def detect(im,w=1280,conf=.15,iou=.75):
    h0,w0=im.shape[:2];r=w/w0;h=int(np.ceil(h0*r/64)*64);b=cv2.resize(im,(w,int(round(h0*r))),interpolation=cv2.INTER_LINEAR if r>1 else cv2.INTER_AREA);p=np.full((h,w,3),114,np.uint8);p[:b.shape[0]]=b;x=p[:,:,::-1].transpose(2,0,1)[None].astype('f4')/255
    O=dict(zip([o.name for o in S.get_outputs()],S.run(None,{'x':x})));B=[];C=[];K=[]
    for l,s in enumerate((8,16,32,64)):
        b_,c,k=[O[f'{n}_{l}'][0] for n in('cv2','cv3','cv4')];H,W=c.shape[1:];gy,gx=np.mgrid[:H,:W];c=sg(c[0]);m=c>conf
        if not m.any():continue
        d=b_.reshape(4,16,H,W)[:,:,m];d=np.exp(d-d.max(1,keepdims=True));d=(d/d.sum(1,keepdims=True)*np.arange(16)[None,:,None]).sum(1);X,Y=gx[m]+.5,gy[m]+.5
        B.append(np.stack([X-d[0],Y-d[1],X+d[2],Y+d[3]],1)*s);C.append(c[m]);k=k.reshape(17,3,H,W)[:,:,m];K.append(np.stack([(k[:,0]*2+gx[m])*s,(k[:,1]*2+gy[m])*s,sg(k[:,2])],-1).transpose(1,0,2))
    if not B:return np.zeros((0,17,3)),np.zeros(0),np.zeros((0,4))
    B,C,K=map(np.concatenate,(B,C,K));o=np.argsort(-C);keep=[]
    for i in o:
        ok=True
        for j in keep:
            a=np.maximum(B[i,:2],B[j,:2]);z=np.minimum(B[i,2:],B[j,2:]);q=np.prod(np.maximum(z-a,0));u=np.prod(B[i,2:]-B[i,:2])+np.prod(B[j,2:]-B[j,:2])-q
            if q/u>iou:ok=False;break
        if ok:keep.append(i)
    K=K[keep].copy();K[...,:2]/=r;return K,C[keep],B[keep]/r
ED=[(5,7),(7,9),(6,8),(8,10),(5,6),(5,11),(6,12),(11,12),(11,13),(13,15),(12,14),(14,16),(0,5),(0,6)]
def draw(im,k,col,t=3):
    for a,b in ED:
        if k[a,2]>.3 and k[b,2]>.3:cv2.line(im,tuple(k[a,:2].astype(int)),tuple(k[b,:2].astype(int)),col,t,cv2.LINE_AA)
