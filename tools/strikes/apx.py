import sys,json,numpy as np
sys.path[:0]=['/tmp/duel/w'];sys.argv,AR=sys.argv[:1],sys.argv
from build import *
z=np.load(f'/tmp/vp/{AR[1]}_fit.npz');b=json.load(open(f'/tmp/vp/{AR[1]}.json'))['beats'];X=np.fromfile(f'/tmp/fg/c/{AR[1]}.out','<f4').reshape(2,-1,53,4,4).astype(float)
for x in b:
    if x['kind']!='s':continue
    w=x['att'];o=1-w
    for d in(-7,0):
        t=x['t1']+d;f=z['p_root'][x['t1'],o,:2]-z['p_root'][x['t1'],w,:2];f/=np.linalg.norm(f);l=np.array([-f[1],f[0]])
        v=(z['g']-z['sm'])[t,w];yaw=lambda R:np.degrees(np.arctan2(-(R[:2,1]@l),-(R[:2,1]@f)))
        u=z['u'][t,w];M=X[w][t:t+1];c=(pt(M,I('rhumerus'))+pt(M,I('lhumerus')))[0]/2;f3=X[o][x['t1']][I('pelvis')][:3,:3]@base[I('pelvis')]+X[o][x['t1']][I('pelvis')][:3,3]-pt(X[w][x['t1']][None],I('pelvis'))[0];f3=f3[:2]/np.linalg.norm(f3[:2]);l3=np.array([-f3[1],f3[0]]);g=(bpt(M)[0]-c)/36.5
        Q=X[w][t][I('thoracic')][:3,:3];
        print(x['line'],d,'solver hands ahead %.2f left %.2f up %.2f'%(v[:2]@f,v[:2]@l,v[2]),'chest %.0f hips %.0f'%(yaw(z['Rc'][t,w]),yaw(z['Rp'][t,w])),'| skeleton %.2f %.2f %.2f'%(g[:2]@f3,g[:2]@l3,g[2]),'chest %.0f'%np.degrees(np.arctan2(-(Q[:2,1]@l3),-(Q[:2,1]@f3))))
