# frames for the video: the two combos as captured, then exchanges as the game code really played them (sim logs)
import sys,re,json;sys.path.insert(0,'/tmp/simt');import build as B;from build import *;from jk import GLA;import strikes as ST,seg,rd,struct as st
from export import packraw,locals_,tolocal
from pathlib import Path
CF_=open('/tmp/duel/out/models/players/_humanoid/animation.cfg',encoding='latin1').read()
Gn=GLA('/tmp/duel/out/models/players/_humanoid/_humanoid.gla');first=lambda n:int(re.search(r'(?m)^\s*'+n+r'\s+(\d+)',CF_).group(1))
def path(dk):
    return np.array([[float(x) for x in l.split()[2:]] for l in open(f'/tmp/duel/out/ext_data/filmduel/{dk}.fdl') if l.startswith('p ')])
F=[]   # per frame: poses(2,53,4,4) local, origin(2,2), yaw(2), segment, label, extra
S_npz=np.load('strikes.npz')
LAB={'five':'5','two':'2','one':'1','eight':'8','seven':'7','eight_lock':'8','kick':'Kick','two_back':'2','pommel':'Pommel strike','slice':'Slice','eight_r':'8 right','eight_l':'8 left','eight_r2':'8 right','six':'6','three':'3','two_t':'2','one_t':'1','eight_t':'8, hanging parry','eight_dodged':'8, dodged','sweep':'Sweep 3 / leg up','eight_leap':'8','six_t':'6','eight_bind':'8, blades lock','thrust':'Thrust out of the lock'}
for dk,(n1,n2) in dict(form7_a=('BOTH_FORM7A_ONE','BOTH_FORM7A_TWO'),form7_b=('BOTH_FORM7B_ONE','BOTH_FORM7B_TWO')).items():
    p=path(dk);D=ST.DECK[dk];fr=dict(D['marks']);T=D['T'];f=np.load(f'/tmp/vp/{T}_fit.npz');c0=f['J'][:,:,6:8].mean((1,2))[:,:2].mean(0);a0=int(f['a0']);src=S_npz[dk+'_t'];n=len(p)
    cam=np.array([(f['p_cpos'][int(round(x))-a0]-c0)*36.5 for x in src]);ctr=(p[:,0:2]+p[:,4:6])/2;d=gf(cam-ctr,8,axis=0).mean(0);d/=np.linalg.norm(d)
    for i in range(n):
        lab='';who=0
        for nm,w,s,c,_,_ in D['beats']:
            if i<=fr[c]+(16 if nm in('slice','thrust') else 3) and i>fr[c]-14:lab=LAB[nm];who=w;break
        F.append(dict(P=[Gn.pose(first(n1)+i)[:53],Gn.pose(first(n2)+i)[:53]],o=[p[i,0:2],p[i,4:6]],y=[p[i,2],p[i,6]],seg=dk,d=d,lab=lab,who=who,src=(T,int(round(src[i])))))
def mixpose(A,Bm,k):
    LA_=[np.linalg.inv(A[PAR[b]])@A[b] if PAR[b]>=0 else A[b] for b in range(53)];LB=[np.linalg.inv(Bm[PAR[b]])@Bm[b] if PAR[b]>=0 else Bm[b] for b in range(53)];o=np.tile(np.eye(4),(53,1,1))
    for b in GL.ord:
        if b>=53:continue
        q0=R.from_matrix(ST.nrm(LA_[b][:3,:3]));q1=R.from_matrix(ST.nrm(LB[b][:3,:3]));q=(q0*R.from_rotvec((q0.inv()*q1).as_rotvec()*k)).as_matrix();j=lambda M:M[:3,:3]@base[b]+M[:3,3];jj=j(LA_[b])*(1-k)+j(LB[b])*k;m=np.eye(4);m[:3,:3]=q;m[:3,3]=jj-q@base[b];o[b]=o[PAR[b]]@m if PAR[b]>=0 else m
    return o
def frpose(x,stop):
    i=int(np.floor(x));k=x-i;return Gn.pose(i)[:53] if k<.02 or stop else mixpose(Gn.pose(i)[:53],Gn.pose(i+1)[:53],k)
KEYN={0:'',1:'Forward + attack',2:'Back + attack',3:'Left + attack',4:'Right + attack',5:'Use + attack'}
PICK=[('log0_11.txt',110264),('log0_12.txt',12088),('log3_11.txt',114008),('log3_13.txt',99448),('log3_11.txt',10840)]
for fn,t0 in PICK:
    sg=[s for s in seg.segs('/tmp/simt/'+fn) if s['t']==t0][0];P={int(l.split()[1]):l.split() for l in open('/tmp/simt/'+fn) if l[0]=='P'};ts=sorted(P);cur=[None,None];hist=[[],[]]
    for e in sg['ev']:
        if e[0]=='A':hist[e[2]].append((e[1],e[3],e[4],e[5]))
    stand=Gn.pose(first('BOTH_STAND2'))[:53];pr=[stand,stand];lastA=[None,None];snap=[stand,stand];lab='';labt=-1e9;res='';d=None
    for t in np.arange(t0,sg['e']+130,1000/30):
        tt=min(ts,key=lambda x:abs(x-t));w=P[tt];pose=[]
        for k in(0,1):
            h=[x for x in hist[k] if x[0]<=t+1]
            if not h:pose.append(stand);continue
            a=h[-1]
            if a!=lastA[k]:snap[k]=pr[k];lastA[k]=a
            x=a[1]+(t-a[0])/50.*a[2];q=frpose(x,a[2]<.1);b=a[3]
            if b and t-a[0]<b:k_=(t-a[0])/b;q=mixpose(snap[k],q,k_)
            pose.append(q)
        pr=pose;o=[np.array([float(w[3+6*k]),float(w[4+6*k])]) for k in(0,1)];y=[float(w[6+6*k]) for k in(0,1)]
        for e in sg['ev']:
            if e[0]=='A' and e[2]==0 and e[4]>.1 and abs(e[1]-t)<17:
                x=rd.name(e[3])
                if x!='?':
                    nm=re.search(r':(\w+)\(',x).group(1);me='strikes' in x;kk=[z for z in re.findall(r'\d+',P[tt][15])];lab=('Mace: ' if me else 'Palpatine: ')+LAB[nm];labt=t;res=''
            if e[1]<=t+17 and e[1]>t-17:
                if e[0]=='F' and 'block' in e[2]:res='parried'
                if e[0]=='D':res='HIT'
        if d is None:v=o[1]-o[0];v/=np.linalg.norm(v);d=np.array([v[1],-v[0]])*.93-v*.37;ce=[]
        F.append(dict(P=pose,o=o,y=y,seg=fn+str(t0),d=d,lab=lab,who=0,res=res,src=None))
print('frames',len(F))
raw=np.concatenate([packraw(locals_(np.array([f['P'][k] for f in F]))) for k in(0,1)])
d0=open('/tmp/duel/out/models/players/_humanoid/_humanoid.gla','rb').read();g=GLA(d0);nb=g.nb;f_=g.n;pool,idx=np.unique(raw,return_inverse=True);old=(g.oe-g.op)//14
d=bytearray(d0[:g.of+f_*nb*3]);d+=(idx.reshape(-1)+old).astype('<u4').view('u1').reshape(-1,4)[:,:3].tobytes();d+=bytes(-len(d)%4);st.pack_into('<i',d,88,len(d));d+=d0[g.op:]+pool.tobytes();st.pack_into('<i',d,76,f_+len(raw));st.pack_into('<i',d,96,len(d))
Path('/tmp/hx9/demo.gla').write_bytes(d);print('gla',f_,'+',len(raw))
# ---- script for the renderer
O=np.array([905.,415.,690.]);WD=np.array([np.cos(np.radians(240-90)),np.sin(np.radians(240-90))])   # where the camera stands, seen from the men
o=[l for l in open('/tmp/hx9/x0.txt').read().split('\n')[:40]];hd=[]
for l in o:
    if l.startswith('g2'):break
    hd.append(l)
S=hd[:];ss=[f['seg'] for f in F];cut=[i for i in range(len(F)) if i==0 or ss[i]!=ss[i-1]]+[len(F)]
def rot(v,a):c,s=np.cos(a),np.sin(a);return np.array([v[0]*c-v[1]*s,v[0]*s+v[1]*c])
fst=True
for a,b in zip(cut[:-1],cut[1:]):
    al=np.arctan2(WD[1],WD[0])-np.arctan2(F[a]['d'][1],F[a]['d'][0]);mid=np.array([(F[i]['o'][0]+F[i]['o'][1])/2 for i in range(a,b)]);m0=mid.mean(0);ms=gf(mid,12,axis=0);sep=gf([np.linalg.norm(F[i]['o'][0]-F[i]['o'][1]) for i in range(a,b)],14)
    def put(i):
        L=[]
        for k in(0,1):
            q=O[:2]+rot(F[i]['o'][k]-m0,al);yw=F[i]['y'][k]+np.degrees(al);p=raw_pose(i,k);c_=np.radians(yw+90);Rz_=np.array([[np.cos(c_),-np.sin(c_),0],[np.sin(c_),np.cos(c_),0],[0,0,1]]);bp=Rz_@bpt(p)+[q[0],q[1],O[2]];bd=Rz_@bdr(p);L.append((q,yw,f_+k*len(F)+i,bp,bd))
        return L
    def raw_pose(i,k):return F[i]['P'][k]
    def cam(i):
        c=O[:2]+rot(ms[i-a]-m0,al);D=104+.62*max(sep[i-a]-40,0);e=c+WD*D;return 'cam %.2f %.2f %.2f 4 %.2f 62'%(e[0],e[1],O[2]+16,np.degrees(np.arctan2(-WD[1],-WD[0]))),e
    L=put(a)
    if fst:
        for (q,yw,k,bp,bd),(m,s_),col in zip(L,(('mace_film','robed'),('pal_film','default')),('purple','red')):S+=['g2 %s %s %.2f %.2f %.2f %.2f %d'%(m,s_,*q,O[2],yw,k),'saber %.2f %.2f %.2f %.3f %.3f %.3f 38 %s ep3'%(*bp,*bd,col)]
        c,e=cam(a);S+=[c,'light %.1f %.1f %.1f 300 .75 .75 .85'%(*e,O[2]+60),'frames 20'];fst=False
    for j in range(6):
        for k,(q,yw,fr,bp,bd) in enumerate(L):S+=['pose %d %.2f %.2f %.2f %.2f %d'%(k,*q,O[2],yw,fr),'swd %d %.2f %.2f %.2f %.4f %.4f %.4f 38'%(k,*bp,*bd)]
        S+=[cam(a)[0],'frames 1']
    for i in range(a,b):
        for k,(q,yw,fr,bp,bd) in enumerate(put(i)):S+=['pose %d %.2f %.2f %.2f %.2f %d'%(k,*q,O[2],yw,fr),'swd %d %.2f %.2f %.2f %.4f %.4f %.4f 38'%(k,*bp,*bd)]
        S+=[cam(i)[0],'shot vid/OUT_%04d.ppm 1'%i]
open('/tmp/hx9/demo.txt','w').write('\n'.join(S)+'\n')
json.dump([dict(lab=f['lab'],who=f['who'],res=f.get('res',''),src=f['src'],seg=f['seg']) for f in F],open('/tmp/hx9/demo.json','w'))
