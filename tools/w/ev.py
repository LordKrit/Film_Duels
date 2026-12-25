from lib import *;from axis import axis
r=np.load('root.npz');a=np.degrees(np.unwrap(r['ax']));o=(a-axis(1161)+180)%360-180;print(' off film',np.percentile(abs(o),[50,75,90,100]).round(0),end=' ')
z=np.load('pose1.npz');M=z['M'].astype(float);F=z['F']
for w in(0,1):
    m=M[w];tip=bpt(m)+bdr(m)*38;v=np.linalg.norm(np.diff(tip,axis=0),axis=1)*30/36;print('MS'[w],np.percentile(v,[50,90,99,100]).round(0),[int(F[i]) for i in np.where(v>28)[0]],end=' ')
print()
