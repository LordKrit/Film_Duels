# where the face points against where the other man's head is
import sys,json;sys.path.insert(0,'/tmp/duel/w');import os;os.chdir('/tmp/duel/w');from build import *
SET=sys.argv[1];M=(lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4))(SET).astype(float);bt=json.load(open(f'/tmp/vp/{SET}.json'))['beats'];c=I('cranium');wr=lambda a:(a+180)%360-180
O=[]
for w in(0,1):
    a,b=M[w],M[1-w];f=-a[:,c,:3,1];e=np.einsum('nij,j->ni',a[:,c,:3,:3],base[c])+a[:,c,:3,3];o=np.einsum('nij,j->ni',b[:,c,:3,:3],base[c])+b[:,c,:3,3];d=o-e
    y=wr(np.degrees(np.arctan2(f[:,1],f[:,0])-np.arctan2(d[:,1],d[:,0])));p=np.degrees(np.arcsin(f[:,2])-np.arctan2(d[:,2],np.linalg.norm(d[:,:2],axis=1)));r=a[:,c,:3,0];ro=np.degrees(np.arcsin(r[:,2]));O.append((y,p,ro))
for role in(0,1):
    print('striker' if role==0 else 'parries')
    import collections;D=collections.defaultdict(list)
    for x in bt:
        w=x['att'] if role==0 else 1-x['att'];s=slice(x['t0'],x['t1']);D[x['kind']+('>' if x.get('press') else '')].append(np.stack([O[w][k][s] for k in range(3)]))
    for k,v in D.items():
        v=np.concatenate(v,1);q=lambda i:np.percentile(np.abs(v[i]),[50,95]).round(0).astype(int);print('  %-3s yaw off %s pitch off %s (median %+.0f) roll %s'%(k,q(0),q(1),np.median(v[1]),q(2)))
