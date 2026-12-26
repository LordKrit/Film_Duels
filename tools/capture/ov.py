# ov.py OUT step cols out.jpg : solved bodies over the film, and the same from the side and from above
import sys,cv2,numpy as np,json
OUT,st,co,of=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4];m=json.load(open(f'/tmp/vp/{OUT}.json'));z=np.load(f'/tmp/yp/{OUT}_cam.npz');q=np.load(f'/tmp/vp/{OUT}_fit.npz');c=cv2.VideoCapture(f"/tmp/moc/src/{m['take']}.mp4");c.set(1,m['a0']);LUT=(255*(np.arange(256)/255.)**.5).astype('u1');ED=[(0,1),(0,2),(2,4),(1,3),(3,5),(0,6),(1,7),(6,7),(6,8),(8,10),(7,9),(9,11),(10,12),(11,13)];LF={0,2,4,6,8,10,12};CL=[(80,255,80),(80,80,255)];IM=[]
ct=q['J'][:,:,6:8].mean((1,2));T=len(ct)
def dr(im,p,w,t):
    for a,b in ED:cv2.line(im,tuple(p[a].astype(int)),tuple(p[b].astype(int)),(255,200,0) if a in LF and b in LF else CL[w],t,cv2.LINE_AA)
for i in range(m['b0']-m['a0']+1):
    ok,im=c.read()
    if i%st:continue
    im=cv2.LUT(im,LUT) if m['take'][0]=='f' else im;t=min(T-1,int(round(z['ti'][i])));raw=im.copy()
    for w in(0,1):
        dr(im,z['uv'][i,w],w,6);a,b=z['st'][i,w];cv2.line(im,tuple(a.astype(int)),tuple(b.astype(int)),(0,255,255),4)
    v=np.full((1080,1000,3),40,'u1');h=np.full((1080,700,3),25,'u1');g=q['g'][t];u=q['u'][t]
    for w in(0,1):
        X=q['J'][t,w];f=lambda x:np.stack([500+(x[...,0]-ct[t,0])*330,900-x[...,2]*330],-1);dr(v,f(X),w,5);k=f(np.stack([g[w],g[w]+u[w]]));cv2.line(v,tuple(k[0].astype(int)),tuple(k[1].astype(int)),(0,255,255),4);f=lambda x:np.stack([350+(x[...,0]-ct[t,0])*230,540-(x[...,1]-ct[t,1])*230],-1);dr(h,f(X),w,4);k=f(np.stack([g[w],g[w]+u[w]]));cv2.line(h,tuple(k[0].astype(int)),tuple(k[1].astype(int)),(0,255,255),3)
        for e in(0,1):
            if z['on'][t,w,e]:cv2.circle(h,tuple(f(X[10+e]).astype(int)),16,(255,255,255),3);cv2.circle(v,tuple(np.array([500+(X[10+e,0]-ct[t,0])*330,900-X[10+e,2]*330]).astype(int)),14,(255,255,255),3)
    cv2.line(v,(0,929-29),(1000,900),(90,90,90),2);cv2.putText(im,str(m['a0']+i),(20,90),0,3,(0,255,255),6);IM.append(cv2.resize(np.hstack([im,v,h]),(870,260),interpolation=cv2.INTER_AREA))
IM+=[IM[0]*0]*(-len(IM)%co);cv2.imwrite(of,np.vstack([np.hstack(IM[k:k+co]) for k in range(0,len(IM),co)]),[1,85])
