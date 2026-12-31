# touchback.py ROLE [model]: after the safety net, bring the blade back onto its contact point at the touches it moved. shoulder and elbow do the reach, wrist the direction, eased in and out over a few frames
import sys;from mfilm import *;import bridge as BR,vset as V
w=int(sys.argv[1]);m=sys.argv[2] if len(sys.argv)>2 else 'vader_kenobi';sk=model(m)[0];v=np.load(f'/tmp/vs/v{w}.npz');f=np.load(f'/tmp/vs/M_{m}_{w}.npz');M=f['M'].astype(float);cut,tb=v['cut'],v['tb'];K=36.5;I=sk.i;n=len(M)
con=V.con(w)   # table units; compared through the planned blade
def T(j):return M[j,sk.tb]
def blade(j):t=T(j);return t[:3,:3]@sk.bp+t[:3,3],t[:3,:3]@sk.bd
kids=lambda x:[y for y in range(sk.nb) if y==x or anc(y,x)]
def anc(y,x):
    y=sk.G.par[y]
    while y>=0:
        if y==x:return True
        y=sk.G.par[y]
    return False
ARM=sorted(set(kids(I('rhumerus')))|set(sk.HR)|{I('rhumerus'),I('rhumerusX'),I('rradius'),I('rradiusX'),sk.tb});FORE=sorted(set(kids(I('rradius')))|set(sk.HR)|{I('rradius'),I('rradiusX'),sk.tb});HAND=sorted(set(sk.HR)|{I('rhand'),sk.tb}|set(kids(I('rhand'))))
def rot(j,bs,c,Rm):
    for b in bs:
        X=M[j,b];X[:3,3]=Rm@(X[:3,3]-c)+c;X[:3,:3]=Rm@X[:3,:3]
def jnt(j,b,x):return M[j,b][:3,:3]@x+M[j,b][:3,3]
def short(a,b):
    a=nz(a);b=nz(b);x=np.cross(a,b);s=np.linalg.norm(x);return R.from_rotvec(x/max(s,1e-9)*np.arctan2(s,a@b)).as_matrix()
b0=BR.flags(M,sk,'r',cut)[0];M0=M.copy();done=[];K_=9
off=[]
for t in tb:
    g,u=blade(t);g1,u1=v['g'][t]*K,v['u'][t];s=float(np.clip((con[t]*K-v['g'][t]*K)@u1,4,32)) if t in con else 17.;off.append((np.linalg.norm(g+u*np.clip((g1+u1*s-g)@u,2,36)-(g1+u1*s)),s))
off=np.array(off);print('contact point off by, units: 90/95/99/max',np.percentile(off[:,0],[90,95,99,100]).round(2),'over 1.5 units:',(off[:,0]>1.5).sum())
S=set(tb.tolist())
for t,(d,s) in zip(tb,off):
    if d<1.2:continue
    a,e=t-K_,t+K_
    for q in range(t-K_,t):
        if cut[q+1]:a=q+1
    for q in range(t+1,t+K_+1):
        if q>=n or cut[q]:e=q-1;break
    want=v['g'][t]*K+v['u'][t]*s
    # displacement at the touch, in world, applied fading
    g,u=blade(t);s1=np.clip((want-g)@u,6,34);dl=want-(g+u*s1)
    for j in range(max(a,0),min(e,n-1)+1):
        k=1-abs(j-t)/(K_+1);k=k*k*(3-2*k)
        if j in S and j!=t:k*=.5
        for it in range(6):
            g,u=blade(j);p=g+u*s1
            if it==0:goal=p+dl*k
            sh=jnt(j,I('rhumerus'),sk.b[I('rhumerus')]);el=jnt(j,I('rradius'),sk.b[I('rradius')]);wr=jnt(j,I('rhand'),sk.b[I('rhand')])
            # reach: shoulder, elbow, then wrist each take part of it
            for c,bs,q in((wr,HAND,.5),(el,FORE,.6),(sh,ARM,1.)):
                g,u=blade(j);p=g+u*s1;Rm=short(p-c,goal-c);rv=R.from_matrix(Rm).as_rotvec()*q;rot(j,bs,c,R.from_rotvec(rv).as_matrix())
    done.append(t)
for _ in range(3):      # a touch that cannot be met without a snap stays as the net left it
    b1,mv=BR.flags(M,sk,'r',cut);back=0
    for t in done:
        r=slice(max(t-K_-1,0),t+K_+2)
        if (b1[r]&~b0[r]).any() and not np.array_equal(M[r],M0[r]):M[r]=M0[r];back+=1
    if not back:break
    print('put back',back)
off2=[]
for t,(d,s) in zip(tb,off):
    g,u=blade(t);w_=v['g'][t]*K+v['u'][t]*s;off2.append(np.linalg.norm(g+u*np.clip((w_-g)@u,2,36)-w_))
off2=np.array(off2);b1,mv=BR.flags(M,sk,'r',cut);print('fixed',len(done),'after: 99/max',np.percentile(off2,[99,100]).round(2),'flags before/after',b0.sum(),b1.sum(),'snaps',mv.sum(),'touches still off >1.5:',tb[off2>1.5].tolist())
g=np.einsum('nij,j->ni',M[:,sk.tb,:3,:3],sk.bp)+M[:,sk.tb,:3,3];u=np.einsum('nij,j->ni',M[:,sk.tb,:3,:3],sk.bd)
np.savez(f'/tmp/vs/M_{m}_{w}.npz',M=M.astype('f4'),g=g,u=u,miss=f['miss'],ang=f['ang'])
