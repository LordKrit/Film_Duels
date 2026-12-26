# exchanges out of the films and the stunt tests, as beats of the move set. The capture (fit3.py) gives every picture; here it becomes targets for the solver,
# with a way in from the guard and a way out. he: which man of the take leads it. con: pictures in which the blades meet
import numpy as np,json,os
from scipy.ndimage import gaussian_filter1d as gf
nzn=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
LIST=json.load(open('/tmp/yp/pieces.json')) if os.path.exists('/tmp/yp/pieces.json') else {}
GA=.088;_c={}
def load(o):
    if o not in _c:
        z=np.load(f'/tmp/vp/{o}_fit.npz');m=json.load(open(f'/tmp/vp/{o}.json'));_c[o]=({k:z[k].astype(float) for k in('J','g','u','sm','Rp','Rc','two','p_root')},m,np.load(f'/tmp/yp/{o}_cam.npz')['on'])
    return _c[o]
def piece(n):
    '''time line of a piece: phases (frames at 30) and, for every sample, the moment in the take'''
    P=LIST[n];z,m,on=load(P['take']);f=60/m['fps'];t=lambda x:(x-m['a0'])*f;T=len(z['J']);ks=[t(P['a'])]+[t(c) for c in P['con'] if P['a']<c<P['b']]+[t(P['b'])];ks=[min(max(k,0),T-1) for k in ks];e=[0]
    for k in ks[1:]:e.append(max(e[-1]+4,2*int(round((k-ks[0])/2))))
    mp=np.interp(np.arange(e[-1]+1),e,ks);return dict(P=P,z=z,on=on,m=m,marks=e,map=mp,lead=P.get('lead',8),out=P.get('out',10))
def moves():
    S={}
    for n in LIST:
        p=piece(n);d=[p['lead']]+[(b-a)//2 for a,b in zip(p['marks'][:-1],p['marks'][1:])];S[n]=dict(film=n,ph=[(x,None,None) for x in d],end=0.,fall=-1,up=len(d)-1,con=tuple(range(1,len(d)-1)),lines=LIST[n]['lines'])
    return S
def sample(p,he):
    '''all samples: order he, the other; in a frame where the middle of the first picture is 0 and he looks along +x (or -x when he is the second man of the clip)'''
    z=p['z'];mp=p['map'];i=np.minimum(mp.astype(int),len(z['J'])-2);fr=mp-i;L=lambda x:x[i]*(1-fr.reshape((-1,)+(1,)*(x.ndim-1)))+x[i+1]*fr.reshape((-1,)+(1,)*(x.ndim-1));o=[p['P']['he'],1-p['P']['he']]
    q={k:L(z[k])[:,o] for k in('J','g','u','sm','Rp','Rc','two','p_root')};q['on']=p['on'][i][:,o]
    for k in('Rp','Rc'):x=nzn(q[k][...,:,0]);y=nzn(q[k][...,:,1]-x*(q[k][...,:,1]*x).sum(-1,keepdims=True));q[k]=np.stack([x,y,np.cross(x,y)],-1)
    q['u']=nzn(q['u']);h=q['J'][:,:,6:8].mean(2);d=h[0,1]-h[0,0];th=np.arctan2(d[1],d[0]);mid=h[0].mean(0)*[1,1,0];c,s=np.cos(-th),np.sin(-th);R=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
    if he==1:R=np.diag([-1,-1,1.])@R
    for k in('J','g','sm','p_root'):q[k]=(q[k]-mid)@R.T
    q['u']=q['u']@R.T
    for k in('Rp','Rc'):q[k]=R@q[k]
    h=q['J'][:,:,6:8].mean(2);d=(h[-1,1]-h[-1,0])*(1 if he==0 else -1);q['end']=(h[-1].mean(0)[:2],np.arctan2(d[1],d[0]));return q
def ends(q,k):   # which end of a staff meets the other blade
    b=(9,1,1)
    for e0 in(1,-1):
        for e1 in(1,-1):
            x=np.linspace(.1,1.1,30)[:,None];A=q['g'][k,0]+q['u'][k,0]*e0*x;B=q['g'][k,1]+q['u'][k,1]*e1*x;d=np.linalg.norm(A[:,None]-B[None],axis=-1).min()+(.12 if e0<0 else 0)+(.02 if e1<0 else 0)
            if d<b[0]:b=(d,e0,e1)
    return b[1:]
