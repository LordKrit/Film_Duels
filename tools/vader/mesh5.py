# mesh5.py: film motion for every move. for each stretch between two fixed poses the best fitting piece of captured Vader motion is found,
# stretched to the time the game gives and pinned to the two poses. out: /tmp/vs/mesh_{w}.pkl  frame -> (g,u,yaw,lean), local axes, metres
import sys,pickle,numpy as np,collections;from scipy.spatial.transform import Rotation as R
import base as BA
TB=[l.split() for l in BA.table()];nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
LIB=pickle.load(open('/tmp/vs/caplib.pkl','rb'))
q=LIB['lunge'];s=4                                               # the jump behind his back at the start was not readable
for k in('g','u','yaw','lean','t'):q[k]=q[k][s:]
q['hit']=q['hit']-s
LS=float(sys.argv[2]) if __name__=='__main__' and len(sys.argv)>2 else 1.7
GUARD=(np.array([.35,.03,-.25]),nz(np.array([.72,.40,.57])),41.)
def fr(kinds):return [(a[0],)+tuple(int(x) for x in a[1:8]) for a in TB if a[0] in kinds and len(a)>=8]
def arc(a,b):
    ax=np.cross(a,b);n=np.linalg.norm(ax);an=np.arctan2(n,np.clip(a@b,-1,1));ax=ax/n if n>1e-5 else np.array([0,0,1.]);return ax*an
ang=lambda A,b:np.degrees(np.arccos(np.clip(A@b,-1,1)))
SM=lambda x:x*x*(3-2*x)
class M:
    def __init__(s,w,src='/tmp/fg5/v%d_p4.npz'):
        v=np.load(src%w);E=v['E'];s.g=np.einsum('nij,nj->ni',E,v['g']-v['sm']);s.u=np.einsum('nij,nj->ni',E,v['u']);s.y=(v['y']+180)%360-180;s.ln=v['LN'];s.cut=v['cut'];s.sty=v['sty'];s.tb=set(v['tb'].tolist());s.w=w
    def st(s,i):return s.g[i],s.u[i],s.y[i],s.ln[i]
    def find(s,A,B,n,kind,two,vel=None,top=400,need=0.):
        C=[]
        for nm,q in LIB.items():
            if bool(q['two'])!=bool(two):continue
            if kind=='wait' and nm!='guard':continue
            T=len(q['g']);lo=max(3,int(np.ceil(n*.62)));hi=int(n*1.65)
            sg=np.linalg.norm(q['g']-A[0],axis=1)/.14;su=ang(q['u'],A[1])/42;sy=np.abs(q['yaw']-A[2])/38
            eg=np.linalg.norm(q['g']-B[0],axis=1)/.14;eu=ang(q['u'],B[1])/36;ey=np.abs(q['yaw']-B[2])/38
            S=sg**2+su**2+sy**2;X=eg**2+eu**2+ey**2;h=np.array(q['hit'],float)
            hd=np.array([np.abs(h-j).min() if len(h) else 9. for j in range(T)])
            for L in range(lo,min(hi,T-1)+1):
                i=np.arange(0,T-L);c=S[i]+X[i+L]+(3*np.log(L/n))**2
                if kind=='strike':c=c+np.minimum(hd[i+L]/2.5,2.)**2*.5;
                if kind=='strike' and len(h):                                                      # no other blow in the middle of it
                    for k in h:c=c+1.6*((i+2.5<k)&(k<i+L-2.5))
                if kind=='parry':c=c+np.minimum(hd[i+L]/4,1.)**2*.4
                for j in np.argsort(c)[:(8 if kind=='strike' else 3)]:C.append((c[j],nm,int(i[j]),L))
        C.sort(key=lambda c:c[0]);best=None
        for c,nm,i,L in C[:top]:
            r=s.warp(LIB[nm],i,L,A,B,n);d=0.
            if vel is not None:
                tp=r[0]+r[1]*.81;vv=tp[-1]-tp[-3];co=vv@vel/max(np.linalg.norm(vv)*np.linalg.norm(vel),1e-6);d+=max(0,.55-co)*5
                if co<.15:continue
            if kind=='strike':                                                         # a blow is a blow: he draws back, it travels, it lands with speed
                tp=r[0]+r[1]*.81;sp_=np.linalg.norm(np.diff(tp,axis=0),axis=1);la=sp_[-2:].mean()*30;fl=.55 if two else 1.
                if sp_.sum()<need*.78 or la<8.6*fl or sp_.max()*30<10.5*fl:continue
                d+=max(0,need-sp_.sum())*1.5+max(0,11.5*fl-la)*.6
                if best is not None and c+d>best[0]:continue
            p=np.linalg.norm(np.diff(r[0],axis=0),axis=1).sum();dr=np.linalg.norm(B[0]-A[0]);w_=np.degrees(np.arccos(np.clip((r[1][1:]*r[1][:-1]).sum(1),-1,1)))
            d+=max(0,w_.max()-44)*.12+max(0,np.linalg.norm(np.diff(r[0],axis=0),axis=1).max()*30-5.)*1.                   # nothing faster than the film itself
            if kind=='parry':d+=2.2*max(0,p-dr-.12)/.15+max(0,w_.sum()-ang(B[1][None],A[1])[0]-35)/45
            rr=r[0]-r[1]*.1;y=np.radians(r[2]);sR=np.c_[.16*np.sin(y),-.16*np.cos(y),0*y];d+=(np.maximum(np.linalg.norm(rr-sR,axis=1)-.53,0)).max()*25
            # through his own trunk or helmet?
            for z0,ra in((-.45,.16),(-.25,.16),(-.05,.15),(.12,.13),(.25,.15)):
                cc=np.array([0,0,z0])-r[0];sp=np.clip((cc*r[1]).sum(1),.12,.81);d+=np.maximum(ra-np.linalg.norm(r[1]*sp[:,None]-cc,axis=1),0).max()*14
            if best is None or c+d<best[0]:best=(c+d,nm,i,L,r)
        return best
    def warp(s,q,i,L,A,B,n):
        t=i+np.linspace(0,L,n+1);T=np.arange(len(q['g']));I=lambda v:np.stack([np.interp(t,T,v[:,k]) for k in range(3)],1);g=I(q['g']);u=nz(I(q['u']));y=np.interp(t,T,q['yaw']);l=np.interp(t,T,q['lean']);k=SM(np.linspace(0,1,n+1))[:,None]
        g=g+(A[0]-g[0])*(1-k)+(B[0]-g[-1])*k;r0=arc(u[0],A[1]);r1=arc(u[-1],B[1]);u=R.from_rotvec(r0*(1-k)+r1*k).apply(u)
        k=k[:,0];y=y+(A[2]-y[0])*(1-k)+(B[2]-y[-1])*k;l=l+(A[3]-l[0])*(1-k)+(B[3]-l[-1])*k;return g,nz(u),y,l
def run(w,lim=9.,verbose=1):
    m=M(w);out={};log=[];G=(GUARD[0],GUARD[1],GUARD[2],1.)
    def put(a,n,r,kind,b):
        for k in range(1,n):out[a+k]=(r[0][k],r[1][k],r[2][k],r[3][k])
        log.append((kind,b[1],b[2],b[3],a,a+n,b[0]))
    ok=lambda a,b:m.sty[a+1:b].min()>.5 and not m.cut[a+1:b+1].any() if b>a+1 else False
    miss=[]
    def go(kind,a,b,A,B,two=False,vel=None,tag=''):
        nd=0.
        if kind=='strike':q_=m.g[a:b+1]+m.u[a:b+1]*.81;nd=np.linalg.norm(np.diff(q_,axis=0),axis=1).sum()
        n=b-a
        if n<4 or not ok(a,b):miss.append((tag,'other form or too short',a,b));return
        f=m.find(A,B,n,kind,two,vel,need=nd,top=700 if kind=='strike' else 40)
        if f is None or f[0]>(lim*LS if kind=='strike' else lim):miss.append((tag,'no film piece' if f is None else 'far %.1f'%f[0],a,b));return
        put(a,n,f[4],tag,f)
    for k,ln,fm,sw,who,a,t,e in fr(('strike','stepl','stepr','sidel','sider','press','riposte','answer','parry','dodge','land')):
        mine=who==w or k in('dodge','land') and who==w;two=k=='press';A=m.st(a) if a in m.tb else (G if fm==-1 or k in('dodge','land') else m.st(a));B=m.st(t)
        if mine or k in('dodge','land') and who==w:
            tp=m.g+m.u*.81;go('strike',a,t,A,B,two,tp[t]-tp[t-2],k)
        else:
            if fm==-1 and k not in('dodge','land'):
                s_=max(a,t-9);go('wait',a,s_,A,G,False,None,'wait') if s_-a>=4 else 0;go('parry',s_,t,G if s_>a else A,B,two,None,'parry')
            else:go('parry',a,t,A,B,two,None,'parry')
    for k,ln,fm,sw,who,a,t,e in fr(('out',)):
        a_=t if t in m.tb else a;go('back',a_,e-1,m.st(a_),G,False,None,'back to guard');
    for k,ln,fm,sw,who,a,t,e in fr(('hold','strafe','circle','stance')):
        s0=a+(6 if k=='stance' else 1)
        if e-s0>=8:
            for x in range(s0,e,60):
                y=min(x+60,e);y=e if e-y<12 else y
                if y-x>=6:go('wait',x,y,G,G,False,None,k)
                if y==e:break
    for k,ln,fm,sw,who,a,t,e in fr(('exit',)):
        if e-a>9:go('back',a,min(a+16,e),m.st(a),G,False,None,'exit')
    pickle.dump((out,log),open(f'/tmp/vs/mesh_{w}.pkl','wb'));C=collections.Counter(x[0] for x in log);D=collections.Counter(x[0] for x in miss)
    print('role',w,'frames with film motion',len(out));[print('   %-14s found %3d  not %3d'%(k,C[k],D[k]),dict(collections.Counter(x[1] for x in log if x[0]==k)),dict(collections.Counter(x[1].split()[0] for x in miss if x[0]==k))) for k in sorted(set(C)|set(D))]
if __name__=='__main__':
    for w in(0,1):run(w,float(sys.argv[1]) if len(sys.argv)>1 else 9.)
