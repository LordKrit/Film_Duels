import numpy as np,cv2,sys
from jk import *;import lib as L
U=L.U
def skinoff(pk3,path):
    t=pk(pk3,path).decode('latin1');return [l.split(',')[0].strip().lower() for l in t.splitlines() if ',' in l and l.split(',')[1].strip().lower() in('*off','')]
def load(pk3,m,sk):
    d=pk(pk3,f'models/players/{m}/model.glm');off=skinoff(pk3,f'models/players/{m}/{sk}');g=GLM(d);keep=[i for i,(n,_) in enumerate(g.surf) if n not in off];ok=np.isin(g.C,keep);g.T=g.T[ok];g.C=g.C[ok];used=np.unique(g.T);mp=np.full(len(g.V),-1);mp[used]=np.arange(len(used));g.V=g.V[used];g.B=g.B[used];g.W=g.W[used];g.T=mp[g.T];
    g.col=np.zeros((len(used),3));
    for t,c in zip(g.T,g.C):
        n=g.surf[c][0];g.col[t]=(150,118,92) if ('head' in n or 'hand' in n and 'plate' not in n) and 'hood' not in n else None if 0 else g.cl
    return g
GLM.cl=(150,120,90)
_c={}
def models():
    if _c:return _c['m']
    GLM.cl=(176,148,112);m=load(U+'MD_Models_Legends.pk3','macewindu_cw','model_default.skin');GLM.cl=(96,40,44);s=load(U+'zzzzz_palpatine_face9.pk3','PL_PalpatineChancellor','model_default.skin');m.col[(m.col==[150,118,92]).all(1)]=(92,64,48);s.col[(s.col==[150,118,92]).all(1)]=(196,160,138);_c['m']=(m,s);return _c['m']
def full(M):
    X=np.tile(np.eye(4),(L.G.nb,1,1));X[:53]=M
    for j in range(53,L.G.nb):X[j]=X[L.G.par[j]]
    return X
def scene(M2,eye,at,fov=42,wh=(364,205),fl=(0,0)):
    c=Cam(eye,at,fov,*wh);I_=c.img((40,36,34));c.floor(I_,z0=3.0,c=fl);
    for g,M in zip(models(),M2):c.mesh(I_,g.skin(full(M)).astype('f8'),g.T,g.col)
    for M,rgb in zip(M2,((255,90,170),(40,40,255))):
        p=L.bpt(M);u=L.bdr(M);c.blade(I_,p,p+u*38,rgb,r=.8);c.blade(I_,p-u*5,p,(120,120,120),r=.5)
    return I_[0][...,::-1].copy()
if __name__=='__main__':
    z=np.load(sys.argv[1]);M=z['M'];F=z['F'];a,b,s=map(int,sys.argv[2:5]);from solve2 import pos
    mid=pos.mean(0);R=[]
    for f in range(a,b,s):
        i=f-F[0];d=-mid[i]/np.linalg.norm(mid[i]);ey=np.r_[d*150,46];im=scene(M[:,i],ey,(0,0,32),fov=38);v=cv2.resize(cv2.imread(f'../f/{f:04d}.jpg'),(364,205),interpolation=cv2.INTER_AREA);cv2.putText(v,str(f),(4,16),0,.5,(0,255,255),1,cv2.LINE_AA);R.append(np.vstack([v,im]))
    k=5
    while len(R)%k:R.append(R[-1]*0)
    cv2.imwrite(sys.argv[5],np.vstack([np.hstack(R[i:i+k]) for i in range(0,len(R),k)]),[1,86])
