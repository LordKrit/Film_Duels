# half speed takes -> fighting tempo, beats, clips
import sys;import build as B;from build import *
KIND=dict(parry=0,hit=1,kick=2,pommel=3,miss=4,lock=5,thrust=6)
# beat: name, attacker 0/1, first, contact, last source frame, frames to contact, frames after, kind, key
DECK={
'form7_a':dict(T='d1h',beg=3,end=383,marks=[(3,0),(29,13),(61,28),(95,45),(122,59),(154,76),(190,92),(231,107),(268,124),(303,139),(331,152),(358,165),(383,181)],
 beats=[('five',0,3,29,'parry','left'),('two',0,29,61,'parry','right'),('one',0,61,95,'parry','left'),('eight',0,95,122,'parry','forward'),('seven',0,122,154,'parry','back'),('eight_lock',0,154,190,'parry','forward'),('kick',0,190,231,'kick','use'),('two_back',1,250,303,'parry','right'),('pommel',1,303,331,'pommel','use'),('slice',1,331,358,'hit','any')]),
'form7_b':dict(T='c1h',beg=60,end=546,marks=[(60,0),(74,8),(104,22),(134,37),(168,55),(213,75),(231,86),(260,101),(289,116),(325,133),(360,150),(395,168),(446,190),(471,203),(508,220),(526,230),(541,237),(546,241)],
 beats=[('eight_r',1,60,74,'parry','forward'),('eight_l',1,74,104,'parry','forward'),('eight_r2',1,104,134,'parry','forward'),('six',0,134,168,'parry','back'),('two',0,168,213,'parry','right'),('three',1,213,231,'parry','back'),('two_t',1,231,260,'parry','right'),('one_t',1,260,289,'parry','left'),('eight_t',1,289,325,'parry','forward'),('eight_dodged',0,325,360,'miss','forward'),('sweep',0,360,395,'miss','back'),('eight_leap',1,395,446,'parry','forward'),('six_t',1,446,471,'parry','back'),('eight_bind',1,471,508,'lock','forward'),('thrust',0,508,541,'thrust','use')])}
def warp(M,a0,marks,beats):
    """source frame for every output frame: slow off the hold, fastest shortly before the touch"""
    tip=[bpt(M[w])+bdr(M[w])*36 for w in(0,1)];path=[np.r_[0,np.cumsum(np.linalg.norm(np.diff(t,axis=0),axis=1))] for t in tip];out=[float(marks[0][0]-a0)]
    for (s0,o0),(s1,o1) in zip(marks[:-1],marks[1:]):
        a,b=s0-a0,s1-a0;n=o1-o0;at=[x for x in beats if x[3]==s1];w=at[0][1] if at else 0;x=np.arange(1,n+1)/n;src=np.arange(a,b+1);pw=path[w][a:b+1]-path[w][a];q=.55*pw/max(pw[-1],1e-3)+.45*(src-a)/(b-a)
        xx=np.linspace(0,1,400)
        if at:hold=min(.3,2./n);v=np.where(xx<hold,.18,.62+1.25*np.exp(-((xx-.84)/.17)**2)+.35*np.exp(-((xx-.35)/.15)**2))
        else:v=np.ones(400)*(1.) 
        v=gf(v,12,mode='nearest');c=np.r_[0,np.cumsum((v[1:]+v[:-1])/2)];c/=c[-1];out+=list(np.interp(np.interp(x,xx,c),q,src))
    return np.array(out)
def sample(M,t):
    """poses between frames: local turns, then put together again"""
    n=M.shape[0];i=np.clip(np.floor(t).astype(int),0,n-2);k=t-i;L=np.zeros_like(M)
    for b in range(NB):L[:,b]=M[:,b] if PAR[b]<0 else np.linalg.inv(M[:,PAR[b]])@M[:,b]
    # leg and spine roots in the world, so that feet stay planted
    o=np.zeros((len(t),NB,4,4));o[:]=np.eye(4)
    def mix(A,b):
        q0=R.from_matrix(nrm(A[i,:3,:3]));q1=R.from_matrix(nrm(A[i+1,:3,:3]));d=(q0.inv()*q1).as_rotvec();q=(q0*R.from_rotvec(d*k[:,None])).as_matrix();j0=np.einsum('nij,j->ni',A[i,:3,:3],b)+A[i,:3,3];j1=np.einsum('nij,j->ni',A[i+1,:3,:3],b)+A[i+1,:3,3];return about(q,j0+(j1-j0)*k[:,None],b)
    legs_=[I(x) for x in('lfemurYZ','ltibia','ltalus','rfemurYZ','rtibia','rtalus','lfemurX','rfemurX','ltail','rtail')]
    for b in GL.ord:
        if b>=NB:continue
        if b in legs_ or PAR[b]<=0 or b==I('pelvis'):o[:,b]=mix(M[:,b],base[b])
        else:o[:,b]=o[:,PAR[b]]@mix(L[:,b],base[b])
    o[:,0]=np.eye(4);o[:,I('Motion')]=o[:,I('pelvis')];return o
def nrm(A):u,_,v=np.linalg.svd(A);return u@v
def deck(name):
    D=DECK[name];z=np.load(f"/tmp/vp/{D['T']}_md.npz");M=z['M'].astype(float);a0=int(z['a0']);t=warp(M,a0,D['marks'],D['beats']);X=np.array([sample(M[w],t) for w in(0,1)]);N_=len(t);B.N=N_
    fr=dict(D['marks']);inv=lambda s:int(np.argmin(np.abs(t-(s-a0))));beats=[]
    for nm,w,s,c,kind,key in D['beats']:beats.append((nm,w,fr[s] if s in fr else inv(s),fr[c] if c in fr else inv(c),kind,key))
    # touches again exactly together (sampling can open them a little)
    print(name,'frames',N_);rep(name,X,beats);return X,beats,t+a0
def rep(name,X,beats):
    for nm,w,s,c,kind,key in beats:
        T_=[bpt(X[k])+bdr(X[k])*36 for k in(0,1)];v=np.linalg.norm(np.diff(T_[w],axis=0),axis=1)*30/36;h=np.linalg.norm(np.diff(pt(X[w],I('rhand')),axis=0),axis=1);p=np.linalg.norm(np.diff(pt(X[w],I('pelvis')),axis=0),axis=1);g=np.linalg.norm((lambda q:q)(segv(X,c)));a=v[s:c]
        print('  %-12s %s %3d-%3d  touch gap %.1f  tip peak %4.1f m/s %d before, at touch %.1f, mean %.1f  hand top/mean %.2f  body %.0f'%(nm,'AB'[w],s,c,g,a.max(),len(a)-1-a.argmax(),a[-1],a.mean(),h[s:c].max()/max(h[s:c].mean(),1e-3),p[s:c].sum()))
    for w in(0,1):
        f=[pt(X[w],I(x)) for x in('ltalus','rtalus')];print('  ','AB'[w],'planted foot moves',[np.percentile(np.linalg.norm(np.diff(q[:,:2],axis=0),axis=1)[(q[1:,2]<GROUND+4.8)&(q[:-1,2]<GROUND+4.8)],[50,80,95]).round(2).tolist() for q in f],'lowest',min(q[:,2].min() for q in f).round(1))
def segv(X,c):
    p=[bpt(X[w][c]) for w in(0,1)];u=[bdr(X[w][c]) for w in(0,1)];s_,t_=segc(p[0],u[0],p[1],u[1]);return p[0]+u[0]*s_-p[1]-u[1]*t_
if __name__=='__main__':
    o={}
    for n in DECK:
        X,b,t=deck(n);o[n]=X.astype('f4');o[n+'_t']=t
    np.savez_compressed('strikes.npz',**o)
