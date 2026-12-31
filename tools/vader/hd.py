import sys,os;os.chdir('/tmp/fg');sys.path.insert(0,'/tmp/fg')
from setshow import *
T=[l.split() for l in __import__('base').table()];sk=model('vader_kenobi')[0]
import pickle
def head(M):b=sk.i('cranium');return ap(M[:,b],np.broadcast_to(sk.b[b]+np.array([0,0,3.2]),(len(M),3)))
for k in('lock','strike','press','break','hard','parry','stepl'):
    for w in(0,1):
        X=V(w);Y=O(1-w);res=[]
        for a in T:
            if a[0]!=k or len(a)<8:continue
            r=np.arange(int(a[5]),int(a[7])+1);h=X[0][r];c=head(h);p,u=Y[1][r]+Y[2][r]*4,Y[2][r];s=np.clip(((c-p)*u).sum(1),0,33);d=np.linalg.norm(c-p-u*s[:,None],axis=1);res.append((d.min(),int(a[1]),int(r[d.argmin()])))
        res.sort();print(k,w,'units from the middle of the helmet:',[(round(float(x),1),l,f) for x,l,f in res[:5]],'share under 4.5: %.2f'%np.mean([x<4.5 for x,_,_ in res]))
