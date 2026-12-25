import cv2,numpy as np,sys
T,s,o=sys.argv[1],int(sys.argv[2]),sys.argv[3];z=np.load(T+'_fit.npz');J=z['J'];g=z['g'];u=z['u'];a=int(z['a0']);bl=float(z['p_bl']);N=len(J);R=[]
E_=[(0,1),(0,2),(2,4),(1,3),(3,5),(0,6),(1,7),(6,7),(6,8),(8,10),(7,9),(9,11),(10,12),(11,13)];col=((0,220,255),(255,220,0));bc=((255,60,200),(120,255,60))
fr=range(0,N,s) if len(sys.argv)<6 else range(int(sys.argv[4])-a,int(sys.argv[5])-a+1,s)
for i in fr:
    im=cv2.imread(f'{T}/{a+i:04d}.jpg')
    for w in(0,1):
        q=z['uv'][i,w]
        for x,y in E_:cv2.line(im,tuple(q[x].astype(int)),tuple(q[y].astype(int)),tuple(int(c*(1 if x%2==0 else .55)) for c in col[w]),7)
        b=z['st'][i,w];cv2.line(im,tuple(b[0].astype(int)),tuple(b[1].astype(int)),(255,255,255),5)
    im=cv2.resize(im,(400,225),interpolation=cv2.INTER_AREA);cv2.putText(im,str(a+i),(4,16),0,.5,(0,0,255),1)
    # turn so that the line between the two runs across
    c=J[i,:,6:8].mean((0,1));d=(J[i,1,6:8].mean(0)-J[i,0,6:8].mean(0))[:2];t=np.arctan2(d[1],d[0]);
    pics=[im]
    for view in('side','top'):
        I=np.full((225,230,3),35,'u1');k=78
        def pr(X):
            v=X-c;xx=v[0]*np.cos(t)+v[1]*np.sin(t);yy=-v[0]*np.sin(t)+v[1]*np.cos(t);return (int(115+xx*k),int(200-X[2]*k*1.05)) if view=='side' else (int(115+xx*k),int(112-yy*k))
        if view=='side':cv2.line(I,(0,200),(230,200),(90,90,90),1)
        for w in(0,1):
            for x,y in E_:cv2.line(I,pr(J[i,w,x]),pr(J[i,w,y]),tuple(int(c_*(1 if x%2==0 else .55)) for c_ in col[w]),2,cv2.LINE_AA)
            h=J[i,w,:2].mean(0)+z['Rc'][i,w,:,2]*.25;cv2.circle(I,pr(h),8,col[w],1);cv2.line(I,pr(g[i,w]-u[i,w]*.12),pr(g[i,w]+u[i,w]*(.1+bl)),bc[w],2,cv2.LINE_AA)
        pics.append(I)
    R.append(np.hstack(pics))
while len(R)%2:R.append(R[-1]*0)
cv2.imwrite(o,np.vstack([np.hstack(R[i:i+2]) for i in range(0,len(R),2)]))
