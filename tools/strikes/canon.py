# seven lines: the moment of touch for the man who strikes and the man who parries, on MD's own proportions
import jax,jax.numpy as jnp,numpy as np
from scipy.spatial.transform import Rotation as Q
L=np.array([5.9,3.6,18.9,10.9,8.75,14.7,14.5,6.2])/36.5     # shoulder, hip, spine, upper arm, forearm, thigh, shin, foot (metres at 36.5 units)
BL=1.0
SRC={'1':('c1h',289,1),'2':('c1h',260,1),'3':('c1h',231,1),'5':('d1h',29,0),'6':('c1h',471,1),'7':('d1h',154,0),'8':('c1h',446,1)}
WIND={'1':(270,289),'2':(248,260),'3':(214,231),'5':(8,29),'6':(450,471),'7':(133,154),'8':(424,446)}
# designed, not taken from anywhere: 4 = high from the striker's right
NEW={'4':dict(base='5',g=[[.52,-.10,.10],[-.30,-.20,-.24]],u=[[.985,.06,.12],[-.12,-.22,.96]])}
ROOTZ={'1':.81,'2':.79,'3':.75,'4':.81,'5':.77,'6':.74,'7':.75,'8':.80}
KEYS=('root','Rp','Rc','d','clav','grip','u')
nzn=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
def six_np(r):
    x=nzn(r[...,:3]);y=r[...,3:]-(x*r[...,3:]).sum(-1,keepdims=True)*x;y=nzn(y);return np.stack([x,y,np.cross(x,y)],-1)
def load(T):
    z=np.load(f'/tmp/vp/{T}_fit.npz');return z,int(z['a0'])
def pairframe(z,i,att):
    """turn and move so that the striker stands at -, the other at + on the x axis, middle at 0"""
    h=z['J'][i][:,6:8].mean(1);a,b=h[att],h[1-att];m=(a+b)/2;v=(b-a)[:2];t=np.arctan2(v[1],v[0]);Rz=Q.from_euler('z',-t).as_matrix();return m,Rz
def take(z,i,att,m,Rz):
    o={}
    for k in KEYS:
        x=np.array(z['p_'+k][i],float)[[att,1-att]]
        if k=='root':x=x-np.array([m[0],m[1],0]);x=x@Rz.T
        elif k in('Rp','Rc'):x=np.concatenate([x[...,:3]@Rz.T,x[...,3:]@Rz.T],-1)
        else:x=x@Rz.T
        o[k]=x
    # to MD's leg length
    for w,a in enumerate((att,1-att)):
        l=np.exp(z['p_len'][a])*np.array([.185,.105,.50,.285,.255,.42,.41,.17]);o['root'][w,2]=(o['root'][w,2]-.088)*(L[5]+L[6])/(l[5]+l[6])+.123;o['grip'][w]*=1.
    return o
nz=lambda v:v/jnp.sqrt((v*v).sum(-1,keepdims=True)+1e-9)
def six(r):
    x=nz(r[...,:3]);y=r[...,3:];y=nz(y-(x*y).sum(-1,keepdims=True)*x);return jnp.stack([x,y,jnp.cross(x,y)],-1)
def joints(p):
    Rp=six(p['Rp']);Rc=six(p['Rc']);h=p['root'];sp=nz(Rp[...,2]*.45+Rc[...,2]*.55);sm=h+sp*L[2]
    lh=h+Rp[...,0]*L[1];rh=h-Rp[...,0]*L[1];ls=sm+Rc[...,0]*L[0]+p['clav'][...,0,:];rs=sm-Rc[...,0]*L[0]+p['clav'][...,1,:]
    d=nz(p['d']);le=ls+d[...,0,:]*L[3];re=rs+d[...,1,:]*L[3];lw=le+d[...,2,:]*L[4];rw=re+d[...,3,:]*L[4];lk=lh+d[...,4,:]*L[5];rk=rh+d[...,5,:]*L[5];la=lk+d[...,6,:]*L[6];ra=rk+d[...,7,:]*L[6];lt=la+d[...,8,:]*L[7];rt=ra+d[...,9,:]*L[7]
    return dict(J=jnp.stack([ls,rs,le,re,lw,rw,lh,rh,lk,rk,la,ra,lt,rt],-2),g=rw+p['grip'],u=nz(p['u']),sm=sm,Rp=Rp,Rc=Rc)
def seg(p1,u1,p2,u2,l=BL):
    w0=p1-p2;b=(u1*u2).sum(-1);d=(u1*w0).sum(-1);e=(u2*w0).sum(-1);D=jnp.maximum(1-b*b,1e-3);s=jnp.clip((b*e-d)/D,.12,l);t=jnp.clip(e+b*s,.12,l);s=jnp.clip(b*t-d,.12,l);return p1+u1*s[...,None]-p2-u2*t[...,None],s,t
hub=lambda r,k:k*k*(jnp.sqrt(1+(r/k)**2)-1)
if __name__=='__main__':
    C={};N=[]
    for n,(T,f,att) in SRC.items():
        z,a0=load(T);m,Rz=pairframe(z,f-a0,att);C[n]=take(z,f-a0,att,m,Rz);C[n]['two']=np.array(z['two'][f-a0][[att,1-att]])
    for n,x in NEW.items():C[n]={k:v.copy() for k,v in C[x['base']].items()};C[n]['u']=nzn(np.array(x['u']))
    names=sorted(C);p0={k:jnp.array(np.stack([C[n][k] for n in names]),jnp.float32) for k in KEYS};q0=joints(p0);J0=q0['J'];two=np.maximum(np.array([C[n]['two'] for n in names]),.0)
    gr=np.array(q0['g']-q0['sm']);
    for i,n in enumerate(names):
        if n in NEW:gr[i]=NEW[n]['g']
    gr=jnp.array(gr);rz=jnp.array([[ROOTZ[n],ROOTZ[n]+.02] for n in names]);M=len(names)
    # feet by design: a real lunge for the striker, a braced stance for the other. left foot, right foot
    LEADA={n:'R' for n in '12345678'};LEADD=dict(LEADA)   # right foot in front for both: quick strikes need no passing steps
    FT=np.zeros((M,2,2,2));TO=np.zeros((M,2,2))
    for i,n in enumerate(names):
        for k,side in enumerate('LR'):
            ld=LEADA[n]==side;FT[i,0,k]=(-.40 if ld else -1.04,.13 if side=='L' else -.13);TO[i,0,k]=(8 if ld else 58)*(1 if side=='L' else -1)
            ld=LEADD[n]==side;FT[i,1,k]=(.44 if ld else 1.00,-.14 if side=='L' else .14);TO[i,1,k]=180+(10 if ld else 60)*(1 if side=='L' else -1)
    FTj=jnp.array(FT);TV=jnp.array(np.stack([np.cos(np.radians(TO)),np.sin(np.radians(TO))],-1))
    DIST=.5*(1.42)      # every touch at the same distance, so that the men need not slide
    tgx=jnp.array([-DIST,DIST])
    def loss(p):
        q=joints(p);J=q['J'];E=0
        E+=sum(((nz(p[k])-nz(p0[k]))**2).sum()*w for k,w in(('u',2.5),))+((nz(p['d'])[...,:4,:]-nz(p0['d'])[...,:4,:])**2).sum()*1.2+((nz(p['d'])[...,4:,:]-nz(p0['d'])[...,4:,:])**2).sum()*.05+((q['Rp']-q0['Rp'])**2).sum()*2+((q['Rc']-q0['Rc'])**2).sum()*2
        E+=((q['g']-q['sm']-gr)**2).sum()*30+((p['root'][...,2]-rz)**2).sum()*220+((p['root'][...,0]-tgx)**2).sum()*300+(p['root'][...,1]**2).sum()*100
        E+=((J[...,10:12,:2]-FTj)**2).sum()*900+((nz(J[...,12:14,:]-J[...,10:12,:])[...,:2]-TV*.93)**2).sum()*8
        fw=q['Rp'][...,1]*-1;kn=lambda a,b:nz(p['d'])[...,a,:]-nz(p['d'])[...,b,:];E+=sum((jnp.maximum(.25-(kn(t_,s_)*(fw+.6*jnp.concatenate([TV[...,k,:],TV[...,k,:1]*0],-1))).sum(-1),0)**2).sum()*12 for t_,s_,k in((4,6,0),(5,7,1)))
        E+=((J[...,10:12,2]-.123)**2).sum()*900+((J[...,12:14,2]-.05)**2).sum()*400+(jnp.linalg.norm(p['grip'],axis=-1)-.075).__pow__(2).sum()*300+(p['clav']**2).sum()*60
        dv,s,t=seg(q['g'][:,0],q['u'][:,0],q['g'][:,1],q['u'][:,1]);E+=(dv**2).sum()*4000+((s-.62)**2).sum()*2.5+((t-.55)**2).sum()*2.5
        E+=(jnp.array(two)[...,None]*(J[...,4,:]+nz(p['d'])[...,2,:]*.06-(q['g']-q['u']*.10))**2).sum()*120
        return E
    vg=jax.jit(jax.value_and_grad(loss));p=p0;mm=jax.tree_util.tree_map(jnp.zeros_like,p);vv=mm
    for i in range(3000):
        l,g=vg(p);mm=jax.tree_util.tree_map(lambda a,b:.9*a+.1*b,mm,g);vv=jax.tree_util.tree_map(lambda a,b:.99*a+.01*b*b,vv,g);p=jax.tree_util.tree_map(lambda x,a,b:x-.004*a/(jnp.sqrt(b)+1e-7),p,mm,vv)
    q=joints(p);dv,s,t=seg(q['g'][:,0],q['u'][:,0],q['g'][:,1],q['u'][:,1])
    for i,n in enumerate(names):
        c=np.array(q['g'][i,0]+q['u'][i,0]*s[i]);print(n,'gap cm %.1f'%(float(jnp.linalg.norm(dv[i]))*100),'on blades %.2f %.2f'%(float(s[i]),float(t[i])),'touch side %.2f height %.2f'%(-c[1],c[2]),'feet',np.array(q['J'][i,:,10:12,:2]).round(2).tolist(),'two',two[i].round(1))
    np.savez('canon.npz',FT=FT,TO=TO,names=names,two=two,**{k:np.array(v) for k,v in p.items()})
