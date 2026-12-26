import numpy as np,sys,shutil,os;sys.path.insert(0,'/tmp/fg');from unwind import *
for o in sys.argv[1:]:
    f=f'/tmp/vp/{o}_fit.npz'
    if not os.path.exists(f+'.bak'):shutil.copy(f,f+'.bak')
    z=dict(np.load(f+'.bak'));
    for w in(0,1):
        Rp,Rc,n=unwind(z['Rp'][:,w],z['Rc'][:,w],55,6,'%s man %d'%(o,w))
        if not n:continue
        for R,k,(a,b),wd in((Rc,'Rc',(0,1),None),(Rp,'Rp',(6,7),None)):
            old=z[k][:,w].astype(float);J=z['J'][:,w].astype(float);m=.5*(J[:,a]+J[:,b])
            for j in(a,b):l=np.einsum('tji,tj->ti',old,J[:,j]-m);l=np.median(l,0);z['J'][:,w,j]=np.where((np.abs(R-old).max((1,2))>1e-4)[:,None],m+np.einsum('tij,j->ti',R,l),J[:,j])
            z[k][:,w]=R
    np.savez(f,**z)
