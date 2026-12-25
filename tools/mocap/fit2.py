import jax,jax.numpy as jnp,numpy as np,sys,json
from scipy.ndimage import gaussian_filter1d as gf,median_filter
from scipy.spatial.transform import Rotation as Q
OUT=sys.argv[1];T,a0,b0=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]);STF=int(sys.argv[5]);import os,re;os.chdir('/tmp/moc/t');meta=dict(contact=[[int(x),1] for x in (sys.argv[6].split(',') if len(sys.argv)>6 and sys.argv[6] else [])]);HO=np.array([.10,.40 if STF else .10])
z=np.load(T+'.npz');a=int(z['a']);s=slice(a0-a,b0-a+1);P=z['P'][s];W=z['W'][s];B=np.fromfile(T+'.bl','f4').reshape(-1,2,10)[s].astype(float);Rb=np.load(T+'_R.npy')[s];N=len(P);f=1500.
inc=Q.from_matrix(Rb[1:]@np.swapaxes(Rb[:-1],1,2)).as_rotvec()       # x pitch, y yaw between frames
# world: x right, y forward, z up (metres). camera to world: right, down, forward
C0=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
def six(r):
    x=r[...,:3];x=x/jnp.linalg.norm(x,axis=-1,keepdims=True);y=r[...,3:];y=y-(x*y).sum(-1,keepdims=True)*x;y=y/jnp.linalg.norm(y,axis=-1,keepdims=True);return jnp.stack([x,y,jnp.cross(x,y)],-1)
nz=lambda v:v/jnp.sqrt((v*v).sum(-1,keepdims=True)+1e-9)
def cam(p):
    y,x,r=p['cam'][:,0],p['cam'][:,1],p['cam'][:,2];cy,sy,cx,sx,cr,sr=jnp.cos(y),jnp.sin(y),jnp.cos(x),jnp.sin(x),jnp.cos(r),jnp.sin(r);o=0*y;e=1+o
    Rz=jnp.stack([jnp.stack([cy,-sy,o],-1),jnp.stack([sy,cy,o],-1),jnp.stack([o,o,e],-1)],-2)
    Rx=jnp.stack([jnp.stack([e,o,o],-1),jnp.stack([o,cx,-sx],-1),jnp.stack([o,sx,cx],-1)],-2);Rr=jnp.stack([jnp.stack([cr,-sr,o],-1),jnp.stack([sr,cr,o],-1),jnp.stack([o,o,e],-1)],-2)
    return Rz@Rx@C0@Rr         # camera axes in the world
def proj(p,X):
    R=cam(p);c=jnp.concatenate([p['cpos'],jnp.full((N,1),1.)*p['ch']],1);v=jnp.einsum('nji,nwkj->nwki',R,X-c[:,None,None]);d=jnp.maximum(v[...,2],.3);return jnp.stack([960+f*v[...,0]/d,540+f*v[...,1]/d],-1)
# lengths: shoulder half, hip half, spine, upper arm, forearm, thigh, shin, foot
L0=np.array([.185,.105,.50,.285,.255,.42,.41,.17])
def joints(p):
    Rp=six(p['Rp']);Rc=six(p['Rc']);L=L0*jnp.exp(p['len'])[None]          # x = his left, y = his back... z up
    h=p['root'];sp=nz(Rp[...,2]*.45+Rc[...,2]*.55);sm=h+sp*L[...,2:3]
    lh=h+Rp[...,0]*L[...,1:2];rh=h-Rp[...,0]*L[...,1:2];ls=sm+Rc[...,0]*L[...,0:1]+p['clav'][...,0,:];rs=sm-Rc[...,0]*L[...,0:1]+p['clav'][...,1,:]
    d=nz(p['d']);le=ls+d[...,0,:]*L[...,3:4];re=rs+d[...,1,:]*L[...,3:4];lw=le+d[...,2,:]*L[...,4:5];rw=re+d[...,3,:]*L[...,4:5]
    lk=lh+d[...,4,:]*L[...,5:6];rk=rh+d[...,5,:]*L[...,5:6];la=lk+d[...,6,:]*L[...,6:7];ra=rk+d[...,7,:]*L[...,6:7];lt=la+d[...,8,:]*L[...,7:8];rt=ra+d[...,9,:]*L[...,7:8]
    g=rw+p['grip'];u=nz(p['u']);return dict(J=jnp.stack([ls,rs,le,re,lw,rw,lh,rh,lk,rk,la,ra,lt,rt],-2),g=g,u=u,sm=sm,Rp=Rp,Rc=Rc,L=L)
IDX=[11,12,13,14,15,16,23,24,25,26,27,28,31,32]
O=P[:,:,IDX,:2];V=np.clip(P[:,:,IDX,3],0,1)*np.clip(P[:,:,IDX,4],0,1);tor=np.linalg.norm(P[:,:,[11,12],:2].mean(2)-P[:,:,[23,24],:2].mean(2),axis=-1);tor=np.maximum(gf(median_filter(tor,(9,1)),4,axis=0),110)
BAD=np.ones((N,2))
for w,x,y in meta.get('bad',[]):BAD[max(0,x-a0):max(0,y-a0+1),w]=0
V=V*BAD[...,None]
sm_=np.linalg.norm(P[:,0,[11,12,23,24],:2]-P[:,1,[11,12,23,24],:2],axis=-1).mean(-1)<.22*tor.mean(1);V[sm_]=0;print('on one spot',sm_.sum())
BONE=[(0,2),(1,3),(2,4),(3,5),(6,8),(7,9),(8,10),(9,11),(10,12),(11,13),(1,0),(7,6)]
Wj=W[:,:,IDX];DW=np.stack([Wj[:,:,y]-Wj[:,:,x] for x,y in BONE],2);DW/=np.linalg.norm(DW,axis=-1,keepdims=True)+1e-9
# turn them by the ray to the man
ray=np.stack([(P[:,:,[23,24],0].mean(2)-960)/f,(P[:,:,[23,24],1].mean(2)-540)/f,np.ones((N,2))],-1);ray/=np.linalg.norm(ray,axis=-1,keepdims=True)
Rr=np.zeros((N,2,3,3))
for i in range(N):
    for w in(0,1):Rr[i,w]=Q.align_vectors([ray[i,w]],[[0,0,1]])[0].as_matrix()
DC=np.einsum('nwij,nwkj->nwki',Rr,DW)
# blades: seen start, tip, confidence;  hand keys replace the tracker
BS=B[...,:2].copy();BE=B[...,2:4].copy()
if STF:      # the same end of the staff all the time
    pr=None
    for i in range(N):
        if B[i,1,4]<=0:continue
        a_=B[i,1,5]
        if pr is not None and np.cos(a_-pr)<0:
            if B[i,1,8]>0:BS[i,1],BE[i,1]=B[i,1,6:8],B[i,1,8:10]
            else:e_=BE[i,1]-BS[i,1];BE[i,1]=BS[i,1]-e_*2.2;BS[i,1]=BS[i,1]-e_*1.2
            a_+=np.pi
        pr=a_
BC=np.clip((B[...,4]-.25)/.6,0,1)
for w,x,y in meta.get('nob',[]):BC[max(0,x-a0):max(0,y-a0+1),w]=0
for w,fr,x0,y0,x1,y1 in meta.get('key',[]):
    if a0<=fr<=b0:
        i=fr-a0;BS[i,w]=x0,y0;BE[i,w]=x1,y1;BC[i,w]=3.
two=np.clip((.62*tor-np.linalg.norm(P[:,:,15,:2]-P[:,:,16,:2],axis=-1))/(.2*tor),0,1);two=gf(median_filter(two,(9,1)),2,axis=0)
hdw=Wj[:,1,4]-Wj[:,1,5];sfj=jnp.array(gf((np.linalg.norm(hdw,axis=-1)<.72).astype(float),2));
for w,x,y,v in meta.get('two',[]):two[max(0,x-a0):max(0,y-a0+1),w]=v
CON=[(c[0]-a0,c[1]) for c in meta['contact'] if a0<=c[0]<=b0];CI=np.array([c[0] for c in CON]);CWt=np.array([c[1] for c in CON],float)
# start
pitch0=0.;cy=np.r_[0,np.cumsum(inc[:,1])]*-1;cx=np.zeros(N)-.05
if meta.get('cam'):   # camera from hand: list of (frame, yaw deg, pitch deg)
    k=np.array(meta['cam'],float);cy=np.radians(np.interp(np.arange(a0,b0+1),k[:,0],k[:,1]))
p=dict(cam=np.stack([cy,cx,0*cy],1),cpos=np.zeros((N,2)),ch=np.array(1.45))
R0=np.array(cam({k:jnp.array(v) for k,v in p.items()}));toW=lambda v:np.einsum('nij,nw...j->nw...i',R0,v)
hip=P[:,:,[23,24],:2].mean(2);dep=f*.5/tor*np.clip(1,.8,1.2);h=np.stack([(hip[...,0]-960)/f*dep,(hip[...,1]-540)/f*dep,dep],-1);root=toW(h)+np.array([0,0,1.45]);root[...,2]=np.clip(root[...,2],.45,1.1)
D3=toW(DC);xc=D3[:,:,10];xp=D3[:,:,11];upv=toW(np.einsum('nwij,nwj->nwi',Rr,Wj[:,:,[0,1]].mean(2)-Wj[:,:,[6,7]].mean(2)));upv/=np.linalg.norm(upv,axis=-1,keepdims=True)
def fr6(x,z):y=np.cross(z,x);y/=np.linalg.norm(y,axis=-1,keepdims=True);x=np.cross(y,z);return np.concatenate([x/np.linalg.norm(x,axis=-1,keepdims=True),y],-1)
p.update(root=root,Rp=fr6(xp,upv*.5+[0,0,.5]),Rc=fr6(xc,upv),d=D3[:,:,:10].copy(),clav=np.zeros((N,2,2,3)),grip=D3[:,:,3]*.08,len=np.zeros((2,8)),bl=np.array(.86))
bu=BE-BS;bl2=np.linalg.norm(bu,axis=-1)+1e-6;frac=np.clip(bl2/(tor*1.72),0,.98);u=np.concatenate([bu/bl2[...,None]*frac[...,None],np.sqrt(1-frac**2)[...,None]*1.],-1);fwd=D3[:,:,3];uw=toW(np.concatenate([u[...,:2],u[...,2:]],-1));uw2=toW(np.concatenate([u[...,:2],-u[...,2:]],-1))
# which side: the one nearer to the forearm's own depth direction + continuity
# (the solver keeps both signs open: two runs per blade frame decided by a short path search)
arm=D3[:,:,3]+.3*D3[:,:,1]
sg=np.zeros((N,2),int)
for w in(0,1):
    U_=np.stack([uw[:,w],uw2[:,w]],1);un=-(U_*arm[:,w][:,None]).sum(-1)*.6
    c=un[0];bk=[]
    for i in range(1,N):
        t=c[None]+3.*(1-U_[i]@U_[i-1].T);bk.append(t.argmin(1));c=t.min(1)+un[i]
    k=int(c.argmin());sg[N-1,w]=k
    for i in range(N-2,-1,-1):k=bk[i][k];sg[i,w]=k
for w,x,y,v in meta.get('side',[]):sg[max(0,x-a0):max(0,y-a0+1),w]=v
p['u']=np.where(sg[...,None]==0,uw,uw2)
if STF:
    hw=np.einsum('nij,nj->ni',R0,np.einsum('nij,nj->ni',Rr[:,1],Wj[:,1,4]-Wj[:,1,5]));hw/=np.linalg.norm(hw,axis=-1,keepdims=True)+1e-6;a_=np.stack([uw[:,1],uw2[:,1]],1);k_=np.abs((a_*hw[:,None]).sum(-1)).argmax(1);p['u'][:,1]=a_[np.arange(N),k_]
p['u']=gf(p['u'],1.5,axis=0)
p={k:jnp.array(v,dtype=jnp.float32) for k,v in p.items()}
hub=lambda r,k:k*k*(jnp.sqrt(1+(r/k)**2)-1)
V=jnp.array(V);O=jnp.array(O);tr=jnp.array(tor);DCj=jnp.array(DC);BSj,BEj,BCj=map(jnp.array,(BS,BE,BC));incj=jnp.array(inc);twoj=jnp.array(two)
def seg(p1,u1,p2,u2,l):
    w0=p1-p2;b=(u1*u2).sum(-1);d=(u1*w0).sum(-1);e=(u2*w0).sum(-1);D=jnp.maximum(1-b*b,1e-3);s=jnp.clip((b*e-d)/D,.05,l);t=jnp.clip(e+b*s,.05,l);s=jnp.clip(b*t-d,.05,l);return p1+u1*s[...,None]-p2-u2*t[...,None]
HOj=jnp.array(HO)[None,:,None]
def loss(p,k):
    q=joints(p);J=q['J'];R=cam(p);uv=proj(p,J);r=jnp.linalg.norm(uv-O+1e-6,axis=-1)/tr[...,None];wj=jnp.array([1.4,1.4,1,1,1.2,1.2,1.4,1.4,1,1,1.3,1.3,.7,.7])
    E={};E['2d']=(V*wj*hub(r,.08)).sum()/N*900
    D=jnp.concatenate([nz(p['d']),-q['Rc'][...,0][:,:,None],-q['Rp'][...,0][:,:,None]],2);D=D.at[:,:,10].set(q['Rc'][...,0]).at[:,:,11].set(q['Rp'][...,0]);wd=jnp.einsum('nij,nwkj->nwki',R,DCj);wb=jnp.array([1,1,1,1,1,1,1,1,.4,.4,1.5,1.])
    E['3d']=(wb*(1-(D*wd).sum(-1))*(V.mean(-1)[...,None])).sum()/N*k['w3']
    g=q['g'];u=q['u'];l=p['bl'];st=proj(p,jnp.stack([g+u*HOj,g+u*(HOj+l)],2));ab=st[:,:,1]-st[:,:,0];ln=jnp.linalg.norm(ab+1e-6,axis=-1);n=jnp.stack([-ab[...,1],ab[...,0]],-1)/(ln[...,None]+8.)
    off=lambda x:((x-st[:,:,0])*n).sum(-1)/tr
    ob=BEj-BSj;ol=jnp.linalg.norm(ob+1e-6,axis=-1);cosd=(ob*ab).sum(-1)/((ol+8)*(ln+8));E['bl']=(BCj*(hub(off(BSj),.1)+1.5*hub(off(BEj),.1)+.02*(1-cosd))).sum()/N*900
    alo=((BEj-st[:,:,0])*ab).sum(-1)/(ln+8);dl=(alo-ln)/tr;E['tip']=(BCj*(hub(jnp.maximum(dl,0),.1)*1.5+.35*hub(jnp.minimum(dl,0),.08))).sum()/N*600
    lw=J[:,:,4];E['hand']=(hub(jnp.linalg.norm(p['grip'],axis=-1)-.085,.03)).sum()/N*3000+((1-(nz(p['grip'])*nz(p['d'])[:,:,3]).sum(-1))).sum()/N*2.+(twoj*hub(jnp.linalg.norm(lw+nz(p['d'])[:,:,2]*.07-(g-u*.10)+1e-6,axis=-1)*jnp.array([1.,0. if STF else 1.]),.05)).sum()/N*900
    if STF:
        hl=lw[:,1]+nz(p['d'])[:,1,2]*.07-g[:,1];tt=(hl*u[:,1]).sum(-1);E['staff']=(sfj*hub(jnp.linalg.norm(hl-u[:,1]*tt[:,None]+1e-6,axis=-1),.05)).sum()/N*2500
    acc=lambda x:x[2:]-2*x[1:-1]+x[:-2]
    E['sm']=((acc(J)**2).sum()*2.5e4+(acc(g)**2).sum()*2e4+(acc(g+u*l)**2).sum()*2.2e3+(acc(q['Rc'])**2).sum()*1500+(acc(q['Rp'])**2).sum()*1500)/N*k['ws']
    A=J[:,:,10:12];Tt=J[:,:,12:14];low=jnp.minimum(A[...,2],Tt[...,2]+.05);ft=jnp.concatenate([A,Tt],2);vel=jnp.linalg.norm(ft[1:,...,:2]-ft[:-1,...,:2]+1e-6,axis=-1);E['foot']=(k['gm']**2*vel**2/(vel**2+k['gm']**2)).sum()/N*k['wf']
    E['flo']=(jnp.maximum(.085-A[...,2],0)**2+jnp.maximum(.02-Tt[...,2],0)**2).sum()/N*8000+(hub(jnp.maximum(low.min(-1)-.09,0),.03)).sum()/N*2500+(hub(A[...,2]-.09,.02)+hub(Tt[...,2]-.03,.02)).sum()/N*60
    c=p['cam'];E['cam']=(((c[1:,0]-c[:-1,0]+incj[:,1])**2+(c[1:,1]-c[:-1,1])**2).sum()*1.2e4*k['wc']+((c[:,1]+.05)**2).sum()*60+(c[:,2]**2).sum()*300+(acc(c)**2).sum()*4e4+((p['cpos'][1:]-p['cpos'][:-1])**2).sum()*4e3+(acc(p['cpos'])**2).sum()*3e4)/N*10+(p['ch']-1.45)**2*2
    E['len']=(p['len']**2).sum()*12+(p['clav']**2).sum()/N*500+(acc(p['clav'])**2).sum()/N*5e4+(p['bl']-.86)**2*30
    E['up']=(jnp.maximum(.9-(q['Rp'][...,2]*q['Rc'][...,2]).sum(-1),0)).sum()/N*8+jnp.maximum(.75-(q['Rp'][...,0]*q['Rc'][...,0]).sum(-1),0).sum()/N*20
    # elbows and knees bend one way
    d=nz(p['d']);kn=lambda t,s_:((s_-(s_*t).sum(-1,keepdims=True)*t)*q['Rp'][...,1]).sum(-1);E['bend']=(jnp.maximum(-kn(d[:,:,4],d[:,:,6]),0)**2+jnp.maximum(-kn(d[:,:,5],d[:,:,7]),0)**2).sum()/N*60
    if len(CI):
        e=seg(g[CI,0]+u[CI,0]*.1,u[CI,0],g[CI,1]+u[CI,1]*HO[1],u[CI,1],l);dd=jnp.linalg.norm(e+1e-6,axis=-1)
        if STF:dd=jnp.minimum(dd,jnp.linalg.norm(seg(g[CI,0]+u[CI,0]*.1,u[CI,0],g[CI,1]-u[CI,1]*HO[1],-u[CI,1],l)+1e-6,axis=-1))
        E['con']=(jnp.array(CWt)*hub(dd,.05)).sum()*k['wk']/len(CI)
    return sum(E.values()),E
import functools
def run(p,k,it,lr):
    m=jax.tree_util.tree_map(jnp.zeros_like,p);v=jax.tree_util.tree_map(jnp.zeros_like,p);kk={a:jnp.float32(b) for a,b in k.items()}
    sc=dict(cam=.3,cpos=1.,ch=.5,root=1.,Rp=1.,Rc=1.,d=1.,clav=.3,grip=.3,len=.3,bl=.3,u=1.)
    def st(c,i):
        p,m,v=c;(l,E),g=jax.value_and_grad(loss,has_aux=True)(p,kk);g=jax.tree_util.tree_map(lambda x:jnp.nan_to_num(x),g);m=jax.tree_util.tree_map(lambda a,b:.9*a+.1*b,m,g);v=jax.tree_util.tree_map(lambda a,b:.995*a+.005*b*b,v,g);t=i+1.;r=lr*.5*(1+jnp.cos(jnp.pi*i/it))+lr*.02
        p={q:p[q]-r*sc[q]*(m[q]/(1-.9**t))/(jnp.sqrt(v[q]/(1-.995**t))+1e-7) for q in p};return (p,m,v),l
    (p,_,_),ls=jax.lax.scan(st,(p,m,v),jnp.arange(it,dtype=jnp.float32));l,E=loss(p,kk);print(k,'loss',float(ls[0]),'->',float(l),{a:round(float(b),2) for a,b in E.items()},flush=True);return p
p=run(p,dict(w3=30,ws=.05,wf=100,gm=.05,wc=1,wk=0),500,.02)
p=run(p,dict(w3=12,ws=.3,wf=2500,gm=.03,wc=1,wk=8000),1500,.015)
p=run(p,dict(w3=6,ws=.6,wf=9000,gm=.012,wc=.3,wk=30000),2500,.008)
q=joints(p);uv=proj(p,q['J']);r=np.linalg.norm(np.array(uv-O),axis=-1)/tor[...,None]
print('2d err / torso',[np.percentile(r[:,w][np.array(V[:,w])>.5],[50,90,99]).round(3) for w in(0,1)],'len',np.exp(np.array(p['len'])).round(2).tolist(),'blade',float(p['bl']),'cam h',float(p['ch']))
A=np.array(q['J'][:,:,10:12]);print('dist between',np.linalg.norm(np.array(p['root'][:,0]-p['root'][:,1])[:,:2],axis=1)[::20].round(2))

st=np.array(proj(p,jnp.stack([q['g']+q['u']*.1,q['g']+q['u']*(.1+p['bl'])],2)))
np.savez(OUT+'_fit.npz',CI=CI,STF=STF,a0=a0,uv=np.array(uv),st=st,two=two,BC=BC,**{k:np.array(v) for k,v in q.items()},**{'p_'+k:np.array(v) for k,v in p.items()})
