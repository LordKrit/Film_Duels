# touchfit.py: his own way to arrive at every shared touch point: same point, blade angle and chest turn that his arm can do. one answer per role, line and part (canonical)
import comfort as CF,vset as V,numpy as np,pickle,collections
from comfort import pen_all,chest,nz,KU
def cone(u,amax=60,na=(12,24,36,48,60),m=10):
    a=np.array([0,0,1.]) if abs(u[2])<.8 else np.array([1.,0,0]);e=nz(np.cross(u,a));f=np.cross(u,e);o=[u]
    for d in na:
        if d<=amax:
            for k in range(m):t=2*np.pi*(k+.5*(d//12%2))/m;o.append(np.cos(np.radians(d))*u+np.sin(np.radians(d))*(np.cos(t)*e+np.sin(t)*f))
    return np.array(o)
def pens(G,U):
    return np.concatenate([np.stack(pen_all(G[i:i+1500],U[i:i+1500]),1) for i in range(0,len(G),1500)])
def fit(verbose=1,ROLE=None):
    V.RAW=True
    con=V.con(ROLE);OUT={}
    for w in(ROLE,):
        S=V.setup(w);E=S['E'];loc=lambda v:np.einsum('nij,nj->ni',E,v);gl=loc(S['g']-S['sm'])/KU;ul=loc(S['u']);o=1-w;ou=loc(V.BW[w][0][f'STRIKES_{o}_u'].astype(float));os_=loc((V.BW[w][0][f'STRIKES_{o}_pelvis'].astype(float)-S['sm']))/KU
        types=collections.defaultdict(list)
        for a in V.frames(('strike','press','stepl','stepr','sidel','sider','riposte','answer')):types['P' if a[0]=='press' else 'S',a[1],a[4]==w].append(a[6])
        for ty,T in sorted(types.items()):
            T=np.array(T);X=np.array([E[t]@(con[t]-S['sm'][t]/KU) if t in con else np.full(3,np.nan) for t in T]);s0=np.nanmedian(np.einsum('ni,ni->n',X-gl[T],ul[T]));off=np.nanmedian(np.linalg.norm(X-gl[T]-ul[T]*np.einsum('ni,ni->n',X-gl[T],ul[T])[:,None],axis=1))
            g=np.median(gl[T],0);u=nz(np.median(ul[T],0));s0=float(np.clip(s0,.15,.9));XP=g+u*s0;U=cone(u);ss=np.arange(.28,.78,.07);yb=float(np.median(S['y'][T]));ou_=nz(np.median(ou[T],0));body=np.median(os_[T],0)
            # a few occurrences that span how near he stands
            CF.FINE=False;x_=gl[T];pick=[int(np.argmin(np.linalg.norm(x_-g,axis=1)))]
            while len(pick)<min(6,len(T)):
                d=np.min([np.linalg.norm(x_-x_[k],axis=1) for k in pick],0);k=int(d.argmax())
                if d[k]<.03:break
                pick.append(k)
            XS=np.array([gl[T[k]]+ul[T[k]]*s0 for k in pick]);big=(not ty[2]) and ty[1] in(7,6,4);U=cone(u,72 if big else 40,(12,24,36,48,60,72) if big else (10,20,30,40),8);ss=np.array([.22,.32,.42,.52,.62,.72] if big else [.30,.40,.50,.60,.70]);ys=np.arange(-46 if big else -20,61,13);R_=[(uu,s,y) for uu in U for s in ss for y in ys];uu=np.array([r[0] for r in R_]);s=np.array([r[1] for r in R_]);y=np.array([r[2] for r in R_]);PN=[]
            for XP in XS:
                Gc,Uc=zip(*[chest(XP-a*b_,a,c_,9. if ty[1:] and ty[2 if len(ty)>2 else 1]==True else 5.) for a,b_,c_ in R_]);PN.append(pens(np.array(Gc),np.array(Uc)))
            PN=np.array(PN);p=PN[0];pw=PN[:,:,0]+(PN[:,:,4]>2)*3;c=pw.mean(0)+.6*pw.max(0);g1=XS[0]-uu*s[:,None];ang=np.degrees(np.arccos(np.clip(uu@u,-1,1)));c=c+(ang/30)**2*.5+((y-np.clip(yb,0,55))/40)**2*.4+((s-np.clip(s0,.3,.7))/.25)**2*.2+(np.maximum(.47-np.linalg.norm(g1-np.c_[np.sin(np.radians(y))*.16,-np.cos(np.radians(y))*.16,0*y],axis=1),0)/.08)**2*.8
            cr=np.degrees(np.arcsin(np.clip(np.linalg.norm(np.cross(uu,ou_),axis=1),0,1)));c+=(np.maximum(38-cr,0)/8)**2*2;gm=XS.min(0)[0]-uu[:,0]*s;c+=(np.maximum(.17-gm,0)/.05)**2
            if ty[0]=='P':
                a=np.radians(y);lft=np.c_[-np.sin(a)*.16,np.cos(a)*.16,0*a];d=np.linalg.norm(g1-uu*.19-lft,axis=1);c+=(np.maximum(d-.53,0)/.03)**2
            j=c.argmin();i0=np.flatnonzero(ang<.5);b0=i0[np.argmin(abs(s[i0]-s0)*10+abs(y[i0]-yb)/10)];p=np.c_[pw.max(0),PN[0][:,1:]]
            OUT[(w,)+ty]=dict(u=uu[j],s=float(s[j]),s0=s0,yaw=float(y[j]),u0=u,pen=float(p[j,0]));
            if verbose:print(w,ty,len(T),'off %.1fcm'%(off*100),'s %.2f'%s0,'pen %.1f -> %.1f'%(p[b0,0],p[j,0]),'turned %d deg'%ang[j],'s',s[j].round(2),'yaw %d -> %d'%(yb,y[j]),'cross %d'%cr[j],'tw %d fx %d sd %d'%tuple(p[j,1:4]))
    pickle.dump(OUT,open(f'/tmp/vs/touch{ROLE}.pkl','wb'));return OUT
if __name__=='__main__':
    import sys
    fit(ROLE=int(sys.argv[1]))
