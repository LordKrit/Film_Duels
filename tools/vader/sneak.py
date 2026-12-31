# sneak.py ROLE: where the wrist would have to unwind half a turn in a frame or two, the blade goes round that direction. blade and hand planned together, the touches still meet
import sys,os;import comfort as CF,vset as V,numpy as np,armdp as AD;from comfort import nz,KU,SHR,L1,L2,g0,u0,w0,e0,hr0,b,I;from repair_l import local
import bridge as BR;from mfilm import *
w=int(sys.argv[1]);m='vader_kenobi';v=dict(np.load(f'/tmp/vs/v{w}.npz'));gl,ul=local(v);n=len(gl);cut=v['cut'];tb=v['tb'];C=v['Rc'];con=V.con(w)
D=np.load(f'/tmp/vs/M_raw_{w}.npz');sk=model(m)[0];bad,_=BR.flags(D['M'].astype(float),sk,'r',cut,tl=(118,90,72,78))
TH=np.radians(np.arange(0,360,15));PH=np.radians([-40,0,40.]);side0=e0-w0;side0=nz(side0-(side0@u0)*u0);F0=AD.fr(u0,side0);c0=g0+u0*-4.2;pole=nz(np.array([-.55,.10,-.60]));ax=nz(b[I('rhand')]-b[I('rradius')]);bk=nz(np.array([0,1.,0])-ax*ax[1]);Bf=AD.fr(ax,bk);e2=bk;e3=np.cross(ax,e2);L=AD.LIM['r']
RING=[(0,0)]+[(22,k*45) for k in range(8)]+[(45,k*40+20) for k in range(9)]+[(70,k*40) for k in range(9)];NK=len(RING)
off=np.array([[np.sin(np.radians(a))*np.cos(np.radians(t)),np.sin(np.radians(a))*np.sin(np.radians(t)),np.cos(np.radians(a))] for a,t in RING]);KD=np.degrees(np.arccos(np.clip(off@off.T,-1,1)));cK=(KD/25)**2*.55;cT=np.abs((np.arange(24)[:,None]-np.arange(24)[None]+12)%24-12)*15.;cT=(cT/15)**2*.30+(cT>62)*60;cP=(np.degrees(PH[:,None]-PH[None])/40)**2*.8;dev=np.array([(a/32)**2*.6 for a,_ in RING])
def pen(g,u,q0):   # g,u (n,k,3), q0 side direction (n,k,3)
    sh=g.shape[:2];q=q0[:,:,None]*np.cos(TH)[None,None,:,None]+np.cross(u,q0)[:,:,None]*np.sin(TH)[None,None,:,None];uu=np.broadcast_to(u[:,:,None],q.shape);X=np.stack([uu,q,np.cross(uu,q)],-1)@F0.T;wr=((g+u*(-4.2/KU))*KU)[:,:,None]+np.einsum('...ij,j->...i',X,w0-c0);e,t,mi,d,pl=AD.ikel(np.broadcast_to(SHR,wr.shape),wr,L1,L2,np.broadcast_to(pole,wr.shape));r=((e-SHR)*pl).sum(-1,keepdims=True);mid=e-pl*r;o=[]
    for ph in PH:
        p2=pl*np.cos(ph)+np.cross(d,pl)*np.sin(ph);el=mid+p2*r;f=nz(t-el);p1=nz(p2-(p2*f).sum(-1,keepdims=True)*f);R2=np.stack([f,p1,np.cross(f,p1)],-1)@Bf.T;h=(np.swapaxes(R2,-1,-2)@(X@hr0)).reshape(-1,3,3);Q=R.from_matrix(h).as_quat();tw=np.degrees(2*np.arctan2(Q[:,:3]@ax,Q[:,3]));tw=(tw+180)%360-180;vv=np.einsum('nji,j->ni',h,ax);x_,y_=vv@e2,vv@e3;rr=np.sqrt(x_*x_+y_*y_)+1e-6;be=np.degrees(np.arctan2(rr,vv@ax))/rr;pn=lambda x,l:((x-l[0])/l[1])**2*.4+(np.maximum(l[2]-x,0)/8)**2+(np.maximum(x-l[3],0)/8)**2
        o.append((pn(tw,L[0])+pn(-x_*be,L[1])+pn(-y_*be,L[2])).reshape(wr.shape[:-1])+np.maximum(mi-2,0)**2+.3*(ph/.7)**2)
    return np.stack(o,-1)
i=0;win=[]
B_=np.flatnonzero(bad)
for j in B_:
    if win and j-win[-1][1]<=6:win[-1][1]=j
    else:win.append([j,j])
g2=gl.copy();u2=ul.copy();T=set(tb.tolist());ch=0;K0=v['K_']
for a,e in win:
    a=max(0,a-9);e=min(n-1,e+9)
    c_=np.flatnonzero(cut[a+1:e+1])+a+1
    if len(c_):
        mid=(a+e)//2
        for q in c_:
            if q<=mid:a=max(a,q)
            else:e=min(e,q-1)
    if e-a<4:continue
    r=np.arange(a,e+1);U=u2[r];tr=AD.transport(U);ot=np.cross(U,tr);cand=off[None,:,0:1]*tr[:,None]+off[None,:,1:2]*ot[:,None]+off[None,:,2:3]*U[:,None];piv=np.zeros(len(r))
    for k,j in enumerate(r):
        q=[t for t in (j-1,j,j+1) if t in T]
        if q:
            t=min(q,key=lambda t:abs(t-j));s=float(np.clip((con[t]-v['g'][t])@v['u'][t],.12,.85)) if t in con else .45;piv[k]=s*(1. if t==j else .6)
    G=g2[r][:,None]+U[:,None]*piv[:,None,None]-cand*piv[:,None,None]
    # side direction of each candidate: the nominal one carried over by the shortest turn
    q0=np.zeros(cand.shape)
    for k in range(NK):
        x=np.cross(U,cand[:,k]);cc=(U*cand[:,k]).sum(1);p=tr+np.cross(x,tr)+np.cross(x,np.cross(x,tr))/(1+cc)[:,None];q0[:,k]=nz(p-(p*cand[:,k]).sum(1,keepdims=True)*cand[:,k])
    c=pen(G,cand,q0)+dev[None,:,None,None]
    # never through his own head or chest
    for k in range(NK):
        ln=G[:,k,None]+cand[:,k,None]*np.linspace(.15,.81,8)[None,:,None];hd=np.linalg.norm(ln-np.array([0,-.02,.24]),axis=2).min(1);c[:,k]+=((np.maximum(.17-hd,0)/.04)**2)[:,None,None]
        body=np.sqrt(ln[...,0]**2*.55+ln[...,1]**2)+(ln[...,2]>.12)*9;c[:,k]+=((np.maximum(.15-body.min(1),0)/.04)**2)[:,None,None]
        if k:c[[0,-1],k]+=1e3
    A=c[0];bk_=[]
    for t in range(1,len(r)):
        Q=A[None]+cK[:,:,None,None];b1=Q.argmin(1);A1=Q.min(1);Q=A1[:,None]+cT[None,:,:,None];b2=Q.argmin(2);A2=Q.min(2);Q=A2[:,:,None]+cP[None,None];b3=Q.argmin(3);A=Q.min(3)+c[t];bk_.append((b1,b2,b3))
    s=np.unravel_index(A.argmin(),A.shape);S=[s]
    for b1,b2,b3 in bk_[::-1]:k,t,p=s;p2=b3[k,t,p];t2=b2[k,t,p2];k2=b1[k,t2,p2];s=(k2,t2,p2);S.append(s)
    S=np.array(S[::-1]);o=off[S[:,0]];o=nz(gf(o,.9,axis=0,mode='nearest'));o[0]=o[-1]=[0,0,1];un=nz(o[:,0:1]*tr+o[:,1:2]*ot+o[:,2:3]*U);gn=g2[r]+U*piv[:,None]-un*piv[:,None];u2[r]=un;g2[r]=gn;ch+=(S[:,0]>0).any()
print('role',w,'windows',len(win),'changed',ch,'blade turned deg 90/99/max',np.percentile(np.degrees(np.arccos(np.clip((u2*ul).sum(1),-1,1)))[np.abs(u2-ul).sum(1)>1e-6],[50,90,100]).round())
v['g']=v['sm']+np.einsum('nij,nj->ni',C,g2);v['u']=np.einsum('nij,nj->ni',C,u2);np.savez(f'/tmp/vs/v{w}.npz',**v)
