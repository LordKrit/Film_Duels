import numpy as np,json,sys
n=sys.argv[1];z=np.load(f'/tmp/vp/{n}_fit.npz');m=json.load(open(f'/tmp/vp/{n}.json'));tip=z['g']+z['u'];h=z['J'][:,:,5];pel=z['J'][:,:,6:8].mean(2);R={}
for b in m['beats']:
    if b['kind']!='s':continue
    a,c,w=b['t0'],b['t1'],b['att'];v=np.linalg.norm(np.diff(tip[a:c+1,w],axis=0),axis=1)*60;hv=np.linalg.norm(np.diff(h[a:c+1,w],axis=0),axis=1);P=z['Rp'][a:c+1,w];C=z['Rc'][a:c+1,w];yr=lambda M:np.degrees(np.unwrap(np.arctan2(M[:,1,0],M[:,0,0])));tw=yr(C)-yr(P)
    R.setdefault(b['line'],[]).append((v.max(),len(v)-1-v.argmax(),v[-1],v.mean(),hv.max()/hv.mean(),np.ptp(yr(C)),np.ptp(yr(P)),np.abs(tw).max(),np.ptp(pel[a:c+1,w,2])*100,np.linalg.norm(pel[c,w,:2]-pel[a,w,:2])*100))
print('line  n | tip peak, samples before touch, at touch, mean | hand top/mean | chest turn, hip turn, twist | hips up-down cm, travel cm')
for k in sorted(R):print(k,len(R[k]),np.median(R[k],0).round(1),'tip peak range',np.min(R[k],0)[0].round(1),np.max(R[k],0)[0].round(1))
