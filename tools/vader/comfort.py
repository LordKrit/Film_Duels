# comfort.py: how natural is a blade for his arm? smallest wrist penalty over all grips and elbow heights, for a hilt and blade seen from the chest
import os;os.environ.setdefault('ARMSTEP','10')
from mfilm import *;import armdp as AD
sk=model('vader_kenobi')[0];I=sk.i;b=sk.b;KU=36.5
L1=np.linalg.norm(b[I('rhumerus')]-b[I('rradius')]);L2=np.linalg.norm(b[I('rradius')]-b[I('rhand')])
tr_=sk.ref[sk.tb];g0=ap(tr_,sk.bp);u0=nz(tr_[:3,:3]@sk.bd);w0=ap(sk.ref[I('rhand')],b[I('rhand')]);e0=ap(sk.ref[I('rradius')],b[I('rradius')]);hr0=sk.ref[I('rhand')][:3,:3]
SHR=b[I('rhumerus')]-(b[I('rhumerus')]+b[I('lhumerus')])/2
print('shoulder',SHR.round(2),'arm',L1.round(2),L2.round(2))
FINE=True
def pen_all(gc,uc):
    '''gc: hilt from the middle of the shoulders, chest frame (left, back, up), metres; uc blade in that frame. returns penalty, twist, flex, side, miss (cm)'''
    n=len(gc);sh=np.tile(SHR,(n,1));g=gc*KU;u=nz(uc);side0=e0-w0;side0=nz(side0-(side0@u0)*u0);F0=AD.fr(u0,side0);c0=g0+u0*-4.2;c=g+u*-4.2;TH=np.radians(np.arange(0,360,10 if FINE else 15));DE=np.radians([-20,0,20.]) if FINE else np.radians([-12,12.]);PH=np.radians([-50,-25,0,25,50.]) if FINE else np.radians([-40,0,40.])
    a=np.where(abs(u[:,2:3])<.8,[[0,0,1.]],[[1.,0,0]]);tr=nz(a-(a*u).sum(1,keepdims=True)*u);pole=nz(np.array([-.55,.10,-.60]));ax=nz(b[I('rhand')]-b[I('rradius')]);bk=nz(np.array([0,1.,0])-ax*ax[1]);B=AD.fr(ax,bk);e2=bk;e3=np.cross(ax,e2)
    i=np.arange(n)[:,None,None,None]*np.ones((1,len(TH),len(DE),len(PH)),int);th=np.broadcast_to(TH[None,:,None,None],i.shape);de=np.broadcast_to(DE[None,None,:,None],i.shape);ph=np.broadcast_to(PH[None,None,None,:],i.shape)
    q=tr[i]*np.cos(th)[...,None]+np.cross(u[i],tr[i])*np.sin(th)[...,None];X=np.stack([u[i],q,np.cross(u[i],q)],-1)@F0.T;k=np.cross(u[i],q);P=AD.rod(k,de)@X;wr=c[i]+np.einsum('...ij,j->...i',P,w0-c0);e,t,mi,d,pl=AD.ikel(sh[i],wr,L1,L2,np.tile(pole,i.shape+(1,)))
    r=((e-sh[i])*pl).sum(-1,keepdims=True);el=e-pl*r+(pl*np.cos(ph)[...,None]+np.cross(d,pl)*np.sin(ph)[...,None])*r;pl2=pl*np.cos(ph)[...,None]+np.cross(d,pl)*np.sin(ph)[...,None];f=nz(t-el);p1=nz(pl2-(pl2*f).sum(-1,keepdims=True)*f);R2=np.stack([f,p1,np.cross(f,p1)],-1)@B.T
    H=np.swapaxes(R2,-1,-2)@(P@hr0);h=H.reshape(-1,3,3);Q=R.from_matrix(h).as_quat();tw=np.degrees(2*np.arctan2(Q[:,:3]@ax,Q[:,3]));tw=(tw+180)%360-180;v=np.einsum('nji,j->ni',h,ax);x_,y_=v@e2,v@e3;rr=np.sqrt(x_*x_+y_*y_)+1e-6;be=np.degrees(np.arctan2(rr,v@ax))/rr;fx,sd=-x_*be,-y_*be;L=AD.LIM['r'];pn=lambda x,l:((x-l[0])/l[1])**2*.5+(np.maximum(l[2]-x,0)/8)**2+(np.maximum(x-l[3],0)/8)**2
    c_=(pn(tw,L[0])+pn(fx,L[1])+pn(sd,L[2])).reshape(i.shape)+(mi>0)*(np.maximum(mi-2.2,0)/.8)**2+.25*(de/.38)**2+.45*(ph/1.05)**2;j=c_.reshape(n,-1).argmin(1);z=lambda x:x.reshape(n,-1)[np.arange(n),j];return z(c_),z(tw),z(fx),z(sd),z(mi)/.365
def chest(gl,ul,yaw,lean=3.):
    '''from the opponent frame (ahead, left, up) into the chest frame (left, back, up)'''
    y=np.radians(yaw);a=np.radians(lean);up=nz(np.array([np.sin(a),0,np.cos(a)]));f=np.array([np.cos(y),np.sin(y),0]);l=np.cross([0,0,1.],f);l=nz(l-(l@up)*up);C=np.stack([l,np.cross(up,l),up],-1);return gl@C,ul@C
YS=np.arange(-50,81,5)
def scan(gl,ul,lean=3.):
    G,U=zip(*[chest(np.array(gl,float),nz(np.array(ul,float)),y,lean) for y in YS]);return pen_all(np.array(G),np.array(U))
if __name__=='__main__':
    import vset as V
    for nm,W in(('one',V.W1),('two',V.W2)):
        for k,p in W.items():c=scan(p[0],p[1]);i=c[0].argmin();j=abs(YS-p[2]).argmin();print(nm,k,'film yaw',p[2],'pen %.1f'%c[0][j],'tw %d fx %d sd %d'%tuple(x[j] for x in c[1:4]),'| best yaw',YS[i],'%.1f'%c[0][i],'tw %d fx %d sd %d miss %.1f'%tuple(x[i] for x in c[1:5]))
    c=scan(*V.GUARD[:2]);print('guard',V.GUARD[2],c[0].round(1))
    for w in(0,1):
        S=V.setup(w);loc=lambda v:np.einsum('nij,nj->ni',S['E'],v);gl=loc(S['g']-S['sm'])/KU;ul=loc(S['u'])
        for a in V.frames(('strike',)):
            if a[2]==-1:
                t=a[6];c=scan(gl[t],ul[t]);i=c[0].argmin();j=abs(YS-S['y'][t]).argmin();print('role',w,'line',a[1],'strikes' if a[4]==w else 'parries','g',gl[t].round(2),'u',ul[t].round(2),'yaw %d pen %.1f'%(S['y'][t],c[0][j]),'tw %d fx %d sd %d miss %.1f'%tuple(x[j] for x in c[1:5]),'| best',YS[i],'%.1f'%c[0][i],'tw %d fx %d sd %d miss %.1f'%tuple(x[i] for x in c[1:5]))
