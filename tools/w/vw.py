import sys;from view import *;from lib import *
T,a,b,s,o=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5];z=np.load(f'/tmp/vp/{T}_md.npz');M=z['M'];a0=int(z['a0']);f=np.load(f'/tmp/vp/{T}_fit.npz');c0=f['J'][:,:,6:8].mean((1,2))[:,:2].mean(0);R=[]
for fr in range(a,b+1,s):
    i=fr-a0;c=(pt(M[:,i],I('pelvis'))).mean(0);e=np.r_[(f['p_cpos'][i]-c0)*36.5,1.4*36.5];d=e[:2]-c[:2];d/=np.linalg.norm(d)
    im=scene(M[:,i],np.r_[c[:2]+d*150,54],np.r_[c[:2],32],fov=40);side=np.array([-d[1],d[0]]);im2=scene(M[:,i],np.r_[c[:2]+(side*.94+d*.34)*150,54],np.r_[c[:2],32],fov=40)
    v=cv2.resize(cv2.imread(f'/tmp/vp/{T}/{fr:04d}.jpg'),(364,205),interpolation=cv2.INTER_AREA);cv2.putText(v,str(fr),(4,16),0,.5,(0,0,255),1);R.append(np.hstack([v,im,im2]))
while len(R)%2:R.append(R[-1]*0)
cv2.imwrite(o,np.vstack([np.hstack(R[i:i+2]) for i in range(0,len(R),2)]))
