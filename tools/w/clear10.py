from build import *;import json
X=(lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4))('q10').astype(float);bt=json.load(open('/tmp/vp/q10.json'))['beats']
p=[bpt(X[w]) for w in(0,1)];u=[bdr(X[w]) for w in(0,1)]
SEG=[('cranium','cervical'),('cervical','pelvis'),('lfemurYZ','ltibia'),('rfemurYZ','rtibia'),('ltibia','ltalus'),('rtibia','rtalus'),('lhumerus','lradius'),('rhumerus','rradius')];done=set();r=[]
for i,b in enumerate(bt):
    if b['kind'] in tuple('ulijw') and (b['kind'],b['line']) not in done:
        done.add((b['kind'],b['line']));best=(99,);a=b['att'];o=1-a
        for t in range(b['t0']+6,bt[i+1]['t1']+4):
            J={j:X[o][t][I(j)][:3,:3]@base[I(j)]+X[o][t][I(j)][:3,3] for q in SEG for j in q};J['cranium']=J['cranium']+X[o][t][I('cranium')][:3,:3]@np.array([0,0,5.]);A=p[a][t]+np.linspace(0,38,40)[:,None]*u[a][t]
            for q,s_ in SEG:
                d=np.linalg.norm(A[:,None]-(J[q]+(J[s_]-J[q])*np.linspace(0,1,12)[:,None])[None],axis=2).min()
                if d<best[0]:best=(round(d,1),q,t-b['t1'])
        r.append((b['kind']+b['line'],)+best)
print('CLEAR',r)
# head life: turn per second relative to the chest, and range
for w in(0,1):
    A=np.swapaxes(X[w][:,I('thoracic'),:3,:3],1,2)@X[w][:,I('cranium'),:3,:3];e=R.from_matrix(A).as_euler('zxy',degrees=True);T=X[w][:,I('thoracic'),:3,:3];P=X[w][:,I('pelvis'),:3,:3];te=R.from_matrix(np.swapaxes(P,1,2)@T).as_euler('zxy',degrees=True)
    print('AB'[w],'head on chest: spread yaw/pitch/tilt',np.percentile(e,95,axis=0).round()-np.percentile(e,5,axis=0).round(),'chest on hips',np.percentile(te,95,axis=0).round()-np.percentile(te,5,axis=0).round())
