# movefilm.py SETA SETB OUT.pkl name [name ...] : hard moves straight from the solved sets (man 0 out of SETA, man 1 out of SETB) -> /tmp/hx9/OUT.pkl for scene.py
import sys,json,pickle;A_=sys.argv[:];sys.argv=sys.argv[:1];from jk import GLA;import build as B;from build import *;sys.path.insert(0,'/tmp/fg');import aggr
DZ=-27.53;SA,SB,OUT=A_[1:4];who=dict(st='maul',m1='mauls',mk='dooku',dj='anakin',so='obiwan');who['10']='mace'
L=lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4)[:,::2].astype(float)
X=np.stack([L(SA)[0],L(SB)[1]]);bt=json.load(open('/tmp/vp/%s.json'%(SA[0]+'10')))['beats'];X0=L(SA[0]+'10');B.N=X.shape[1]
o=[gf(pt(X0[w],I('pelvis'))[:,:2],3,axis=0) for w in(0,1)];dv=o[1]-o[0];a=np.unwrap(np.arctan2(dv[:,1],dv[:,0]));y=[gf(a,4),gf(a,4)+np.pi]
def Rz_(a):
    c,s=np.cos(a),np.sin(a);q=np.zeros((len(a),4,4));q[:,0,0]=c;q[:,0,1]=-s;q[:,1,0]=s;q[:,1,1]=c;q[:,2,2]=q[:,3,3]=1;return q
def tl(M,org,yaw):
    T=np.tile(np.eye(4),(len(M),1,1));T[:,:2,3]=-org;T[:,2,3]=DZ;return np.einsum('nij,nbjk->nbik',Rz_(-(yaw+np.pi/2))@T,M)
lo=[tl(X[w],o[w],y[w]) for w in(0,1)];sc=[]
for n in A_[4:]:
    i=next(i for i,b in enumerate(bt) if b.get('mv') and b['mv'][0]==n and b['mv'][1]==0 and (b['how']==0));k=len(aggr.S[n]['ph']);s=slice(max(0,bt[i-1]['t0']//2-(10 if n in aggr.LOCK else -8)),bt[i+k]['t1']//2-4);F=range(s.start,s.stop)
    sc.append(dict(n=2,who=[who[SA[1:]],who[SB[1:]]] if SA!=SB or SA!='a10' else ['mace','sidious'],P=np.stack([lo[0][s],lo[1][s]],1),o=np.stack([o[0][s],o[1][s]],1),y=np.degrees(np.stack([y[0][s],y[1][s]],1)),nb=np.array([[2 if SA=='ast' else 1,2 if SB=='ast' else 1]]*len(F)),fl=[[]]*len(F),name=n))
pickle.dump(sc,open('/tmp/hx9/%s.pkl'%OUT,'wb'));print([(s['name'],len(s['P'])) for s in sc])
