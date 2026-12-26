import numpy as np,sys
def sd(p1,p2,q1,q2):
    x=np.linspace(0,1,40)[:,None];A=p1+(p2-p1)*x;C=q1+(q2-q1)*x;return np.linalg.norm(A[:,None]-C[None],axis=-1).min()
T=sys.argv[1];z=np.load(f'/tmp/yp/{T}_obs.npz');B=z['B'];t=z['tor'].mean(1);o=[]
for i in range(len(B)):
    d=9
    if B[i,0,4]>0 and B[i,1,4]>0:
        d=sd(B[i,0,:2],B[i,0,2:4],B[i,1,:2],B[i,1,2:4])/t[i]
        if B[i,1,8]>0 or B[i,1,9]>0:d=min(d,sd(B[i,0,:2],B[i,0,2:4],B[i,1,6:8],B[i,1,8:10])/t[i])
    da=[abs(np.remainder(B[i,w,5]-B[i-1,w,5]+np.pi,2*np.pi)-np.pi)*57 if i else 0 for w in(0,1)]
    o.append('%d%s%s'%(i,'X' if d<.03 else 'x' if d<.15 else '.' if d<9 else '?','(%d,%d)'%tuple(da)))
print(' '.join(o))
