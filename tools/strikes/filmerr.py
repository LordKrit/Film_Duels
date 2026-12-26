# filmerr.py SET : how far the exchanges, as the solver made them for the game, are from the captured takes (whole pair laid over each other once per exchange)
import sys,json,numpy as np;sys.path.insert(0,'/tmp/fg');import films
S=sys.argv[1];z=np.load(f'/tmp/vp/{S}_fit.npz');J=z['J'].astype(float);G=z['g'].astype(float);U=z['u'].astype(float);b=json.load(open(f'/tmp/vp/{S}.json'))['beats'];seen={}
for q in b:
    if q.get('film') and q['mv'][1]==0:
        n=q['mv'][0];p=films.piece(n);s=films.sample(p,0);T=len(s['J']);i=q['t1'];o=[0,1] if q['how']==0 else [1,0]
        A=np.concatenate([J[i:i+T,:],(G[i:i+T]+U[i:i+T]*.5)[:,:,None]],2);B=np.concatenate([s['J'],(s['g']+s['u']*.5)[:,:,None]],2)[:len(A)][:,o]
        a=A[...,:2].reshape(-1,2);c=B[...,:2].reshape(-1,2);a0,c0=a.mean(0),c.mean(0);H=(c-c0).T@(a-a0);th=np.arctan2(H[0,1]-H[1,0],H[0,0]+H[1,1]);R=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
        C=B.copy();C[...,:2]=(B[...,:2]-c0)@R.T+a0;d=np.linalg.norm(A-C,axis=-1)*100;d[...,-1]=d[...,-1]
        print(n,'joints cm median %.1f, 90 %% %.1f'%tuple(np.percentile(d[:,:,:14],[50,90])),'middle of the blade %.1f'%np.median(d[:,:,14]),'per joint',np.median(d[:,:,:14],axis=(0,1)).round(0).astype(int).tolist())
