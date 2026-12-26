# setfilm.py SET OUT who0 who1 from to [caption] ... : a stretch of a set (samples at 60) as a scene for scene.py
import sys,json,pickle;A_=sys.argv[:];sys.argv=sys.argv[:1];from build import *
def Rz_(a):
    c,s=np.cos(a),np.sin(a);q=np.zeros((len(a),4,4));q[:,0,0]=c;q[:,0,1]=-s;q[:,1,0]=s;q[:,1,1]=c;q[:,2,2]=q[:,3,3]=1;return q
sc=[];OUT=A_[1];a=A_[2:]
while a:
    S,w0,w1,t0,t1=a[:5];a=a[5:];X=np.fromfile('/tmp/fg/c/%s.out'%S,'<f4').reshape(2,-1,53,4,4)[:,int(t0):int(t1)+1:2].astype(float);o=np.stack([gf(pt(X[w],I('pelvis'))[:,:2],3,axis=0) for w in(0,1)]);dv=o[1]-o[0];an=gf(np.unwrap(np.arctan2(dv[:,1],dv[:,0])),4);y=[an,an+np.pi];lo=[]
    for w in(0,1):T=np.tile(np.eye(4),(len(an),1,1));T[:,:2,3]=-o[w];T[:,2,3]=-27.53;lo.append(np.einsum('nij,nbjk->nbik',Rz_(-(y[w]+np.pi/2))@T,X[w]))
    sc.append(dict(n=2,who=[w0,w1],P=np.stack(lo,1),o=o.transpose(1,0,2),y=np.degrees(np.stack(y,1)),nb=np.array([[2 if w in('maul',) else 1 for w in(w0,w1)]]*len(an)),fl=[[]]*len(an),name=S))
pickle.dump(sc,open('/tmp/hx9/%s.pkl'%OUT,'wb'));print([len(s['P']) for s in sc])
