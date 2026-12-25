import sys,numpy as np,cv2
Z=np.load('fused.npz');F=Z['F'];P=Z['P'];C=Z['C']
try:B=np.load('blade.npz')['B']
except Exception:B=None
E_=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28)]
def draw(f,w=380):
    i=f-F[0];im=cv2.resize(cv2.imread(f'f/{f:04d}.jpg'),(w,w*9//16),interpolation=cv2.INTER_AREA);k=w/1920
    for p,c,col,bc in zip(P[:,i],C[:,i],((80,255,80),(60,160,255)),((255,255,0),(0,255,255))):
        for a,b in E_:
            if min(c[a],c[b])>.12:cv2.line(im,tuple(int(x) for x in p[a]*k),tuple(int(x) for x in p[b]*k),col if a%2 else tuple(int(x*.55) for x in col),2,cv2.LINE_AA)
        if c[0]>.3:cv2.circle(im,tuple(int(x) for x in p[0]*k),3,col,-1)
    if B is not None:
        for w_ in(0,1):
            b=B[w_,i]
            if b[4]>0:cv2.line(im,(int(b[0]*k),int(b[1]*k)),(int(b[2]*k),int(b[3]*k)),((255,255,0),(0,255,255))[w_],2,cv2.LINE_AA);cv2.circle(im,(int(b[0]*k),int(b[1]*k)),4,((255,255,0),(0,255,255))[w_],1)
    cv2.putText(im,str(f),(4,16),0,.5,(0,255,255),1,cv2.LINE_AA);return im
def sheet(fs,out,c=5,w=380):
    R=[draw(f,w) for f in fs]
    while len(R)%c:R.append(R[-1]*0)
    cv2.imwrite(out,np.vstack([np.hstack(R[i:i+c]) for i in range(0,len(R),c)]),[1,84])
if __name__=='__main__':a,b,s=map(int,sys.argv[1:4]);sheet(range(a,b,s),sys.argv[4])
