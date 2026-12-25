from solve3 import *
CT=[414,485,509,521,530,544,579,586,611,627,646,652,656,661,684,700,707,715,721,743,776,789,824,838,844,850,922,936,945,954,963,973,983,993,1007,1013,1023,1101,1111,1119,1255,1264,1340,1351,1363,1388,1400,1409,1459,1463,1474,1484]
z3=np.load('s3.npz');LJ=38.
def segc(p,u,q,v,L=LJ,lo=3.):
    w0=p-q;b=u@v;d=u@w0;e=v@w0;D=max(1-b*b,1e-4);s=np.clip((b*e-d)/D,lo,L);t=np.clip(e+b*s,lo,L);s=np.clip(b*t-d,lo,L);return s,t
def im(w,i,h):   # picture position of a point given relative to the shoulder centre (view frame)
    return c2[w][i]+np.array([h[0],-h[2]])*s[w][i]
if __name__=='__main__':
    for c in CT:
        b=(1e9,)
        for f_ in range(c-3,c+4):
            i=f_-F[0];L=[]
            for w in(0,1):
                p=z3['p%d'%w][i];u=z3['u%d'%w][i];L.append((im(w,i,p),im(w,i,p+u*LJ)))
            (a0,a1),(b0,b1)=L;t=np.linspace(0,1,60)[:,None];A=a0+(a1-a0)*t;B=b0+(b1-b0)*t;D=np.linalg.norm(A[:,None]-B[None],axis=-1);k=np.unravel_index(D.argmin(),D.shape)
            if D.min()<b[0]:b=(D.min(),f_,k[0]/59,k[1]/59)
        print(c,'->',b[1],'px',round(b[0]),'on blades',round(b[2],2),round(b[3],2),end=' | ')
