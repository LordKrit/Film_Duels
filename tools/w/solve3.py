from solve2 import *;import keys as K
from scipy.spatial import cKDTree;from scipy.spatial.transform import Rotation as R
lib=np.load('lib.npz');LB=34.
def crot(w):
    # chest: turn, then lean in the picture plane (x) and away from the camera (y)
    b=np.radians(beta[w]);lx=np.radians(lean[w][:,0]);ly=np.radians(lean[w][:,1])
    ax=np.stack([np.cos(b)*0+1,0*b,0*b],-1);  # view frame
    tilt=R.from_rotvec(np.stack([-ly,lx,0*b],-1));return R.from_euler('z',-b[:,None])*tilt*R.from_euler('z',np.radians(yaw[w]+90)[:,None])
RC=[crot(w) for w in(0,1)]
view=[R.from_euler('z',-np.radians(beta[w])[:,None]) for w in(0,1)]
rng=lambda q:np.any([(F>=a)&(F<=b) for a,b in q],0)
ONE=[rng(K.ONEM),rng(K.ONES)]
SC0=np.array([0,1.,54.5])
trees={}
fe=lambda g,u:np.c_[g,u*9]
for t in(0,1):
    ok=np.where(lib['two']==bool(t))[0] if t else np.arange(len(lib['g']));trees[t]=(cKDTree(fe(lib['g'][ok],lib['u'][ok])),ok)
def solve(w,offs=None):
    k=1/bias[w,0];g=G[w]*k;u=U[w]*k/LB;n=np.linalg.norm(u,axis=1);u=u/np.maximum(n,1)[:,None];uy=np.sqrt(np.maximum(1-(u**2).sum(1),0));uy=np.where(uy<.12,uy*.5,uy)
    ys=np.arange(-22,22.1,1.5);S=[(y,s) for y in ys for s in(1,-1)];nS=len(S);cost=np.zeros((N,nS));P3=np.zeros((N,nS,3));U3=np.zeros((N,nS,3))
    for j,(y,sg) in enumerate(S):
        P3[:,j]=np.stack([g[:,0],np.full(N,y),-g[:,1]],-1);v=np.stack([u[:,0],sg*uy,-u[:,1]],-1);U3[:,j]=v/np.linalg.norm(v,axis=1,keepdims=True)
    for i in range(N):
        A=(RC[w][i].inv()*view[w][i]).as_matrix();gc=P3[i]@A.T+SC0;uc=U3[i]@A.T;tr,ok=trees[0 if ONE[w][i] else 1];d,_=tr.query(fe(gc,uc));fw=-(gc[:,1]-1);r=np.linalg.norm(gc-SC0,axis=1)
        cost[i]=(d/5)**2+.5*np.maximum(0,3-fw)+np.maximum(0,r-23)**2*.3+.02*np.maximum(0,8-r)**2
    yy=np.array([s[0] for s in S]);sg=np.array([s[1] for s in S]);T=np.minimum((yy[:,None]-yy[None])**2*.12,12);bk=np.zeros((N,nS),int);c=cost[0]
    for i in range(1,N):
        fl=(U3[i][:,None]*U3[i-1][None]).sum(-1);t=c[None]+T+4*(1-np.clip(fl,-1,1));bk[i]=t.argmin(1);c=t.min(1)+cost[i]
    p=[int(c.argmin())]
    for i in range(N-1,0,-1):p.append(bk[i][p[-1]])
    p=np.array(p[::-1]);r=np.arange(N);return P3[r,p],U3[r,p],cost[r,p]
def slerpsm(v,s):v=gf(v,s,axis=0);return v/np.linalg.norm(v,axis=1,keepdims=True)
if __name__=='__main__':
    o={}
    for w in(0,1):
        p,u,c=solve(w);print('MS'[w],'cost pct',np.percentile(c,[25,50,75,90]).round(2),'depth std',p[:,1].std().round(1));bad=[int(f) for f in F[c>6]];print('bad',len(bad),bad[::6])
        o['p%d'%w]=p;o['u%d'%w]=u
    np.savez('s3.npz',**o)
    # world: do the blades meet at the flashes?
    import pickle;fl=np.array([a[1] for a in pickle.load(open('../comps.pkl','rb'))])
    q=[];
    for w in(0,1):
        gr=np.c_[pos[w],np.zeros(N)-cr[w]*.8]+view[w].apply(gf(o['p%d'%w],1,axis=0));q.append((gr,view[w].apply(slerpsm(o['u%d'%w],.7))))
    def seg(p,u,q,v,L=38):
        w0=p-q;b=u@v;d=u@w0;e=v@w0;D=1-b*b+1e-6;s=np.clip((b*e-d)/D,0,L);t=np.clip(e+b*s,0,L);s=np.clip(b*t-d,0,L);return np.linalg.norm(p+u*s-q-v*t),s,t
    pk=[i for i in range(1,N-1) if fl[i]>.05 and fl[i]>=fl[i-1] and fl[i]>fl[i+1]]
    print([(int(F[i]),round(seg(q[0][0][i],q[0][1][i],q[1][0][i],q[1][1][i])[0],1)) for i in pk])
