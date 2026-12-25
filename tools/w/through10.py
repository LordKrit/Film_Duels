from build import *;import json
X=(lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4))('h10').astype(float);bt=json.load(open('/tmp/vp/h10.json'))['beats']
p=[bpt(X[w]) for w in(0,1)];u=[bdr(X[w]) for w in(0,1)]
for i,b in enumerate(bt):
    if b['kind']=='h':
        r=[]
        for t in range(b['t0'],bt[i+2]['t1']):
            s=np.linspace(0,38,60);A=p[0][t]+s[:,None]*u[0][t];C=p[1][t]+s[:,None]*u[1][t];D=np.linalg.norm(A[:,None]-C[None],axis=2);i_,j_=np.unravel_index(D.argmin(),D.shape);n=np.cross(u[0][t],u[1][t]);sg=np.sign((A[i_]-C[j_])@n) if 2<i_<57 and 2<j_<57 else 0;r.append((D.min(),sg))
        d=np.array(r);cr=[b['t0']+k-b['t1'] for k in range(1,len(d)) if d[k,1]*d[k-1,1]<0];z=d[:b['t1']-b['t0']+20]
        c=b['t1'];body=min(np.linalg.norm(p[0][c]+s_*u[0][c]-X[1][c][I(j)][:3,:3]@base[I(j)]-X[1][c][I(j)][:3,3]) for s_ in np.linspace(0,38,40) for j in('cranium','cervical','thoracic','upper_lumbar','pelvis','lfemurYZ','rfemurYZ','ltibia','rtibia','lhumerus','rhumerus'))
        print(b['line'],'nearest %.1f at %d'%(z[:,0].min(),z[:,0].argmin()+b['t0']-b['t1']),'passes through at',cr,'blade to body at the touch %.1f'%body)
