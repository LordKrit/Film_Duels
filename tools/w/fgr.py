import sys;from view import *;from lib import *;import json
T,a,b,s,o=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5];M=(lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4))(T);m=json.load(open(f'/tmp/vp/{T}.json'));R=[]
for i in range(a,b+1,s):
    p=pt(M[:,i],I('pelvis'));c=p.mean(0);v=(p[1]-p[0])[:2]*(1 if len(sys.argv)<7 else 1);v/=np.linalg.norm(v);a_=np.radians(float(sys.argv[6]));d=np.array([v[1],-v[0]]);d=d*np.cos(a_)+v*np.sin(a_)
    im=scene(M[:,i],np.r_[c[:2]+d*150,58],np.r_[c[:2],36],fov=36,wh=(360,300));x=([b_ for b_ in m['beats'] if b_['t0']<i<=b_['t1']] or m['beats'][:1])[0];cv2.putText(im,f"{i} {x['kind']}{x['line'] or ''} {'Mace' if x['att']==0 else 'Sid'} {i-x['t1']}",(4,14),0,.45,(0,255,255),1);R.append(im)
while len(R)%5:R.append(R[-1]*0)
cv2.imwrite(o,np.vstack([np.hstack(R[i:i+5]) for i in range(0,len(R),5)]))
