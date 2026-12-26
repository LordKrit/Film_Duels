# fit3.py OUT TAKE from to contacts [staff] [it]  : both men, blades and camera out of one film picture after the other, with weight:
# the bodies may only move as the ground under their feet allows. 60 samples a second; writes /tmp/vp/OUT_fit.npz + .json for rt12.py
import sys,os,json;sys.path.insert(0,'/tmp/fg');os.chdir('/tmp/fg');import jax,jax.numpy as jnp,numpy as np
from scipy.ndimage import gaussian_filter1d as gf,median_filter
from scipy.spatial.transform import Rotation as Q
OUT,TK=sys.argv[1:3];a0,b0=int(sys.argv[3]),int(sys.argv[4]);CONf=[float(x) for x in sys.argv[5].split(',') if x];STF=int(sys.argv[6]) if len(sys.argv)>6 else 0;MUL=float(sys.argv[7]) if len(sys.argv)>7 else 1.
H=json.load(open('/tmp/yp/meta.json')).get(OUT,{}) if os.path.exists('/tmp/yp/meta.json') else {}
z=np.load(f'/tmp/yp/{TK}_obs.npz');s=slice(a0,b0+1);K=z['K'][s];W3=z['W3'][s];B=z['B'][s].astype(float);cam=z['cam'][s].copy();cam[0]=0;tor=z['tor'][s];N=len(K);FPS=24. if TK[0]=='f' else 25.;F0=H.get('f',2100. if TK[0]=='a' else 2300.)
T=int(round((N-1)/FPS*60))+1;ti=np.arange(N)*60/FPS;i0=np.minimum(ti.astype(int),T-2);fr=(ti-i0);I0=jnp.array(i0);FR=jnp.array(fr,jnp.float32)
at=lambda x:x[I0]*(1-FR.reshape((-1,)+(1,)*(x.ndim-1)))+x[I0+1]*FR.reshape((-1,)+(1,)*(x.ndim-1))
nz=lambda v:v/jnp.sqrt((v*v).sum(-1,keepdims=True)+1e-9);nzn=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def six(r):
    x=nz(r[...,:3]);y=r[...,3:];y=nz(y-(x*y).sum(-1,keepdims=True)*x);return jnp.stack([x,y,jnp.cross(x,y)],-1)
L0=np.array([5.9,3.6,18.9,10.9,8.75,14.7,14.5,6.2])/36.5*H.get('size',1.04);C0=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
def joints(p):
    Rp=six(p['Rp']);Rc=six(p['Rc']);L=L0*jnp.exp(p['len']+p['sz'][:,None])[None];h=p['root'];sp=nz(Rp[...,2]*.45+Rc[...,2]*.55);sm=h+sp*L[...,2:3]
    lh=h+Rp[...,0]*L[...,1:2];rh=h-Rp[...,0]*L[...,1:2];ls=sm+Rc[...,0]*L[...,0:1]+p['clav'][...,0,:];rs=sm-Rc[...,0]*L[...,0:1]+p['clav'][...,1,:];d=nz(p['d']);X=lambda j,k,l:j+d[...,k,:]*L[...,l:l+1]
    le,re=X(ls,0,3),X(rs,1,3);lw,rw=X(le,2,4),X(re,3,4);lk,rk=X(lh,4,5),X(rh,5,5);la,ra=X(lk,6,6),X(rk,7,6);lt,rt=X(la,8,7),X(ra,9,7);hd=sm+nz(p['hd'])*.27
    return dict(J=jnp.stack([ls,rs,le,re,lw,rw,lh,rh,lk,rk,la,ra,lt,rt],-2),g=rw+p['grip'],u=nz(p['u']),sm=sm,Rp=Rp,Rc=Rc,hd=hd)
def camR(c):
    y,x,r=c[:,0],c[:,1],c[:,2];cy,sy,cx,sx,cr,sr=jnp.cos(y),jnp.sin(y),jnp.cos(x),jnp.sin(x),jnp.cos(r),jnp.sin(r);o=0*y;e=1+o;M=lambda *a:jnp.stack([jnp.stack(a[k:k+3],-1) for k in(0,3,6)],-2)
    return M(cy,-sy,o,sy,cy,o,o,o,e)@M(e,o,o,o,cx,-sx,o,sx,cx)@C0@M(cr,-sr,o,sr,cr,o,o,o,e)
def proj(p,X):
    v=jnp.einsum('nji,nwkj->nwki',camR(p['cam']),X-jnp.concatenate([p['cpos'],p['ch']*jnp.ones((N,1))],1)[:,None,None]);d=jnp.maximum(v[...,2],.4);f=(F0*jnp.exp(p['cam'][:,3]))[:,None,None];return jnp.stack([960+f*v[...,0]/d,540+f*v[...,1]/d],-1)
CO=[5,6,7,8,9,10,11,12,13,14,15,16];O=K[:,:,CO,:2];V=np.clip((K[:,:,CO,2]-.15)/.6,0,1)
for w,x,y,js in H.get('drop',[]):V[max(0,x-a0):y-a0+1,w][:,js]=0       # joints that the tracker got wrong
hv=np.clip((K[:,:,[3,4],2]).max(-1)-.3,0,.5)*2;HO_=np.where(K[:,:,[3],2]*K[:,:,[4],2]>.1,(K[:,:,3,:2]+K[:,:,4,:2])/2,np.where(K[:,:,[3],2]>K[:,:,[4],2],K[:,:,3,:2],K[:,:,4,:2]))
MI=[11,12,13,14,15,16,23,24,25,26,27,28,31,32];BN=[(0,2),(1,3),(2,4),(3,5),(6,8),(7,9),(8,10),(9,11),(10,12),(11,13),(1,0),(7,6)];Wj=W3[:,:,MI];sn=(np.abs(W3).sum((-1,-2))>0).astype(float);DW=nzn(np.stack([Wj[:,:,y]-Wj[:,:,x] for x,y in BN],2))
Z_=np.exp(np.cumsum(cam[:,3]));fN=F0*Z_;ray=nzn(np.stack([(K[:,:,[11,12],0].mean(2)-960)/fN[:,None],(K[:,:,[11,12],1].mean(2)-540)/fN[:,None],np.ones((N,2))],-1));Rr=np.array([[Q.align_vectors([ray[i,w]],[[0,0,1]])[0].as_matrix() for w in(0,1)] for i in range(N)]);DC=np.einsum('nwij,nwkj->nwki',Rr,DW)
# start
p={};cy=np.cumsum(cam[:,0]/fN);cx=-np.cumsum(cam[:,1]/fN)*0;c_=np.stack([cy,-.03+cx,-np.cumsum(cam[:,2])*0,np.cumsum(cam[:,3])],1)
# picture moves right = camera turns left
fill=lambda x,ok:np.stack([np.interp(np.arange(N),np.where(ok)[0],x[ok].reshape(ok.sum(),-1)[:,q]) for q in range(int(np.prod(x.shape[1:])))],1).reshape(x.shape)
c_[:,0]=cy;p['cam']=c_;p['cpos']=np.zeros((N,2));TR=H.get('truck',0);p['tk']=np.array(H.get('tk',.85));DM=float(np.median(fN*.5*1.04/np.median(tor,1)));trk=np.cumsum(-cam[:,0]/fN)*DM
if TR:p['cam'][:,0]=0;p['cpos'][:,0]=trk*H.get('tk',.85);c_=p['cam']
p['ch']=np.array(H.get('ch',1.4));R0=np.array(camR(jnp.array(c_)));ok=[sn[:,w]>0 for w in(0,1)]
hip=K[:,:,[11,12],:2].mean(2);dep=fN[:,None]*.50*H.get('size',1.04)/tor;h=np.stack([(hip[...,0]-960)/fN[:,None]*dep,(hip[...,1]-540)/fN[:,None]*dep,dep],-1);root=np.einsum('nij,nwj->nwi',R0,h)+np.array([0,0,float(p['ch'])])+np.c_[p['cpos'],np.zeros(N)][:,None]
D3=np.einsum('nij,nwkj->nwki',R0,DC)
for w in(0,1):root[:,w]=fill(root[:,w],ok[w]);D3[:,w]=fill(D3[:,w],ok[w]);root[:,w]=gf(root[:,w],2.5,axis=0)
root[...,2]=np.clip(root[...,2],.45,1.05)
for w,x,y,v in H.get('front',[]):root[max(0,x-a0):y-a0+1,w,1]-=v
up=nzn(np.einsum('nij,nwj->nwi',R0,np.einsum('nwij,nwj->nwi',Rr,Wj[:,:,[0,1]].mean(2)-Wj[:,:,[6,7]].mean(2)))+[0,0,.8])
def fr6(x,z):y=nzn(np.cross(z,x));x=np.cross(y,z);return np.concatenate([nzn(x),y],-1)
two=np.clip((.55*tor-np.linalg.norm(K[:,:,9,:2]-K[:,:,10,:2],axis=-1))/(.2*tor),0,1)*sn;two=gf(median_filter(two,(7,1)),1.5,axis=0)
for w,x,y,v in H.get('two',[]):two[max(0,x-a0):y-a0+1,w]=v
# blades
BS=B[...,:2].copy();BE=B[...,2:4].copy();BC=np.clip((B[...,4]-.25)/.6,0,1)
if STF:
    pr=None
    for i in range(N):
        if B[i,1,4]<=0:continue
        a_=B[i,1,5]
        if pr is not None and np.cos(a_-pr)<0:
            if B[i,1,8]>0:BS[i,1],BE[i,1]=B[i,1,6:8],B[i,1,8:10]
            else:e_=BE[i,1]-BS[i,1];BE[i,1]=BS[i,1]-e_*2.2;BS[i,1]=BS[i,1]-e_*1.2;BC[i,1]*=.6
            a_+=np.pi
        pr=a_
for w,x,y in H.get('nob',[]):BC[max(0,x-a0):y-a0+1,w]=0
for w,f_,x0,y0,x1,y1 in H.get('key',[]):
    if a0<=f_<=b0:BS[f_-a0,w]=x0,y0;BE[f_-a0,w]=x1,y1;BC[f_-a0,w]=3.
# interp keys: between two keys at most four pictures apart the blade is known too
for w in(0,1):
    kf=sorted([k for k in H.get('key',[]) if k[0]==w and a0<=k[1]<=b0],key=lambda k:k[1])
    for k0,k1 in zip(kf[:-1],kf[1:]):
        if 1<k1[1]-k0[1]<=4:
            a_=np.array(k0[2:],float);b_=np.array(k1[2:],float);va,vb=a_[2:]-a_[:2],b_[2:]-b_[:2];d_=(np.arctan2(vb[1],vb[0])-np.arctan2(va[1],va[0])+np.pi)%(2*np.pi)-np.pi
            for f_ in range(k0[1]+1,k1[1]):
                y=(f_-k0[1])/(k1[1]-k0[1]);c_0=a_[:2]*(1-y)+b_[:2]*y;an=np.arctan2(va[1],va[0])+d_*y;l_=np.linalg.norm(va)*(1-y)+np.linalg.norm(vb)*y;BS[f_-a0,w]=c_0;BE[f_-a0,w]=c_0+l_*np.array([np.cos(an),np.sin(an)]);BC[f_-a0,w]=.8
bu=BE-BS;bl=np.linalg.norm(bu,axis=-1)+1e-6;fq=np.clip(bl/(tor*1.75),0,.98);u2=np.concatenate([bu/bl[...,None]*fq[...,None],np.sqrt(1-fq**2)[...,None]],-1);U=[np.einsum('nij,nwj->nwi',R0,u2*[1,1,sg]) for sg in(1,-1)];arm=D3[:,:,3]+.3*D3[:,:,1];u=np.zeros((N,2,3))
for w in(0,1):
    ob=BC[:,w]>.1;ob[0]=ob[-1]=True;I_=np.where(ob)[0];U_=np.stack([U[0][:,w],U[1][:,w]],1)[I_];un=-(U_*arm[I_,w][:,None]).sum(-1)*.6;c=un[0];bk=[]
    for i in range(1,len(I_)):t=c[None]+3.*(1-U_[i]@U_[i-1].T);bk.append(t.argmin(1));c=t.min(1)+un[i]
    k=int(c.argmin());o=[k]
    for b in bk[::-1]:k=int(b[k]);o.append(k)
    o=np.array(o[::-1]);
    for w_,x,y,v in H.get('side',[]):
        if w_==w:o[(I_+a0>=x)&(I_+a0<=y)]=v
    v=U_[np.arange(len(I_)),o];u[:,w]=np.stack([np.interp(np.arange(N),I_,v[:,q]) for q in range(3)],1)
KY=np.zeros((N,2))
for w in(0,1):
    kf=[k[1]-a0 for k in H.get('key',[]) if k[0]==w and a0<=k[1]<=b0]
    for f_ in kf:KY[f_,w]=1
    for x_,y_ in zip(sorted(kf)[:-1],sorted(kf)[1:]):
        if y_-x_<=4:KY[x_:y_,w]=1
KY=np.maximum(KY,H.get('len',0.)*np.minimum(BC,1));KY=jnp.array(KY,jnp.float32)
up60=lambda x:np.stack([np.interp(np.arange(T),ti,x.reshape(N,-1)[:,q]) for q in range(int(np.prod(x.shape[1:])))],1).reshape((T,)+x.shape[1:])
p.update(root=up60(root),Rp=up60(fr6(D3[:,:,11],nzn(up*.5+[0,0,.5]))),Rc=up60(fr6(D3[:,:,10],up)),d=up60(D3[:,:,:10]),clav=np.zeros((T,2,2,3)),grip=up60(D3[:,:,3])*.08,len=np.zeros((2,8)),sz=np.log(np.array(H.get('sz',[1.,1.]))),bl=np.array(1.0 if TK[0]=='f' else .92),u=up60(u),hd=up60(up))
p['d'][:,:,8:,2]*=.3
p={k:jnp.array(v,jnp.float32) for k,v in p.items()};hub=lambda r,k:k*k*(jnp.sqrt(1+(r/k)**2)-1)
Oj,Vj,HOj,hvj,tr,DCj,snj,BSj,BEj,BCj,camj=[jnp.array(np.nan_to_num(x),jnp.float32) for x in(O,V,HO_,hv,tor,DC,sn,BS,BE,BC,cam)];tw2=jnp.array(gf(up60(two),3,axis=0),jnp.float32)
CI=np.array([int(round((c-a0)*60/FPS)) for c in CONf],int);CI=CI[(CI>=0)&(CI<T)]
GND=np.zeros((T,2))
if H.get('ground'):GND[:]=1
for w,x,y in H.get('air',[]):GND[int((x-a0)*60/FPS):int((y-a0)*60/FPS)+1,w]=0
GNDj=jnp.array(GND,jnp.float32)
hm=np.ones(T-2)
for c in CI:
    for q,v in((-3,.5),(-2,.25),(-1,.1),(0,.5),(1,1.),(2,1.)):
        if 0<=c+q<T-2:hm[c+q]=v
hm=jnp.array(hm,jnp.float32)[:,None,None]
LO=H.get('lo',.12)
def seg(p1,u1,p2,u2,l):
    w0=p1-p2;b=(u1*u2).sum(-1);d=(u1*w0).sum(-1);e=(u2*w0).sum(-1);D=jnp.maximum(1-b*b,1e-3);s=jnp.clip((b*e-d)/D,LO,l);t=jnp.clip(e+b*s,LO,l);s=jnp.clip(b*t-d,LO,l);return p1+u1*s[...,None]-p2-u2*t[...,None]
def prior():
    from forge import prior as P;return P()
mu,V_,iv=[jnp.array(x,jnp.float32) for x in prior()];acc=lambda x:x[2:]-2*x[1:-1]+x[:-2];jrk=lambda x:x[3:]-3*x[2:-1]+3*x[1:-2]-x[:-3];HO=jnp.array([.10,.38 if STF else .10])[None,:,None]
def mass(q,p):
    J=q['J'];h=p['root'];sm=q['sm'];Z=q['Rc'][...,2];m_=lambda a,b,f:J[:,:,a]*(1-f)+J[:,:,b]*f
    return .355*(h*.55+sm*.45)+.142*(sm+Z*.02)+.081*q['hd']+.10*(m_(6,8,.433)+m_(7,9,.433))+.0465*(m_(8,10,.433)+m_(9,11,.433))+.0145*(J[:,:,12]*.4+J[:,:,10]*.6+J[:,:,13]*.4+J[:,:,11]*.6)+.028*(m_(0,2,.436)+m_(1,3,.436))+.016*(m_(2,4,.43)+m_(3,5,.43))+.006*(J[:,:,4]+J[:,:,5])+.012*(q['g']+q['u']*.05)
GA=.088
def loss(p,k,PL):
    q=joints(p);J=q['J'];E={};n=T/60.;uv=proj(p,at(J));r=jnp.sqrt(((uv[:,:,:12]-Oj)**2).sum(-1)+1e-4)/tr[...,None];wj=jnp.array([1.4,1.4,1.1,1.1,1.3,1.3,1.4,1.4,1.2,1.2,1.5,1.5]);E['2d']=(Vj*wj*hub(r,.07)).sum()/N*2600
    hu=proj(p,at(q['hd'])[:,:,None])[:,:,0];E['hd']=(hvj*hub(jnp.sqrt(((hu-HOj)**2).sum(-1)+1e-4)/tr,.10)).sum()/N*500+((1-(nz(p['hd'])*q['Rc'][...,2]).sum(-1))).sum()/n*.12
    d_=nz(p['d']);D=jnp.concatenate([d_,q['Rc'][...,0][:,:,None],q['Rp'][...,0][:,:,None]],2);wd=jnp.einsum('nij,nwkj->nwki',camR(p['cam']),DCj);wb=jnp.array([1,1,1,1,1,1,1,1,.3,.3,1.6,1.2]);E['3d']=(wb*(1-(at(D)*wd).sum(-1))*snj[...,None]).sum()/N*k['w3']
    g=q['g'];u=q['u'];l=p['bl'];G=at(g);U=nz(at(u));st=proj(p,jnp.stack([G+U*HO,G+U*(HO+l)],2));ab=st[:,:,1]-st[:,:,0];ln=jnp.linalg.norm(ab+1e-6,axis=-1);nn=jnp.stack([-ab[...,1],ab[...,0]],-1)/(ln[...,None]+8.);off=lambda x:((x-st[:,:,0])*nn).sum(-1)/tr
    ob=BEj-BSj;ol=jnp.linalg.norm(ob+1e-6,axis=-1);cs=(ob*ab).sum(-1)/((ol+8)*(ln+8));E['bl']=(BCj*(hub(off(BSj),.08)+1.5*hub(off(BEj),.08)+.02*(1-cs))).sum()/N*1500
    al=((BEj-st[:,:,0])*ab).sum(-1)/(ln+8);dl=(al-ln)/tr;E['tip']=(BCj*(hub(jnp.maximum(dl,0),.1)*1.5+(.35+1.5*KY)*hub(jnp.minimum(dl,0),.08))).sum()/N*600
    lw=J[:,:,4];E['hand']=((jnp.linalg.norm(p['grip'],axis=-1)-.075)**2).sum()*900/n+(1-(nz(p['grip'])*d_[:,:,3]).sum(-1)).sum()*.25/n+(tw2*((lw+d_[:,:,2]*.06-(g-u*jnp.array([.10,.27 if STF else .10])[None,:,None]))**2).sum(-1)).sum()*200/n+(p['clav']**2).sum()*17/n+(jnp.maximum(-.55-(u*d_[:,:,3]).sum(-1),0)**2).sum()*40/n
    a=lambda v,R:jnp.einsum('nwji,nwkj->nwki',R,v).reshape(T,2,-1);Rc,Rp=q['Rc'],q['Rp'];X=jnp.concatenate([a(d_[:,:,:4],Rc),a(d_[:,:,4:8],Rp)*.5,a((g-q['sm'])[:,:,None],Rc)*1.5,a(u[:,:,None],Rc)*.5,jnp.einsum('nwji,nwjk->nwik',Rp,Rc)[:,:,:,:2].reshape(T,2,-1)*1.5],-1)-mu;Y=X@V_.T;E['pri']=((Y**2)*iv).sum()/n*.0016*k['pr']
    pel=p['root'];E['sm']=((acc(J)**2).sum()*2.0e3+(acc(pel)**2).sum()*6e3+(acc(Rc)**2).sum()*300+(acc(Rp)**2).sum()*600+(jrk(pel)**2).sum()*4e3+(hm*acc(g)**2).sum()*2.0e3+(hm*acc(g+u)**2).sum()*2.2e2+(acc(p['clav'])**2).sum()*2.4e3+(acc(q['hd'])**2).sum()*1.5e3)/n*k['s']
    kn=lambda t,s_:((s_-(s_*t).sum(-1,keepdims=True)*t)*(-Rp[...,:,1])).sum(-1);E['bend']=(jnp.maximum(.03+kn(d_[:,:,4],d_[:,:,6]),0)**2+jnp.maximum(.03+kn(d_[:,:,5],d_[:,:,7]),0)**2).sum()*70/n
    E['twist']=(jnp.maximum(.60-(Rp[...,0]*Rc[...,0]).sum(-1),0)**2).sum()*60/n+(jnp.maximum(.55-(Rp[...,2]*Rc[...,2]).sum(-1),0)**2).sum()*60/n+(jnp.maximum(pel[...,2]-.98,0)**2).sum()*2000/n
    A=J[:,:,10:12];Tt=J[:,:,12:14];E['flo']=((jnp.maximum(GA-A[...,2],0)**2).sum()+(jnp.maximum(.02-Tt[...,2],0)**2).sum())*3000/n
    c=p['cam'];dc=c[1:]-c[:-1];f_=F0*jnp.exp(c[1:,3]);dq=p['cpos'][1:]-p['cpos'][:-1];yw=(dc[:,0]*f_-camj[1:,0]*(0. if TR else 1.));E['cam']=((yw**2+(dc[:,1]*f_+camj[1:,1]*0)**2*.1).sum()*.004+(dc[:,2]**2).sum()*3e4+((dc[:,3]-camj[1:,3])**2).sum()*2e4)*10/N*k['wc']+(c[:,2]**2).sum()*60/N+((dq[:,0]-(p['tk']*jnp.array(np.diff(trk),jnp.float32) if TR else 0.))**2+dq[:,1]**2).sum()/N*8e4+(acc(p['cpos'])**2).sum()/N*2e3+(p['ch']-H.get('ch',1.4))**2*3+(p['tk']-H.get('tk',.85))**2*2.
    dy_=(pel[:,0,1]-pel[:,1,1]);E['dy']=(jnp.maximum(jnp.abs(dy_)-H.get('dy',0.),0)**2).sum()/n*H.get('wdy',60.)+(acc(dy_)**2).sum()*0.
    dh=jnp.sqrt(((pel[:,0,:2]-pel[:,1,:2])**2).sum(-1)+1e-6);E['apart']=(jnp.maximum(.52-dh,0)**2).sum()/n*900
    E['len']=(p['len']**2).sum()*40+((p['sz']-p['sz'].mean())**2).sum()*H.get('wsz',8.)+(p['sz'].mean()**2)*H.get('wm',40.)+(p['bl']-1.)**2*20
    E['gnd']=(hub(jnp.maximum(jnp.minimum(A[...,0,2],A[...,1,2])-GA-.015,0),.03)*GNDj).sum()/n*900
    if len(CI):
        e=seg(g[CI,0],u[CI,0],g[CI,1],u[CI,1],1.0);dd=(e**2).sum(-1)
        if STF:e2=seg(g[CI,0],u[CI,0],g[CI,1]-u[CI,1]*0,-u[CI,1],1.2);dd=jnp.minimum(dd,(e2**2).sum(-1))
        E['con']=hub(jnp.sqrt(dd+1e-8),.12).sum()*6000/n*k['c']
    if PL is None:
        ft=jnp.concatenate([A,Tt],2);v=jnp.linalg.norm(ft[1:,...,:2]-ft[:-1,...,:2]+1e-6,axis=-1)*60;lo=jax.nn.sigmoid((.16-jax.lax.stop_gradient(ft[1:,...,2]))/.03);E['foot']=(lo*.35**2*v**2/(v**2+.35**2)).sum()/n*k['wf']+(hub(jnp.maximum(jnp.minimum(A[...,0,2],A[...,1,2])-GA-.01,0),.03)).sum()/n*300
    else:
        onA,XA,SA,SB,gr,fl=PL;E['foot']=(onA[...,None]*(A-XA)**2).sum()*3000/n+(onA*(Tt[...,2]-.03)**2).sum()*1500/n
        cm=mass(q,p);Ac=(cm[6:]-2*cm[3:-3]+cm[:-6])/(3/60.)**2;gz=jnp.maximum(9.81+Ac[...,2],3.4);zp=cm[3:-3,:,:2]-(cm[3:-3,:,2:3]/gz[...,None])*Ac[...,:2];d=SB-SA;v=zp[:,:,None]-SA;t=jnp.clip((v*d).sum(-1)/((d*d).sum(-1)+1e-6),0,1);Dz=jnp.sqrt(((v-d*t[...,None])**2).sum(-1)+1e-6).min(-1);o_=jnp.maximum(Dz-.055,0)
        E['zmp']=(gr*hub(o_,.12)).sum()*650/n*k['p'];E['fly']=(fl*(((Ac/9.81+jnp.array([0,0,1.]))**2).sum(-1))).sum()*4/n*k['p'];E['gz']=(gr*(jnp.maximum(3.4-9.81-Ac[...,2],0)**2+.3*jnp.maximum(Ac[...,2]-13.,0)**2)).sum()*.02/n*k['p']
    return sum(E.values()),E
def run(p,k,it,lr,PL=None):
    it=int(it*MUL);m=jax.tree_util.tree_map(jnp.zeros_like,p);v=m;kk={a:jnp.float32(b) for a,b in k.items()};sc=dict(tk=.1,sz=.2,cam=.3,cpos=.6,ch=.4,root=1.,Rp=1.,Rc=1.,d=1.,clav=.2,grip=.25,len=.25,bl=.2,u=1.2,hd=.8)
    def st(c,i):
        p,m,v=c;(l,E),g=jax.value_and_grad(loss,has_aux=True)(p,kk,PL);g=jax.tree_util.tree_map(jnp.nan_to_num,g);m=jax.tree_util.tree_map(lambda a,b:.9*a+.1*b,m,g);v=jax.tree_util.tree_map(lambda a,b:.99*a+.01*b*b,v,g);t=i+1.;r=lr*.5*(1+jnp.cos(jnp.pi*i/it))+lr*.02
        return ({q:p[q]-r*sc[q]*(m[q]/(1-.9**t))/(jnp.sqrt(v[q]/(1-.99**t))+1e-8) for q in p},m,v),l
    (p,_,_),ls=jax.lax.scan(st,(p,m,v),jnp.arange(it,dtype=jnp.float32));l,E=loss(p,kk,PL);print({a:round(float(b),1) for a,b in E.items()},'%.0f -> %.0f'%(ls[0],l),flush=True);return p
def plants(p):
    '''where and when a foot stands: slow and low. one place for each stand'''
    q=joints(p);J=np.array(q['J']);on=np.zeros((T,2,2));XA=J[:,:,10:12].copy();S=[]
    for w in(0,1):
        for f in(0,1):
            a=gf(J[:,w,10+f],1.5,axis=0);t=gf(J[:,w,12+f],1.5,axis=0);v=np.linalg.norm(np.gradient(a[:,:2]*.5+t[:,:2]*.5,axis=0),axis=1)*60;o=(v<H.get('v',.85))&(a[:,2]<GA+.075);i=0
            for w_,f_,x,y,s_ in H.get('stand',[]):
                if w_==w and f_==f:o[int((x-a0)*60/FPS):int((y-a0)*60/FPS)+1]=bool(s_)
            while i<T:
                if not o[i]:i+=1;continue
                j=i
                while j+1<T and o[j+1]:j+=1
                k=i
                while k<=j:      # cut a stand that wandered
                    e=k
                    while e<j and np.linalg.norm(a[e+1,:2]-np.median(a[k:e+2,:2],0))<.13:e+=1
                    if e-k>=5:on[k:e+1,w,f]=1;c=np.median(a[k:e+1],0);c[2]=GA;XA[k:e+1,w,f]=c;S.append((w,f,k,e))
                    k=e+1
                i=j+1
    # standing area, known from the plants
    td=np.array(nz(p['d'])[:,:,8:10,:2]);td=nzn(td);so=np.stack([XA[...,:2]-td*.05,XA[...,:2]+td*.15],3).reshape(T,2,4,2);oo=np.repeat(on>0,2,axis=2);sf=np.where(oo[...,None],so,np.take_along_axis(so,oo.argmax(-1)[...,None,None],2));prs=[(x,y) for x in range(4) for y in range(x,4)];SA=np.stack([sf[:,:,x] for x,y in prs],2)[3:-3];SB=np.stack([sf[:,:,y] for x,y in prs],2)[3:-3];any_=on.any(-1);gr=any_[3:-3].astype(float)
    az=J[:,:,10:12,2].min(-1);fl=((~any_)&(az>GA+.09))[3:-3].astype(float);print('stands',len(S),'on the ground %.2f'%any_.mean(),'both %.2f'%on.all(-1).mean(),'in the air %.3f'%fl.mean());return [jnp.array(x,jnp.float32) for x in(on,XA,SA,SB,gr,fl)],S,on
p=run(p,dict(w3=22.,s=.04,wf=60.,wc=1.,pr=1.,c=.1),500,.02);p=run(p,dict(w3=10.,s=.10,wf=160.,wc=1.,pr=.8,c=1.),1100,.013)
def flips(p):
    '''from one camera a blade can point towards it or away from it. where two blades that touch are far apart, the other side is tried'''
    q=joints(p);g=np.array(q['g']);u=np.array(q['u']).copy();fw=np.array(camR(p['cam']))[:,:,2];F=np.stack([np.interp(np.arange(T),ti,fw[:,k]) for k in range(3)],1);n=0
    mir=lambda v,i:v-2*F[i]*(v@F[i]);D=lambda c,a,b:min(np.linalg.norm(np.array(seg(jnp.array(g[c,0]),jnp.array(a),jnp.array(g[c,1]),jnp.array(b),1.05))),np.linalg.norm(np.array(seg(jnp.array(g[c,0]),jnp.array(a),jnp.array(g[c,1]),jnp.array(-b),1.2))) if STF else 9)
    for c in CI:
        A=[u[c,0],u[c,1]];d0=D(c,*A)
        if d0<.12:continue
        o=[(D(c,*(mir(A[w],c) if (m_>>w)&1 else A[w] for w in(0,1))),m_) for m_ in(1,2,3)];d1,m_=min(o)
        if d1>d0*.6:continue
        n+=1
        for w in(0,1):
            if (m_>>w)&1:
                dp=(u[:,w]*F).sum(1);sg=np.sign(dp[c]);i=c
                while i>0 and c-i<16 and dp[i]*sg>.1:i-=1
                j=c
                while j<T-1 and j-c<16 and dp[j]*sg>.1:j+=1
                for k in range(i,j+1):u[k,w]=mir(u[k,w],k)
    p=dict(p);p['u']=jnp.array(u,jnp.float32);print('blades turned to the other side at',n,'touches');return p
p=flips(p);p=run(p,dict(w3=8.,s=.10,wf=160.,wc=1.,pr=.8,c=1.),500,.012)
PL,S,on=plants(p);p=run(p,dict(w3=5.,s=.14,wf=0,wc=.6,pr=.6,c=1.,p=.4),1000,.011,PL);PL,S,on=plants(p);p=run(p,dict(w3=3.,s=.16,wf=0,wc=.6,pr=.5,c=1.,p=1.),1800,.008,PL)
q={k:np.array(v) for k,v in joints(p).items()};uv=np.array(proj(p,at(jnp.array(q['J']))));r=np.linalg.norm(uv[:,:,:12]-O,axis=-1)/tor[...,None]
L=L0*np.exp(np.array(p['len'])+np.array(p['sz'])[:,None]);cmt=(L[:,2])*100
for w in(0,1):m=V[:,w]>.5;print('man',w,'tk %.2f'%float(p['tk']) if w==0 else '','picture error cm: median %.1f, 90 %% %.1f, 95 %% %.1f'%tuple(np.percentile((r[:,w]*cmt[w])[m],[50,90,95])),'by joint',[round(float(np.median(r[:,w,j][V[:,w,j]>.5])*cmt[w]),1) if (V[:,w,j]>.5).sum()>3 else None for j in range(12)],'size %.2f'%np.exp(float(p['sz'][w])),'len',np.exp(np.array(p['len'])[w]).round(2))
if len(CI):e=np.array(seg(q['g'][CI,0],q['u'][CI,0],q['g'][CI,1],q['u'][CI,1],1.0));print('gap at touches cm',(np.linalg.norm(e,axis=1)*100).round(1))
st=np.array(proj(p,jnp.stack([at(jnp.array(q['g']))+nz(at(jnp.array(q['u'])))*HO,at(jnp.array(q['g']))+nz(at(jnp.array(q['u'])))*(HO+p['bl'])],2)))
# the order for rt12: left/right swap of nothing, heights as rt.py wants them, steps between the stands
steps=[]
for w in(0,1):
    for f in(0,1):
        s_=sorted((x[2],x[3]) for x in S if x[0]==w and x[1]==f)
        for (a,b),(c,d) in zip(s_[:-1],s_[1:]):
            if c-b>4:steps.append([w,f,float(b),float(c)])
P_={k:np.array(v) for k,v in p.items()};SC=.80/float((L[:,5]+L[:,6]).mean());print('world scaled by %.2f'%SC)     # the actors as tall as our figures
for k in('J','g','sm'):q[k]=q[k]*SC
for k in('root','grip','clav','cpos','ch'):P_[k]=P_[k]*SC
L=L*SC;q.pop('hd');base_=np.array([.185,.105,.50,.285,.255,.42,.41,.17]);tw=np.array(tw2)
np.savez(f'/tmp/vp/{OUT}_fit.npz',a0=0,two=tw,BC=np.ones((T,2)),p_len=np.log(L/base_),p_bl=1.,p_cpos=np.zeros((T,2)),CI=CI,**q,**{'p_'+k:v for k,v in P_.items() if k not in('len','bl','cpos','sz','tk')})
np.savez(f'/tmp/yp/{OUT}_cam.npz',cam=P_['cam'],cpos=P_['cpos'],ch=P_['ch'],F0=F0,uv=uv,st=st,a0=a0,b0=b0,O=O,V=V,ti=ti,on=on,err=r*cmt[None,:,None],BC=BC,BS=BS,BE=BE)
ED=[]
for c in CI:
    b_=(9,1,1);x_=np.linspace(.05,1.15,40)[:,None]
    for e0 in(1,):
        for e1 in((1,-1) if STF else (1,)):
            d_=np.linalg.norm((q['g'][c,0]+q['u'][c,0]*e0*x_)[:,None]-(q['g'][c,1]+q['u'][c,1]*e1*x_)[None],axis=-1).min()+(.01 if e1<0 else 0)
            if d_<b_[0]:b_=(d_,e0,e1)
    ED+=[[int(c),0,float(b_[1])],[int(c),1,float(b_[2])]]
json.dump(dict(form=None,ends=ED,staff=STF,lock={a+b:.06 for a in '01' for b in 'lr'},contact=[[int(c),1] for c in CI],beats=[dict(kind='Z',line=None,att=0,t0=0,t1=T-1,how=None)],steps=steps,take=TK,a0=a0,b0=b0,fps=FPS),open(f'/tmp/vp/{OUT}.json','w'))
