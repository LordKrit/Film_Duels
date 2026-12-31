# setshow.py: Vader's set on real models. still(list of (frame, role, cam deg)) or film(plays)
import sys,zipfile;from mfilm import *;from base import Z,F,N as NF,path
from jk import GLA as JG,unc
_v={};_o={}
PT=path()
from world4 import SC,DS,ZF
A4=np.diag([SC,SC,SC,1.]).astype('f4');A4[2,3]=ZF*(1-SC)
def V(w,m='vader_kenobi'):
    '''as the game shows him: 1.13 times larger from the floor up'''
    if (w,m) not in _v:f=np.load(f'/tmp/vs/M_{m}_{w}.npz');_v[w,m]=(np.einsum('ij,nbjk->nbik',A4,f['M']),f['g']*SC+[0,0,ZF*(1-SC)],f['u'])
    return _v[w,m]
def O(w,form='SORESU'):
    if (w,form) in _o:return _o[w,form]
    d=zipfile.ZipFile(Z).read('models/players/_humanoid/_humanoid.gla');G=JG(d);nb=G.nb;f0=F[form][w];raw=np.frombuffer(d,'u1',nb*3*NF,G.of+f0*nb*3).reshape(-1,3).astype(int);L=unc(G.pool[raw[:,0]|raw[:,1]<<8|raw[:,2]<<16]).reshape(NF,nb,4,4).astype('f4');M=np.zeros_like(L)
    for j in G.ord:M[:,j]=L[:,j] if G.par[j]<0 else M[:,G.par[j]]@L[:,j]
    x,y,yaw=PT[:,w*4],PT[:,w*4+1],np.radians(PT[:,w*4+2]);c,s=np.cos(yaw+np.pi/2),np.sin(yaw+np.pi/2);T=np.zeros((NF,4,4));T[:,0,0]=c;T[:,0,1]=-s;T[:,1,0]=s;T[:,1,1]=c;T[:,2,2]=T[:,3,3]=1;T[:,0,3]=x*DS;T[:,1,3]=y*DS;T[:,2,3]=27.53
    W=np.einsum('nij,nbjk->nbik',T,M).astype('f4');h=W[:,G.low['rhang_tag_bone']];A=np.array([-20.079641,-3.504111,37.484693]);B=np.array([-20.143368,-4.489259,37.644138]);g=h[:,:3,:3]@A+h[:,:3,3];u=nz(h[:,:3,:3]@(B-A));_o[w,form]=(W,g,u);return _o[w,form]
def cam(f,deg,foe,far=150,h=1.25):
    a=PT[f,0:2]*DS;b=PT[f,4:6]*DS;mid=(a+b)/2;ax=np.arctan2(*(b-a)[::-1]);t=ax+np.radians(deg);z0=45;return np.r_[mid[0]+np.cos(t)*far,mid[1]+np.sin(t)*far,z0+18,mid[0],mid[1],z0-4,42.]
def still(L,out,cols=4,foe='Obiwan_Exile',form='SORESU',m='vader_kenobi',sz=(480,400),far=150):
    n=len(L);cs=np.array([cam(f,d,0,far) for f,w,d in L]);a=[V(w,m) for f,w,d in L];b=[O(1-w,form) for f,w,d in L];fr=[f for f,_,_ in L]
    bl_=lambda X,c:np.array([np.r_[x[1][f],x[2][f],CL[c]] for x,f in zip(X,fr)]);scene('/tmp/fg/m/ss.bin',m,foe,cs,bl_(a,'red'),bl_(b,'blue'),np.array([x[0][f] for x,f in zip(a,fr)]),np.array([x[0][f] for x,f in zip(b,fr)]))
    r=subprocess.run(['/tmp/fg/mesh','/tmp/fg/m/ss.bin',str(sz[0]),str(sz[1])],stdout=subprocess.PIPE).stdout;I=np.frombuffer(r,'u1').reshape(n,sz[1],sz[0],3)[...,::-1].copy()
    for i,(f,w,d) in enumerate(L):cv2.putText(I[i],f'{f} r{w}',(8,20),0,.6,(255,255,255),1,cv2.LINE_AA)
    while len(I)%cols:I=np.concatenate([I,I[:1]*0])
    cv2.imwrite(out,np.vstack([np.hstack(I[k:k+cols]) for k in range(0,len(I),cols)]))
if __name__=='__main__':
    T=[l.split() for l in __import__('base').table()];S=[tuple(map(int,a[1:8])) for a in T if a[0]=='strike' and a[2]=='-1'];print(S)
    for w,nm in((0,'att'),(1,'par')):
        L=[]
        for ln,_,sw,who,a,t,e in sorted(S):L+=[(a+1,w,100),(t-5,w,100),(t,w,100),(min(e+6,t+9),w,100)]
        still(L,f'/tmp/fg/s_{nm}.jpg')
