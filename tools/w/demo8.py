# new footage: one whole fight played by the combat code, then the eight strikes one by one
import sys,re,json;sys.path.insert(0,'/tmp/simt');import build as B;from build import *;from jk import GLA;import seg,struct as st
from export import packraw,locals_
from strikes import nrm
from pathlib import Path
CF_=open('/tmp/duel/out/models/players/_humanoid/animation.cfg',encoding='latin1').read();Gn=GLA('/tmp/duel/out/models/players/_humanoid/_humanoid.gla');first=lambda n:int(re.search(r'(?m)^\s*'+n+r'\s+(\d+)',CF_).group(1))
FN,T0=sys.argv[1],int(sys.argv[2])
def loc53(A):return np.array([np.linalg.inv(A[PAR[b]])@A[b] if PAR[b]>=0 else A[b] for b in range(53)])
def mixpose(A,Bm,k):
    LA_,LB=loc53(A),loc53(Bm);q0=R.from_matrix(nrm(LA_[:,:3,:3]));q1=R.from_matrix(nrm(LB[:,:3,:3]));q=(q0*R.from_rotvec((q0.inv()*q1).as_rotvec()*k)).as_matrix();bb=np.asarray(base)[:53]
    jj=lambda M:np.einsum('bij,bj->bi',M[:,:3,:3],bb)+M[:,:3,3];j=jj(LA_)*(1-k)+jj(LB)*k;o=np.tile(np.eye(4),(53,1,1));m=np.tile(np.eye(4),(53,1,1));m[:,:3,:3]=q;m[:,:3,3]=j-np.einsum('bij,bj->bi',q,bb)
    for b in GL.ord:
        if b<53:o[b]=o[PAR[b]]@m[b] if PAR[b]>=0 else m[b]
    return o
def frpose(x):
    i=int(np.floor(x));k=x-i;return Gn.pose(i)[:53] if k<.02 else mixpose(Gn.pose(i)[:53],Gn.pose(i+1)[:53],k)
F=[]
sg=[s for s in seg.segs('/tmp/simt/'+FN) if s['t']==T0][0];P={int(l.split()[1]):l.split() for l in open('/tmp/simt/'+FN) if l[0]=='P'};ts=np.array(sorted(P));hist=[[],[]]
for e in sg['ev']:
    if e[0]=='A':hist[e[2]].append((e[1],e[3],e[4],e[5]))
stand=Gn.pose(first('BOTH_STAND2'))[:53];pr=[stand,stand];lastA=[None,None];snap=[stand,stand]
for k in(0,1):hist[k].append((sg['e'],first('BOTH_STAND2'),0.,300))
TE=sg['e']
for t in np.arange(T0-300,TE+800,1000/30):
    j=np.clip(np.searchsorted(ts,min(t,TE)),1,len(ts)-1);a_,b_=ts[j-1],ts[j];kk=min(1.,(min(t,TE)-a_)/(b_-a_));w0,w1=P[a_],P[b_];pose=[]
    for k in(0,1):
        h=[x for x in hist[k] if x[0]<=t+.5]
        if not h:pose.append(stand);continue
        a=h[-1]
        if a!=lastA[k]:snap[k]=pr[k];lastA[k]=a
        q=frpose(a[1]+(t-a[0])/50.*a[2]);b=a[3]
        if b and t-a[0]<b:q=mixpose(snap[k],q,(t-a[0])/b)
        pose.append(q)
    pr=pose;f=lambda i:float(w0[i])*(1-kk)+float(w1[i])*kk;yy=[]
    for k in(0,1):
        u,v=float(w0[6+6*k]),float(w1[6+6*k]);yy.append(u+((v-u+180)%360-180)*kk)
    F.append(dict(P=pose,o=[np.array([f(3+6*k),f(4+6*k)]) for k in(0,1)],y=yy,seg='fight',lab='',t=float(t)))
hits=[e[1] for e in sg['ev'] if e[0]=='D'];nf=len(F)
# the strikes one by one
p=np.array([[float(x) for x in l.split()[2:]] for l in open('/tmp/duel/out/ext_data/filmduel/strikes.fdl') if l.startswith('p ')])
N1_,N2_=first('BOTH_STRIKES_ONE'),first('BOTH_STRIKES_TWO');RW=[(l.split()[0],)+tuple(map(int,l.split()[1:])) for l in open('/tmp/duel/out/ext_data/filmduel/strikes.fdl') if l.split()[0] in('strike','dodge','break','exit')]
from export import SX
bt=SX[1]
def seg_(name,a,b,lab):
    for i in range(a,b):F.append(dict(P=[Gn.pose(N1_+i)[:53],Gn.pose(N2_+i)[:53]],o=[p[i,0:2],p[i,4:6]],y=[p[i,2],p[i,6]],seg=name,lab=lab,touch=0,t=0.))
def run(kind,line=None,how=None,copy=0,back=0,n=2):
    ix=[i for i,x in enumerate(bt) if x['kind']==kind and (line is None or x['line']==line) and (how is None or x['how']==how)];i=ix[copy];return bt[i-back]['t0']//2,bt[i+n-1]['t1']//2
# a feint, as the game does it: in the wind-up into another strike from the same place
def feint(name,frm,a,c,sw,lab):
    r=lambda l:next(x for x in RW if x[0]=='strike' and x[1]==l and x[2]==frm and x[3]==sw);x,y=r(a),r(c);print('feint',x,y)
    A=[(x[5]+i,None) for i in range(int(.42*(x[6]-x[5]))+1)];i0=y[5]+.2*(y[6]-y[5]);n=int(y[6]-i0);Bm=[(i0+i,min(1,(i+1)/4)) for i in range(n+9)];sn=None
    lead=[(x[5]-8+i,None) for i in range(8)]
    for q,k in lead+A+Bm:
        po=[frpose(N+min(q,len(p)-1)) for N in(N1_,N2_)]
        if k is not None and k<1:po=[mixpose(sn[w],po[w],k) for w in(0,1)]
        elif k is None:sn=po
        i=int(q);F.append(dict(P=po,o=[p[i,0:2],p[i,4:6]] if k is None else [F[-1]['o'][0]*.6+p[i,0:2]*.4,F[-1]['o'][1]*.6+p[i,4:6]*.4],y=[p[i,2],p[i,6]],seg=name,lab=lab,touch=0,t=0.))
KY={k:i for i,k in enumerate('84573621')}
def find(f_):return next(i for i in range(len(bt)) if f_(i))
sd_=lambda i,d,w,l=None:bt[i].get('side')==[d,w] and (l is None or bt[i]['line']==l) and bt[i]['kind']=='s'
def chain(name,i,n,lab,lead=0):seg_(name,bt[i-lead]['t0']//2,bt[i+n-1]['t1']//2,lab)
g_=lambda l:find(lambda i:bt[i]['kind']=='s' and bt[i]['line']==l and bt[i-1]['kind']=='G' and bt[i+1]['kind']=='G' and not bt[i].get('side'))
# the same strike in half speed: every second frame twice
def slow(name,a,b,lab):
    for q in range(2*a,2*b):
        x=q/2;i=int(x);F.append(dict(P=[frpose(N1_+x),frpose(N2_+x)],o=[(p[i,0:2]+p[min(i+1,len(p)-1),0:2])/2 if q%2 else p[i,0:2],(p[i,4:6]+p[min(i+1,len(p)-1),4:6])/2 if q%2 else p[i,4:6]],y=[p[i,2],p[i,6]],seg=name,lab=lab,touch=0,t=0.))
for n_,l,t_ in(('w1','8','From above'),('w2','5','From his right'),('w3','2','From his left'),('w4','7','At the leg')):
    i=g_(l);a_,c_=bt[i]['t0']//2,bt[i]['t1']//2;seg_(n_,a_,c_+10,(t_,'full speed'));slow(n_+'s',a_+2,c_+3,(t_,'half speed: the blade goes right behind him, then faster and faster'))
i=find(lambda i:all(bt[i+j]['kind']=='s' and not bt[i+j].get('press') and not bt[i+j].get('side') for j in range(7)) and any(bt[i+j]['swap'] for j in range(7)));seg_('ch',bt[i]['t0']//2,bt[i+6]['t1']//2+3,('Strike into strike','the end of one is the wind-up of the next'))
i=find(lambda i:all(bt[i+j].get('press') for j in range(5)));seg_('pr',bt[i]['t0']//2,bt[i+4]['t1']//2+3,('Heavy strikes','keep attack pressed, or go forward with it'))
i=find(lambda i:bt[i]['kind']=='K1' and bt[i]['how']==1);chain('k1',i,5,('Walking back, walking after him','longer steps, foot past foot'))
i=find(lambda i:sd_(i,1,0,'5') and bt[i-1]['kind']=='G');chain('a1',i,2,('Side step attack','attack + A or D'))
print('frames',nf,len(F),'hits at',[round((h-T0+300)/33.33) for h in hits])
raw=np.concatenate([packraw(locals_(np.array([f['P'][k] for f in F]))) for k in(0,1)])
d0=open('/tmp/duel/out/models/players/_humanoid/_humanoid.gla','rb').read();g=GLA(d0);nb=g.nb;f_=g.n;pool,idx=np.unique(raw,return_inverse=True);old=(g.oe-g.op)//14
d=bytearray(d0[:g.of+f_*nb*3]);d+=(idx.reshape(-1)+old).astype('<u4').view('u1').reshape(-1,4)[:,:3].tobytes();d+=bytes(-len(d)%4);st.pack_into('<i',d,88,len(d));d+=d0[g.op:]+pool.tobytes();st.pack_into('<i',d,76,f_+len(raw));st.pack_into('<i',d,96,len(d));Path('/tmp/hx9/demo.gla').write_bytes(d)
O=np.array([905.,415.,690.]);W0=240-90
S=[]
for l in open('/tmp/hx9/x0.txt').read().split('\n')[:40]:
    if l.startswith('g2'):break
    S.append(l)
ss=[f['seg'] for f in F];cut=[i for i in range(len(F)) if i==0 or ss[i]!=ss[i-1]]+[len(F)];rot=lambda v,a:np.array([v[0]*np.cos(a)-v[1]*np.sin(a),v[0]*np.sin(a)+v[1]*np.cos(a)]);fst=True
for a,b in zip(cut[:-1],cut[1:]):
    n=b-a;fight=ss[a]=='fight';o_=np.array([F[i]['o'] for i in range(a,b)]);mid=o_.mean(1);m0=mid.mean(0);ms=gf(mid,14,axis=0,mode='nearest') if n>30 else mid;sep=gf(np.linalg.norm(o_[:,0]-o_[:,1],axis=1),14,mode='nearest')
    v=(o_[:,1]-o_[:,0]).mean(0);v/=np.linalg.norm(v);dd=np.array([v[1],-v[0]])*.985+v*.17;al=np.radians(W0)-np.arctan2(dd[1],dd[0])
    # camera: side on, drifting slowly round them, closing in towards the end
    x=np.linspace(0,1,n);axs=np.unwrap(np.arctan2(o_[:,1,1]-o_[:,0,1],o_[:,1,0]-o_[:,0,0]));axs=np.degrees(gf(axs,26,mode='nearest')+al)-90;ang=axs+(gf(np.interp(x,[0,.18,.42,.65,.85,1],[-8,4,20,4,-9,14]),n*.05,mode='nearest') if fight else np.full(n,W0-axs));print(ss[a],'camera angle %.0f..%.0f'%(ang.min(),ang.max())) if fight else 0;dist=(np.interp(x,[0,.3,.6,1],[116,108,110,112]) if fight else np.full(n,114.));high=(np.interp(x,[0,.35,.7,1],[26,12,20,8]) if fight else np.full(n,16.));dist,high=[gf(q,n*.05,mode='nearest') for q in(dist,high)]
    def put(i):
        L=[]
        for k in(0,1):
            q=O[:2]+rot(F[i]['o'][k]-m0,al);yw=F[i]['y'][k]+np.degrees(al);p_=F[i]['P'][k];c_=np.radians(yw+90);Rz_=np.array([[np.cos(c_),-np.sin(c_),0],[np.sin(c_),np.cos(c_),0],[0,0,1]]);L.append((q,yw,f_+k*len(F)+i,Rz_@bpt(p_)+[q[0],q[1],O[2]],Rz_@bdr(p_)))
        return L
    def cam(i):
        j=i-a;c=O[:2]+rot(ms[j]-m0,al);w=np.array([np.cos(np.radians(ang[j])),np.sin(np.radians(ang[j]))]);D=dist[j]+.6*max(sep[j]-40,0);e=c+w*D;pt_=np.degrees(np.arctan2(high[j]-8,D));return 'cam %.2f %.2f %.2f %.2f %.2f 62'%(e[0],e[1],O[2]+high[j],pt_,np.degrees(np.arctan2(-w[1],-w[0]))),e
    L=put(a)
    if fst:
        for (q,yw,k,bp,bd),(m,s_),col in zip(L,(('mace_film','robed'),('pal_film','default')),('purple','red')):S+=['g2 %s %s %.2f %.2f %.2f %.2f %d'%(m,s_,*q,O[2],yw,k),'saber %.2f %.2f %.2f %.3f %.3f %.3f 38 %s ep3'%(*bp,*bd,col)]
        c,e=cam(a);S+=[c,'light %.1f %.1f %.1f 300 .75 .75 .85'%(*e,O[2]+60),'frames 20'];fst=False
    for j in range(6):
        for k,(q,yw,fr,bp,bd) in enumerate(L):S+=['pose %d %.2f %.2f %.2f %.2f %d'%(k,*q,O[2],yw,fr),'swd %d %.2f %.2f %.2f %.4f %.4f %.4f 38'%(k,*bp,*bd)]
        S+=[cam(a)[0],'frames 1']
    for i in range(a,b):
        for k,(q,yw,fr,bp,bd) in enumerate(put(i)):S+=['pose %d %.2f %.2f %.2f %.2f %d'%(k,*q,O[2],yw,fr),'swd %d %.2f %.2f %.2f %.4f %.4f %.4f 38'%(k,*bp,*bd)]
        S+=[cam(i)[0],'shot vid/n7_%04d.ppm 1'%i]
open('/tmp/hx9/n7.txt','w').write('\n'.join(S)+'\n')
json.dump(dict(F=[dict(lab=f['lab'],seg=f['seg'],touch=f.get('touch')) for f in F],nf=nf,hits=[round((h-T0+300)/33.33) for h in hits]),open('/tmp/hx9/n7.json','w'))
# checks on what will be filmed
for w in(0,1):
    H=np.array([[F[i]['P'][w][I(x)][:3,:3]@base[I(x)]+F[i]['P'][w][I(x)][:3,3] for x in('rhand','lhand','ltalus','rtalus','cranium')] for i in range(nf)]);print('AB'[w],'largest step per frame hands/feet/head',np.linalg.norm(np.diff(H,axis=0),axis=2).max(0).round(1))
for w in(0,1):
    H=np.array([[F[i]['P'][w][I(x)][:3,:3]@base[I(x)]+F[i]['P'][w][I(x)][:3,3] for x in('rhand','lhand','ltalus','rtalus','cranium')] for i in range(len(F))]);v=np.linalg.norm(np.diff(H,axis=0),axis=2)
    for j,nm in enumerate(('rhand','lhand','lfoot','rfoot','head')):
        a=v[:,j];k=[int(i) for i in np.where((a[1:-1]>9)&(a[1:-1]>2.2*np.maximum(a[:-2],a[2:])))[0]+1 if F[i]['seg']==F[i+1]['seg']];print('AB'[w],nm,'jumps at',[(i,F[i]['seg'],round(a[i],1)) for i in k][:8])
