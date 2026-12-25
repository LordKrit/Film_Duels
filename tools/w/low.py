import sys;A_=sys.argv[:];sys.argv=sys.argv[:1]
import json,build as B;from build import *
for T in A_[1:]:
    X=np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4)[:,::2].astype(float);bt=json.load(open('/tmp/vp/%s.json'%T))['beats'];m=np.zeros(X.shape[1],bool)
    for b in bt:
        if b['kind']=='Y':m[b['t0']//2:b['t1']//2]=1
    o=[]
    for n,r in(('pelvis',5),('thoracic',5),('cranium',5),('rhumerus',2.5),('lhumerus',2.5),('rradius',1.8),('lradius',1.8),('rhand',1.5),('lhand',1.5),('ltibia',2),('rtibia',2),('ltalus',3.5),('rtalus',3.5)):
        z=np.stack([pt(X[w],I(n))[:,2]-GROUND for w in(0,1)]);f=z[:,m]-r;o.append('%s %.1f (%.0f%%)'%(n,f.min(),100*(f<-.8).mean()))
    print(T,' '.join(o))
