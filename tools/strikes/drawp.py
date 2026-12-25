import cv2,numpy as np,sys;from canon import *
def draw(p,labels,o,cols=4,W=300):
    q={k:np.array(v) for k,v in joints({k:jnp.array(p[k]) for k in KEYS}).items()};R=[]
    E_=[(0,1),(0,2),(2,4),(1,3),(3,5),(0,6),(1,7),(6,7),(6,8),(8,10),(7,9),(9,11),(10,12),(11,13)];col=((255,120,220),(90,90,255))
    for i in range(len(labels)):
        I=np.full((int(W*1.35),W,3),30,'u1');k=W/3.2;c=q['J'][i,:,6:8].mean((0,1))
        for view in(0,1):
            pr=(lambda X:(int(W/2+(X[0]-c[0])*k),int(W*.86-X[2]*k*1.05))) if view==0 else (lambda X:(int(W/2+(X[0]-c[0])*k),int(W*1.12-(X[1]-c[1])*k)))
            if view==0:cv2.line(I,(0,int(W*.86)),(W,int(W*.86)),(80,80,80),1)
            for w in(0,1):
                for a,b in E_:cv2.line(I,pr(q['J'][i,w,a]),pr(q['J'][i,w,b]),tuple(int(v*(1 if a%2==0 else .5)) for v in col[w]),2,cv2.LINE_AA)
                cv2.circle(I,pr(q['J'][i,w,:2].mean(0)+q['Rc'][i,w][:,2]*.25),int(W*.035),col[w],1);cv2.line(I,pr(q['g'][i,w]-q['u'][i,w]*.12),pr(q['g'][i,w]+q['u'][i,w]*BL),(255,255,255) if w==0 else (120,200,255),2,cv2.LINE_AA)
        cv2.putText(I,labels[i],(4,14),0,.45,(0,255,255),1);R.append(I)
    while len(R)%cols:R.append(R[-1]*0)
    cv2.imwrite(o,np.vstack([np.hstack(R[i:i+cols]) for i in range(0,len(R),cols)]))
if __name__=='__main__':
    z=np.load('canon.npz');draw({k:z[k] for k in KEYS},[str(n) for n in z['names']],'canon.jpg')
