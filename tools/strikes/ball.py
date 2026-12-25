# does the point the foot stands on stay where it is?  + hands/feet pops
import sys,os;sys.path.insert(0,'/tmp/duel/w');os.chdir('/tmp/duel/w');from build import *
T=sys.argv[1];M=(lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4))(T).astype(float)
for w in(0,1):
    for s in 'lr':
        c=I(s+'talus');q=[np.einsum('nij,j->ni',M[w,:,c,:3,:3],base[c]+np.array(o))+M[w,:,c,:3,3] for o in((0,1.8,-4.5),(0,-5,-4.5))];low=np.minimum(q[0][:,2],q[1][:,2]);k=(q[1][:,2]<q[0][:,2]).astype(int);p=np.where(k[:,None]==1,q[1],q[0]);v=np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1);on=(low[1:]<GROUND+.35)&(low[:-1]<GROUND+.35)&(k[1:]==k[:-1]);print('MS'[w],s,'on the floor %.0f%%'%(100*on.mean()),'pivot moves per frame at 30',(np.percentile(v[on],[50,75,90])*2).round(2),'lowest',(low.min()-GROUND).round(1))
