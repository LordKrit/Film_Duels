# base.py: the clips that are in the game now, back in the world of the strike table (units, 30 fps)
import sys,zipfile,struct,numpy as np;sys.path.insert(0,'/home/claude/v/fd/tools/w')
from jk import GLA,unc
Z='/mnt/user-data/uploads/MD_FilmDuels/zzz_zz_zz_zz_zz_film_duels.pk3';N=16435
F=dict(STRIKES=(342606,359041),MAKASHI=(375476,391911),DJEMSO=(408346,424781),SORESU=(441216,457651))
def table():
    t=zipfile.ZipFile(Z).read('ext_data/filmduel/strikes.fdl').decode('latin1').splitlines();return t
def path():
    P=np.array([[float(x) for x in l.split()[2:]] for l in table() if l.startswith('p ')]);return P
def load():
    d=zipfile.ZipFile(Z).read('models/players/_humanoid/_humanoid.gla');G=GLA(d);nb=G.nb;P=path();print('gla',G.n,nb,'path',P.shape);A=np.array([-20.079641,-3.504111,37.484693]);B=np.array([-20.143368,-4.489259,37.644138]);out={}
    need=['pelvis','thoracic','cervical','cranium','lfemurYZ','rfemurYZ','ltibia','rtibia','ltalus','rtalus','lhumerus','rhumerus','lradius','rradius','lhand','rhand','rhang_tag_bone','Motion'];I=[G.low[x.lower()] for x in need]
    for k,(a,b) in F.items():
        for w,f0 in((0,a),(1,b)):
            raw=np.frombuffer(d,'u1',nb*3*N,G.of+f0*nb*3).reshape(-1,3).astype(int);L=unc(G.pool[raw[:,0]|raw[:,1]<<8|raw[:,2]<<16]).reshape(N,nb,4,4).astype('f4');M=np.zeros_like(L)
            for j in G.ord:M[:,j]=L[:,j] if G.par[j]<0 else M[:,G.par[j]]@L[:,j]
            x,y,yaw=P[:,w*4],P[:,w*4+1],np.radians(P[:,w*4+2]);c,s=np.cos(yaw+np.pi/2),np.sin(yaw+np.pi/2);T=np.zeros((N,4,4));T[:,0,0]=c;T[:,0,1]=-s;T[:,1,0]=s;T[:,1,1]=c;T[:,2,2]=T[:,3,3]=1;T[:,0,3]=x;T[:,1,3]=y;T[:,2,3]=27.53
            W=np.einsum('nij,nbjk->nbik',T,M[:,I]);b_=G.base[I,:3,3];o={n:(W[:,i,:3,:3]@b_[i]+W[:,i,:3,3]).astype('f4') for i,n in enumerate(need)};h=W[:,need.index('rhang_tag_bone')];g=h[:,:3,:3]@A+h[:,:3,3];u=h[:,:3,:3]@(B-A);u/=np.linalg.norm(u,axis=1,keepdims=True);o['g']=g;o['u']=u;o['Rp']=W[:,0,:3,:3];o['Rc']=W[:,1,:3,:3];o['Rt']=W[:,[need.index('ltalus'),need.index('rtalus')],:3,:3];out[k,w]=o
    return out,P
if __name__=='__main__':
    O,P=load();np.savez_compressed('/tmp/vs/base.npz',P=P,**{f'{k}_{w}_{n}':v for (k,w),o in O.items() for n,v in o.items()})
    for (k,w),o in O.items():print(k,w,'hip z',o['pelvis'][:,2].mean().round(1),'ankle min',np.percentile(o['ltalus'][:,2],5).round(1),'jump',np.linalg.norm(np.diff(o['pelvis'],axis=0),axis=1).max().round(1))
    t=table()
    def d(a,b):
        r=a['g']-b['g'];A_=a['u'];B_=b['u'];w=np.cross(A_,B_);return abs((r*w).sum(1))/np.maximum(np.linalg.norm(w,axis=1),.05)
    C=np.array([[int(l.split()[1]),int(l.split()[2])]+[float(x) for x in l.split()[3:6]] for l in t if l.startswith('contact')]);f=C[:,0].astype(int)
    for a in F:
        for b in('STRIKES','SORESU'):print('gap at touch',a,b,np.percentile(d(O[a,0],O[b,1])[f],[50,90,99]).round(2))
    import collections;ex=collections.OrderedDict()
    for l in t:
        k=l.split()[0]
        if k!='p':ex.setdefault(k,[]).append(l)
    for k,v in ex.items():print(k,len(v),v[:2])
