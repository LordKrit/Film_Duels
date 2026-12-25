from build import *;import json
X=(lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4))('h10').astype(float);bt=json.load(open('/tmp/vp/h10.json'))['beats']
p=[bpt(X[w]) for w in(0,1)];u=[bdr(X[w]) for w in(0,1)]
SEG=[('cranium','cervical'),('cervical','pelvis'),('lfemurYZ','ltibia'),('rfemurYZ','rtibia'),('ltibia','ltalus'),('rtibia','rtalus'),('lhumerus','lradius'),('rhumerus','rradius')];res={}
for i,b in enumerate(bt):
    if b['kind']=='h':
        o=[]
        for t in range(b['t1']-4,b['t1']+12,2):
            J={j:X[1][t][I(j)][:3,:3]@base[I(j)]+X[1][t][I(j)][:3,3] for q in SEG for j in q};A=p[0][t]+np.linspace(0,38,40)[:,None]*u[0][t];o.append(min((np.linalg.norm(A[:,None]-(J[a]+(J[c]-J[a])*np.linspace(0,1,15)[:,None])[None],axis=2).min(),a) for a,c in SEG))
        k=next((k for k,x in enumerate(o) if x[0]<7),int(np.argmin([x[0] for x in o])));res[b['line']]=b['t1']//2-2+k;print(b['line'],'lands at frame %+d'%(k-2),o[k])
json.dump(res,open('/tmp/vp/land.json','w'))
