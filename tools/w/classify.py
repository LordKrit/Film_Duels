from lib import *
z=np.load('pose1.npz');M=z['M'].astype(float);F=z['F'];CF=z['CF'];rt=np.load('root.npz');ax=np.unwrap(rt['ax']);N=len(F)
def segc(p,u,q,v,L=38.,lo=2.):
    w0=p-q;b=u@v;d=u@w0;e=v@w0;D=max(1-b*b,1e-4);s=np.clip((b*e-d)/D,lo,L);t=np.clip(e+b*s,lo,L);s=np.clip(b*t-d,lo,L);return s,t
P=[bpt(m) for m in M];U_=[bdr(m) for m in M];tip=[p+u*36 for p,u in zip(P,U_)]
rows=[]
for i in CF:
    s,t=segc(P[0][i],U_[0][i],P[1][i],U_[1][i]);a=P[0][i]+U_[0][i]*s;b=P[1][i]+U_[1][i]*t;g=np.linalg.norm(a-b)
    j0=max(0,i-7);sp=[];pa=[]
    for w in(0,1):
        th=ax[i]+(np.pi if w else 0);f=np.array([np.cos(th),np.sin(th)]);r=np.array([f[1],-f[0]]);o=np.r_[rt['CP'][w][i][:2],0]
        q=[((tip[w][k]-o)[:2]@r,(tip[w][k])[2]-32,(tip[w][k]-o)[:2]@f) for k in range(j0,min(N,i+6))];q=np.array(q);pa.append(q);sp.append(np.linalg.norm(np.diff(tip[w][max(0,i-5):i+1],axis=0),axis=1).max())
    at=int(sp[1]>sp[0]);q=pa[at];k=i-j0;d=q[k]-q[max(0,k-5)];an=np.degrees(np.arctan2(d[1],d[0]))
    rows.append((int(F[i]),'MS'[at],g,sp[at]*30/36,d,an,q[0],q[-1],((a+b)/2)))
    print(F[i],'gap %.1f'%g,'attacker','MS'[at],'%.0f m/s vs %.0f'%(sp[at]*30/36,sp[1-at]*30/36),'move right %.0f up %.0f fwd %.0f'%tuple(d),'dir %.0f'%an,'height %.0f'%((a+b)/2)[2])
np.save('contacts.npy',np.array(rows,dtype=object),allow_pickle=True)
