# armdp.py: a hand on a hilt, solved over the whole clip: roll round the hilt, a little give of the hilt in the palm, swing of the elbow.
# every wrist stays in the range of MD's own saber animations and nothing can jump (dynamic programming over all frames)
import numpy as np;from scipy.spatial.transform import Rotation as R;from scipy.ndimage import gaussian_filter1d as gf
STEP=float(__import__('os').environ.get('ARMSTEP','7.5'))
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def fr(d,p):d=nz(d);p=nz(p-(p*d).sum(-1,keepdims=True)*d);return np.stack([d,p,np.cross(d,p)],-1)
def rod(ax,a):   # rotation matrices about unit axes ax (...,3) by a (...)
    c,s=np.cos(a)[...,None,None],np.sin(a)[...,None,None];x,y,z=ax[...,0],ax[...,1],ax[...,2];o=np.zeros_like(x);K=np.stack([o,-z,y,z,o,-x,-y,x,o],-1).reshape(ax.shape[:-1]+(3,3));E=np.eye(3);return E*c+s*K+(1-c)*(ax[...,:,None]*ax[...,None,:])
def transport(u):   # a side direction that is carried along the blade without spinning round it
    n=len(u);q=np.zeros((n,3));a=np.array([0,0,1.]) if abs(u[0,2])<.8 else np.array([1.,0,0]);q[0]=nz(a-(a@u[0])*u[0])
    for i in range(1,n):
        v=np.cross(u[i-1],u[i]);c=u[i-1]@u[i];p=q[i-1]
        if c>-.999:p=p+np.cross(v,p)+np.cross(v,np.cross(v,p))/(1+c)
        q[i]=nz(p-(p@u[i])*u[i])
    return q
LIM=dict(r=((19,45,-45,98),(5,22,-35,45),(-16,24,-68,14)),l=((-27,45,-110,28),(-1,22,-45,42),(14,24,-22,62)))
def ikel(h,t,l1,l2,pole):
    v=t-h;l=np.linalg.norm(v,axis=-1,keepdims=True);lc=np.clip(l,abs(l1-l2)+.5,(l1+l2)*.993);d=v/np.maximum(l,1e-6);pl=nz(pole-(pole*d).sum(-1,keepdims=True)*d);x=(l1*l1-l2*l2+lc*lc)/(2*lc);return h+d*x+pl*np.sqrt(np.maximum(l1*l1-x*x,.01)),h+d*lc,(l-lc)[...,0],d,pl
def solve(side,sh,g,u,Rc,b_hand,b_fore,l1,l2,hr0,w0,g0,u0,e0,w=None,palm=-4.2,ev=None,fps=60.):
    '''hr0: hand skin rotation in the grip pose; w0 wrist, g0 hilt, u0 blade, e0 elbow there. returns hand rotation, blade-frame rotation, wrist, elbow, miss'''
    n=len(g);s_=1 if side=='l' else -1;w=np.ones(n) if w is None else w;tr=transport(u);side0=e0-w0;side0=nz(side0-(side0@u0)*u0);F0=fr(u0,side0);c0=g0+u0*palm;c=g+u*palm
    TH=np.radians(np.arange(0,360,STEP));DE=np.radians([-20,0,20.]) if STEP>8 else np.radians([-22,-11,0,11,22.]);PH=np.radians([-50,-25,0,25,50.]) if STEP>8 else np.radians([-60,-40,-20,0,20,40,60.]);nt,nd,np_=len(TH),len(DE),len(PH)
    pole=np.einsum('nij,j->ni',Rc,nz(np.array([.55*s_,.10,-.60])));ax=nz(b_hand-b_fore);bk=nz(np.array([0,1.,0])-ax*ax[1]);B=fr(ax,bk);e2=bk;e3=np.cross(ax,e2);C=np.zeros((n,nt,nd,np_),'f4')
    def cand(i,th,de,ph):   # all arrays broadcast: i frames
        q=tr[i]*np.cos(th)[...,None]+np.cross(u[i],tr[i])*np.sin(th)[...,None];X=np.stack([u[i],q,np.cross(u[i],q)],-1)@F0.T;k=np.cross(u[i],q);P=rod(k,de)@X;wr=c[i]+np.einsum('...ij,j->...i',P,w0-c0);e,t,mi,d,pl=ikel(sh[i],wr,l1,l2,pole[i]);
        pl2=pl*np.cos(ph)[...,None]+np.cross(d,pl)*np.sin(ph)[...,None];mid=e-pl*((e-sh[i])*pl).sum(-1,keepdims=True);el=mid+pl2*((e-sh[i])*pl).sum(-1,keepdims=True);f=nz(t-el);p1=nz(pl2-(pl2*f).sum(-1,keepdims=True)*f);R2=np.stack([f,p1,np.cross(f,p1)],-1)@B.T;return X,P,wr,t,el,mi,R2
    def angles(R2,H):
        Q=np.swapaxes(R2,-1,-2)@H;h=Q.reshape(-1,3,3);q=R.from_matrix(h).as_quat();tw=np.degrees(2*np.arctan2(q[:,:3]@ax,q[:,3]));tw=(tw+180)%360-180;v=np.einsum('nji,j->ni',h,ax);sh_=Q.shape[:-2];x_,y_=v@e2,v@e3;r_=np.sqrt(x_*x_+y_*y_)+1e-6;be=np.degrees(np.arctan2(r_,v@ax))/r_;return tw.reshape(sh_),(-x_*be).reshape(sh_),(-y_*be).reshape(sh_)
    L=LIM[side]
    def pen(x,l):return ((x-l[0])/l[1])**2*.5+(np.maximum(l[2]-x,0)/8)**2+(np.maximum(x-l[3],0)/8)**2
    th=TH[None,:,None,None];de=DE[None,None,:,None];ph=PH[None,None,None,:]
    for a in range(0,n,400):
        if w[a:a+400].max()<.02:continue
        i=np.arange(a,min(n,a+400))[:,None,None,None]*np.ones((1,nt,nd,np_),int);X,P,wr,t,el,mi,R2=cand(i,np.broadcast_to(th,i.shape),np.broadcast_to(de,i.shape),np.broadcast_to(ph,i.shape));tw,fx,sd=angles(R2,P@hr0);C[a:a+400]=(pen(tw,L[0])+pen(fx,L[1])+pen(sd,L[2])+(mi>0)*(mi/.8)**2+.25*(de/.38)**2+.45*(ph/1.05)**2)
    C*=np.maximum(w,.02)[:,None,None,None]
    k_=60./fps;dT=(np.abs((np.arange(nt)[:,None]-np.arange(nt)[None]+nt/2)%nt-nt/2)*STEP);cT=(dT/7.5)**2*.5/k_+(dT>30*k_)*50;cD=(np.degrees(DE[:,None]-DE[None])/11)**2*1.2/k_;cP=(np.degrees(PH[:,None]-PH[None])/20)**2*1.5/k_
    A=C[0].copy();bT=np.zeros((n,nt,nd,np_),'i2');bD=np.zeros_like(bT);bP=np.zeros_like(bT)
    for i in range(1,n):
        Q=A[None]+cT[:,:,None,None];bT[i]=Q.argmin(1);A1=Q.min(1);Q=A1[:,None]+cD[None,:,:,None];bD[i]=Q.argmin(2);A2=Q.min(2);Q=A2[:,:,None]+cP[None,None,:,:];bP[i]=Q.argmin(3);A=Q.min(3)+C[i]
        A-=A.min()
    s=np.zeros((n,3),int);s[-1]=np.unravel_index(A.argmin(),A.shape)
    for i in range(n-1,0,-1):t_,d_,p_=s[i];p2=bP[i][t_,d_,p_];d2=bD[i][t_,d_,p2];t2=bT[i][t_,d2,p2];s[i-1]=t2,d2,p2
    sg=2.6/k_;th=gf(np.unwrap(TH[s[:,0]]),sg,mode='nearest');de=gf(DE[s[:,1]],sg*1.3,mode='nearest');ph=gf(PH[s[:,2]],sg*1.6,mode='nearest');X,P,wr,t,el,mi,R2=cand(np.arange(n),th,de,ph);ang=angles(R2,P@hr0);return X,P,wr,t,el,mi,R2,ang,c0,c
