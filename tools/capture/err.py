# err.py OUT.. : how far the joints of the finished skeleton are from the tracked joints in the picture, in centimetres on the body
import sys;A_=sys.argv[1:];sys.argv=sys.argv[:1];sys.path.insert(0,'/tmp/duel/w');import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):from build import *
import json
for OUT in A_:
    z=np.load(f'/tmp/yp/{OUT}_cam.npz');q=np.load(f'/tmp/vp/{OUT}_fit.npz');J_=q['J'].astype(float);c0=J_[:,:,6:8].mean((1,2))[:,:2].mean(0);f=open(f'/tmp/fg/c/{OUT}.bin','rb');N,NB_=np.frombuffer(f.read(8),'<i4');f.read(NB_*48);X=np.frombuffer(f.read(),'<f4').reshape(2,len(J_),53,4,4).astype(float);JN=['lhumerus','rhumerus','lradius','rradius','lhand','rhand','lfemurYZ','rfemurYZ','ltibia','rtibia','ltalus','rtalus']
    P=np.stack([np.einsum('wtij,j->wti',X[:,:,I(b),:3,:3],base[I(b)])+X[:,:,I(b),:3,3] for b in JN],2);zl=np.percentile(P[:,:,10:,2],2)-36.5*np.percentile(J_[:,:,10:12,2],2);P=(P-[0,0,zl])/36.5+np.r_[c0,0];ti=z['ti'];i0=np.minimum(ti.astype(int),P.shape[1]-2);fr=(ti-i0)[:,None,None];P=(P[:,i0]*(1-fr)+P[:,i0+1]*fr).transpose(1,0,2,3)
    c=z['cam'];y,x,r=c[:,0],c[:,1],c[:,2];o=0*y;e=1+o;M=lambda *a:np.stack([np.stack(a[k:k+3],-1) for k in(0,3,6)],-2);R_=M(np.cos(y),-np.sin(y),o,np.sin(y),np.cos(y),o,o,o,e)@M(e,o,o,o,np.cos(x),-np.sin(x),o,np.sin(x),np.cos(x))@np.array([[1,0,0],[0,0,1],[0,-1,0.]])@M(np.cos(r),-np.sin(r),o,np.sin(r),np.cos(r),o,o,o,e)
    v=np.einsum('nji,nwkj->nwki',R_,P-np.c_[z['cpos'],np.full(len(c),float(z['ch']))][:,None,None]);fc=(float(z['F0'])*np.exp(c[:,3]))[:,None,None];uv=np.stack([960+fc*v[...,0]/v[...,2],540+fc*v[...,1]/v[...,2]],-1);cm=v[...,2]/fc*100;d=np.linalg.norm(uv-z['O'],axis=-1)*cm;g=z['V']>.5
    print(OUT,'skeleton to picture, cm: median %.1f, 80 %% %.1f, 90 %% %.1f'%tuple(np.percentile(d[g],[50,80,90])),'| by joint',[round(float(np.median(d[:,:,k][g[:,:,k]])),1) for k in range(12)])
