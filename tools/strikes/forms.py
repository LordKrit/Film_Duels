# forms: the way of fighting that belongs to the skeleton, not to the character. All forms run on the same time line as the general set
# (same lines, same moments of touch, same place where the blades meet), so any form can fight any other one. Angles in degrees, metres,
# a man's own view: x ahead, y to his left, z up. The numbers come from the footage (moc/style.txt) and from the guide (p. 58, 95-103, 130).
import numpy as np,sys
from scipy.spatial.transform import Rotation as Q
FACE=np.stack([[0,1,0],[-1,0,0],[0,0,1]],1).astype(float)
nzn=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
Rz=lambda a:Q.from_euler('z',np.radians(a)).as_matrix();Ry=lambda a:Q.from_euler('y',np.radians(a)).as_matrix();Rx=lambda a:Q.from_euler('x',np.radians(a)).as_matrix()
B3=lambda y,p,r=0:Rz(y)@Ry(p)@Rx(r)@FACE              # yaw (+ left), pitch (+ forward), roll (+ to his right)
SM=lambda t:t*t*t*(10-15*t+6*t*t);ss=lambda a,b,y:SM(np.clip((y-a)/(b-a),0,1))
BACK='1236';FORE='457'                                 # cuts from his left to the right, and from his right to the left
# one arm: guide p. 97-98 (hand from the middle of the shoulders, blade, chest)
ONE={'1':((.17,.29,.17),(-.95,.10,.28),46),'2':((.17,.31,.06),(-.98,.10,.12),50),'3':((.16,.28,.24),(-.90,.10,.42),42),'6':((.18,.30,-.04),(-.96,.20,.06),54),
     '4':((.30,-.38,.18),(-.95,-.10,.26),24),'5':((.31,-.41,.07),(-.98,-.12,.10),22),'7':((.28,-.38,.24),(-.90,-.10,.42),26),'8':((.20,-.34,.30),(-.97,-.04,.20),14)}
TWO={'1':((.19,.17,.21),(-.90,.30,.32),50),'2':((.20,.19,.12),(-.92,.36,.14),52),'3':((.18,.12,.29),(-.88,.24,.42),40),'6':((.18,.22,.00),(-.90,.42,.10),56),
     '4':((.01,-.35,.19),(-.93,-.18,.32),-66),'5':((.01,-.38,.06),(-.94,-.28,.18),-70),'7':((.06,-.28,.27),(-.88,-.24,.42),-50),'8':((.05,-.06,.45),(-.95,-.04,.32),-14)}
TIGHT={'1':((.25,.13,.15),(-.80,.42,.42),30),'2':((.26,.14,.07),(-.84,.48,.24),32),'3':((.23,.10,.23),(-.76,.34,.56),24),'6':((.24,.17,-.02),(-.84,.52,.14),36),
     '4':((.10,-.27,.15),(-.84,-.34,.42),-34),'5':((.10,-.29,.05),(-.87,-.42,.24),-36),'7':((.12,-.25,.20),(-.78,-.36,.52),-30),'8':((.12,-.08,.36),(-.88,-.06,.46),-10)}
STAFF={'1':((.29,.05,.05),(-.80,.50,.34),58),'2':((.30,.07,-.03),(-.82,.56,.12),62),'3':((.27,.04,.09),(-.70,.42,.58),52),'6':((.28,.09,-.11),(-.84,.52,-.10),64),
     '4':((.25,-.11,.05),(-.80,-.50,.34),-46),'5':((.25,-.13,-.04),(-.82,-.56,.12),-50),'7':((.24,-.09,.09),(-.70,-.42,.58),-42),'8':((.24,-.05,.20),(-.88,-.10,.46),-24)}
F={}
F['makashi']=dict(one=1,wu=ONE,dz=.035,sx=.92,sy=.60,top=.925,
    guard=dict(g=(.40,-.17,-.17),u=(.80,.20,.56),cy=42,cp=1,cr=0,py=34,pp=0,lh=(-.30,.13,-.48)),
    touch=dict(f=(52,7,0,40,4),b=(20,4,0,24,3),o=(32,6,0,30,4)),lhs=dict(f=(-.34,.14,-.45),b=(-.32,.17,-.42),o=(-.28,.30,-.28),w=(-.24,.26,-.36)),par=(38,1,0,30,0),lhp=(-.31,.14,-.47),lean=.35,k=1.)
F['djemso']=dict(one=0,wu=TWO,dz=.0,sx=1.06,sy=1.12,top=.90,
    guard=dict(g=(.25,-.15,-.17),u=(.16,-.10,.98),cy=-14,cp=4,cr=0,py=-6,pp=2,lh=None),
    touch=dict(f=(16,15,-4,16,8),b=(-12,13,4,-4,8),o=(4,17,0,8,9)),lhs={},par=None,lhp=None,lean=1.15,k=1.08)
F['soresu']=dict(one=0,wu=TIGHT,dz=.02,sx=.98,sy=1.0,top=.91,
    guard=dict(g=(.34,-.05,-.25),u=(.26,.06,.96),cy=8,cp=3,cr=0,py=10,pp=1,lh=None),
    touch=dict(f=(6,9,-3,4,5),b=(-4,8,3,6,5),o=(0,10,0,4,6)),lhs={},par=None,lhp=None,lean=.7,k=.94)
F['staff']=dict(one=0,wu=STAFF,dz=-.03,sx=1.02,sy=1.25,top=.885,
    guard=dict(g=(.33,-.02,-.20),u=(.45,.66,.60),cy=22,cp=10,cr=0,py=22,pp=6,lh=None),
    touch=dict(f=(64,10,-6,46,6),b=(-50,10,6,-26,6),o=(30,13,0,24,8)),lhs={},par=None,lhp=None,lean=1.,k=1.)
F['maul1']=dict(one=.5,wu=ONE,wu2=TWO,dz=-.045,sx=1.12,sy=1.35,top=.87,
    guard=dict(g=(.30,-.20,-.24),u=(.70,-.10,.70),cy=28,cp=14,cr=0,py=22,pp=8,lh=(.10,.34,-.26)),
    touch=dict(f=(30,15,-5,22,9),b=(4,14,5,10,9),o=(10,17,0,12,10)),lhs=dict(f=(-.22,.40,-.06),b=(-.24,.34,-.16),o=(-.20,.42,0.),w=(.06,.46,-.02)),par=(20,8,0,18,5),lhp=(-.10,.40,-.24),lean=1.2,k=1.1)
ONEHAND={'makashi':'12345678','maul1':'2567'}          # the lines he strikes with one hand
def stance(f,Fp,K):
    c=F[f];m=Fp.mean(0);return m+(Fp-m)*np.array([c['sx'],c['sy']]) if K not in('T','Q1','Q2','w','q','Zq','N1','N2') else Fp
def end(line,role):                                     # which blade of the staff: the right hand's end for cuts that come from his right
    return -1. if (line in BACK)==(role==0) else 1.
def fl(name,v,y):
    '''flourish on the way out. v: 0 or 1. hands from the shoulders, blade, chest turn, free hand'''
    G=F[name]['guard'];g1=np.array(G['g']);u1=nzn(np.array(G['u']));lh=G['lh'];c=lambda p:np.sin(np.pi*np.clip(p,0,1))
    if name=='makashi':
        if v==0:   # the salute: hilt to the chin, the blade upright, then cut away down to the right, and a small moulinet from the wrist
            a,b=ss(.05,.28,y),ss(.36,.52,y);d=ss(.56,.90,y);g=g1*(1-a)+np.array([.26,-.06,.02])*a;u=nzn(u1*(1-a)+np.array([.06,.0,1.])*a);g=g*(1-b)+np.array([.46,-.40,-.26])*b;u=nzn(u*(1-b)+np.array([.62,-.55,-.52])*b)
            if d>0:t=2*np.pi*d;w=c(d)**.5;q=Q.from_rotvec(np.array([0,1.,0])*t).apply(np.array([.62,-.55,-.52]));g=np.array([.46,-.40,-.26])*(1-d)+g1*d;u=nzn(q*(1-d)+u1*d+np.array([0,-.3,0])*w)
            yw=42-16*b*(1-d);l=np.array([-.30,.14,-.46])
        else:      # two moulinets, one outside and one inside of the arm
            p=ss(.06,.86,y)*2;a=np.radians(35+360*p);w=c(p/2)**.6;side=np.interp(p,[0,.5,1,1.5,2],[.2,-.36,0,.36,.2]);u=nzn(np.array([np.cos(a),side,np.sin(a)]));g=g1+np.array([.04,.02,.05])*w;yw=42+8*np.sin(np.pi*p);l=np.array([-.30,.16,-.46])
    elif name=='djemso':
        if v==0:   # the blade once round in front of the body from the wrist of the right hand, the left lets go and takes the hilt again
            p=ss(.08,.70,y);a=np.radians(80-360*p);w=c(p)**.6;u=nzn(np.array([np.cos(a),-.30*w-.1,np.sin(a)]));g=g1*(1-w)+np.array([.36,-.30,-.20])*w;yw=-14-10*w;l=None
        else:      # over the head, and down beside him
            p=ss(.06,.62,y);a=2*np.pi*p;w=c(p)**.6;u=nzn(np.array([np.sin(a)+.16*(1-w),-np.cos(a)*w-.1,.30+.68*(1-w)]));g=g1*(1-w)+np.array([.16,-.12,.34])*w;yw=-14+26*np.sin(a);l=None
    elif name=='soresu':
        if v==0:   # the blade back over the head, the left hand forward with two fingers: the opening stance of the third form
            a=ss(.10,.40,y)*(1-ss(.74,.97,y));g=g1*(1-a)+np.array([-.02,-.27,.27])*a;u=nzn(u1*(1-a)+np.array([.97,.14,.10])*a+np.array([0,-.5,.2])*c(a)*.4);yw=8-26*a;l=np.array([.52,.10,-.02])
        else:      # tight circles close to the body, one on each side
            p=ss(.06,.80,y)*2;a=np.radians(75-360*p);w=c(p/2)**.6;side=np.interp(p,[0,.45,1,1.5,2],[.06,.42,0,-.42,.06]);u=nzn(np.array([np.cos(a),side,np.sin(a)]));g=g1+np.array([.02,0,.05])*w;yw=8-14*np.sin(np.pi*p);l=None
    elif name=='staff':
        if v==0:   # one and a half turns in front of him, hand over hand, the hilt is the middle
            p=ss(.04,.88,y);a0=np.arctan2(u1[2],u1[1]);a=a0-2*np.pi*p*1.;w=c(p)**.4;u=nzn(np.array([u1[0]*(1-w)+.18*w,np.cos(a),np.sin(a)]));g=g1+np.array([.09,.02,.08])*w;yw=22-18*np.sin(2*np.pi*p);l=None
        else:      # beside him: a wheel on the right, a wheel on the left
            p=ss(.04,.90,y);a=np.radians(50-360*p*1.);w=c(p)**.5;side=.66*(1-w)+w*np.interp(p,[0,.5,1],[-.30,.05,.40]);u=nzn(np.array([np.cos(a),side,np.sin(a)]));u=nzn(u*w+u1*(1-w));g=g1+np.array([.06,-.10*np.cos(np.pi*p),.05])*w;yw=22-26*np.sin(2*np.pi*p);l=None
    else:
        if v==0:p=ss(.06,.60,y);a=np.radians(45-360*p);w=c(p)**.6;u=nzn(np.array([np.cos(a),-.42*w-.1*(1-w),np.sin(a)]));g=g1+np.array([.06,-.14,.03])*w;yw=28-24*w;l=np.array([.16,.40,-.14])
        else:p=ss(.06,.66,y);a=2*np.pi*p;w=c(p)**.6;u=nzn(np.array([np.cos(a),np.sin(a),.25])*w+u1*(1-w));g=g1*(1-w)+np.array([.10,-.14,.34])*w;yw=28-40*np.sin(a);l=np.array([.10,.44,.02])
    e=ss(.86,1.,y);return g*(1-e)+g1*e,nzn(u*(1-e)+u1*e),yw*(1-e)+G['cy']*e,l
def hold(name,ty,ph):
    '''they wait and read each other: (hand, blade, chest yaw pitch roll, hips yaw pitch, hips x y z, feet, toes, free hand)'''
    W=[(-.30,.16),(.28,-.13)];T=(62,-6)
    if name=='makashi':
        if ty==0:return (.02,-.28,.30),(.42,.24,.88) if ph==0 else (.55,.30,.78),40,-3,0,36,-2,(.0,0,.885),[(-.24,.10),(.24,-.08)],(72,-4),(-.20,.24,-.42)     # upright, the blade raised over the head, the other hand low behind him
        return (.44,-.24,-.34),(.80,-.30,-.52),34,2,0,30,0,(.0,0,.89),[(-.22,.09),(.22,-.07)],(74,-4),(-.18,.20,-.46)                                     # the blade low and to the side, quite at ease
    if name=='djemso':
        if ty==0:return (-.02,-.28,.04) if ph==0 else (.0,-.30,.06),(-.16,-.14,.98),-34,8,0,-22,4,(-.02,0,.80),[(-.34,.20),(.30,-.16)],(58,-10),None        # both hands at the right shoulder, ready to fall on him
        return (.16,-.30,-.40),(.55,-.35,-.76),-20,6,0,-10,3,(.0,0,.855),[(-.24,.16),(.24,-.14)],(56,-12),None
    if name=='soresu':
        if ty==0:return (-.03,-.28,.28),(.97,.16,.08) if ph==0 else (.96,.18,-.02),-20,3,0,-6,2,(-.05,0,.79),[(-.40,.18),(.34,-.14)],(66,-6),(.54,.10,-.03)
        return (.34,-.03,-.27),(.34,.05,.94),8,4,0,10,2,(.0,0,.86),W,T,None
    if name=='staff':
        if ty==0:return (.14,-.24,-.26),(-.52,-.62,.58) if ph==0 else (-.46,-.70,.54),34,16,-3,28,9,(-.04,0,.70),[(-.44,.26),(.36,-.22)],(64,-14),None         # low, the staff slanting behind him, the head forward
        return (.36,-.02,-.10),(.10,.96,.10),10,10,0,12,6,(.0,0,.76),[(-.34,.24),(.32,-.20)],(56,-16),None                                                # level across in front
    if ty==0:return (.06,-.40,-.16),(-.40,-.40,.82),32,22,-4,24,12,(-.04,0,.69),[(-.44,.24),(.34,-.20)],(66,-12),(.36,.20,-.12)
    return (.30,-.22,-.24),(.82,-.10,.56),26,16,0,20,9,(.0,0,.75),[(-.34,.22),(.30,-.18)],(60,-12),(.08,.36,-.28)
STRK=('s','h','d','k','p','q','u','l','i','j','w','b','c','t')
def restyle(fg,name,tg,w,two,con,beats,aux):
    c=F[name];G=c['guard'];APEX=fg.APEX;ks=fg.KEEP**.5;st=name=='staff';endv=aux['end'];rng=np.random.default_rng(3)
    Rg=B3(G['cy'],G['cp'],G['cr']);Rpg=B3(G['py'],G['pp']);ug=nzn(np.array(G['u']));T=len(two);NM=fg.NAMES
    allone=c['one']==1
    if allone:two[:]=0.
    aux['top'][:]=np.minimum(aux['top'],9);aux['top'][aux['top']<1.]=c['top']
    tg['root'][...,2]+=c['dz']*(w['root']>0)
    def lh(jj,p,A,v,wt=1.):
        if v is None:return
        tg['lh'][jj,p]=A@np.array(v);w['lh'][jj,p]=max(w['lh'][jj,p],wt)
    prev=None
    for k,b in enumerate(beats):
        K=b['kind'];_=b['_'];t0,t1=b['t0'],b['t1'];n=t1-t0;line=b['line'];pm=_['pm'];strike=K in STRK
        for role in(0,1):
            p=b['att'] if role==0 else 1-b['att'];O=fg.OWN(role);A=fg.Rz(pm(1.)[1])@O
            gl=lambda:A.T@tg['g'][t1,p];ul=lambda:A.T@tg['u'][t1,p]
            if b.get('film'):continue             # out of the film: as it was
            if K in('G','C','A') or K=='X':      # his own guard
                Rc0=fg.Rz(pm(1.)[1])@fg.gq['Rc'][role];rel=fg.gq['Rc'][role].T@O@Rg
                if K!='X':
                    for jj in range(t0+1,t1+1):
                        if w['Rc'][jj,p]>0:tg['Rc'][jj,p]=tg['Rc'][jj,p]@rel
                        if w['Rp'][jj,p]>0:tg['Rp'][jj,p]=tg['Rp'][jj,p]@(fg.gq['Rp'][role].T@O@Rpg)
                    tg['g'][t1,p]=A@np.array(G['g']);tg['u'][t1,p]=A@ug
                    if K=='A' and w['u'][t0+n//2,p]>0:Am=fg.Rz(pm(.5)[1])@O;tg['g'][t0+n//2,p]=Am@np.array(G['g']);tg['u'][t0+n//2,p]=Am@ug
                    if K=='G':                    # the way back: the recoil keys fall away for the staff, which only turns on
                        for jj in range(t0+1,t1):
                            if w['u'][jj,p]>0 and st:w['u'][jj,p]=w['g'][jj,p]=0
                else:
                    v=0 if b['how'][role] in('M1','S1') else 1
                    for jj in range(t0+1,t1+1):
                        on=w['u'][jj,p]>0;y=(jj-t0)/n
                        if not on:continue
                        g,u,yw,l=fl(name,v,y);tg['g'][jj,p]=A@g;tg['u'][jj,p]=A@u;w['u'][jj,p]=max(w['u'][jj,p],1.4)
                        if w['Rc'][jj,p]>0:tg['Rc'][jj,p]=A@B3(yw,G['cp']);w['Rc'][jj,p]=max(w['Rc'][jj,p],.5)
                        if l is not None and jj%3==0:lh(jj,p,A,l,.5);
                        if not allone and l is not None or name=='djemso' and v==0 and .12<y<.66:two[jj,p]=0.
                    tg['Rp'][t1,p]=A@Rpg
                if G['lh'] is not None:two[max(t0,t1-6):t1+1,p]=0.;lh(t1,p,A,G['lh']);lh(t0+n//2,p,A,G['lh'],.4)
                continue
            if K in('H1','H2','E1','E2'):
                ty,r_=b['how'];s=role==r_ or K[0]=='E';h=hold(name,(ty if s else 1),0 if K[1]=='1' else 1);g,u,cy,cp,cr,py,pp,rt,ft,to,l=h
                tg['g'][t1,p]=A@np.array(g);tg['u'][t1,p]=A@nzn(np.array(u));tg['Rc'][t1,p]=A@B3(cy,cp,cr);tg['Rp'][t1,p]=A@B3(py,pp)
                r0=tg['root'][t1,p].copy();tg['root'][t1,p,2]=rt[2]
                for jj in range(t0+1,t1):
                    if w['Rc'][jj,p]>0:tg['Rc'][jj,p]=A@Ry(rng.uniform(-3,3))@B3(cy,cp,cr)
                two[t0+n//2:t1+1,p]=0. if l is not None else 1.;w['lh'][t0+1:t1+1,p]=0
                if l is not None:lh(t1,p,A,l);lh(t0+n//2,p,A,l,.4)
                continue
            if K[0]=='K' and not st:              # walking back and after him: upright, in his own guard, the blade a little further out
                me=role==_['who'];od=K in('K1','K3');dz={'makashi':.858,'djemso':.825,'soresu':.835,'maul1':.785}[name]
                g=np.array(G['g'])+([.08,.0,.03] if me else [.03,0,.0]);u=nzn(ug+np.array([.55,0,-.1]) if me else ug+np.array([.25,0,0]));yw=G['cy']*.8+(7 if od else -5)
                tg['g'][t1,p]=A@g;tg['u'][t1,p]=A@u;tg['Rc'][t1,p]=A@B3(yw,G['cp']+(5 if me else 7),2 if od else -2);tg['Rp'][t1,p]=A@B3(G['py']*.7+(-6 if od else 8),3)
                for jj in range(t0+1,t1):
                    if w['Rc'][jj,p]>0:w['Rc'][jj,p]=0
                tg['root'][t1,p,2]=dz;w['lh'][t0+1:t1+1,p]=0
                if G['lh'] is None:two[t0+n//2:t1+1,p]=1.
                else:two[t0+n//2:t1+1,p]=0.;lh(t1,p,A,G['lh'])
                continue
            if strike and role==0:
                one=line in ONEHAND.get(name,'');kd='o' if line=='8' else 'b' if line in BACK else 'f';cy,cp,cr,py,pp=c['touch'][kd]
                g=gl();u=ul();ta=np.degrees(np.arctan2(*((O.T@fg.cq['Rc'][NM.index(line),0])[:2,1][::-1]*-1)))
                if K not in('h','d') or True:tg['Rc'][t1,p]=A@B3(cy,cp+(8 if K=='k' else 0),cr);tg['Rp'][t1,p]=A@B3(py,pp)
                if st:
                    e=end(line,0);g=g-u*.10;endv[t1,p]=e
                tg['g'][t1,p]=A@g
                if one:
                    two[max(0,t1-int(n*.55)):t1+1,p]=0.;lh(t1,p,A,c['lhs'][kd]);lh(t1-APEX,p,A,c['lhs']['w'],.5)
                elif not allone:two[t0+n//2:t1+1,p]=1.
                W=(c['wu'] if one or 'wu2' not in c else c['wu2'])[line];ev=_['ev'];near=_['near'];amt=c['k']*(1.20 if b['press'] else .99 if near else 1.12)
                gW=np.array(W[0])+[.05,0,0];uW=nzn(np.array(W[1]));yw=W[2]*(1. if one else .62+.5*amt);gW=g+(gW-g)*min(amt,1.28);uW=Q.from_rotvec(nzn(np.cross(u,uW))*np.arccos(np.clip(u@uW,-1,1))*min(1.,.35+.65*amt)).apply(u)
                ax=np.cross(uW,u);an=np.arctan2(np.linalg.norm(ax),uW@u);ax=nzn(ax);RcW=B3(yw,(-14 if line in'148' else -8)*c['lean'],-np.sign(yw)*(9 if line!='8' else 3)*c['lean']);RpW=B3(yw*.62,0);RcC=B3(cy,cp,cr);RpC=B3(py,pp)
                out=nzn(np.array([.6,(gW[1]+g[1]),.35]));fg_=lambda e:gW+(g-gW)*e+out*(.07 if one or st else .10)*np.sin(np.pi*e);fu=lambda e:Q.from_rotvec(ax*an*e).apply(uW)
                ml=lambda X,Y,e:(Q.from_rotvec((Q.from_matrix(Y)*Q.from_matrix(X).inv()).as_rotvec()*e)*Q.from_matrix(X)).as_matrix()
                m2=APEX;tw_=n-m2;ci=int(n*.46);lg=lambda x,cc,w_:1/(1+np.exp(-(x-cc)/w_));nm=lambda x,cc,w_,x0:(lg(x,cc,w_)-lg(x0,cc,w_))/(lg(0,cc,w_)-lg(x0,cc,w_))
                for q_ in range(ci-tw_,m2):
                    jj=t0+tw_+q_;x_=q_-m2;e=0. if q_<=0 else (ks**(m2-q_)-ks**m2)/(1-ks**m2);Aj=fg.Rz(pm((jj-t0)/n)[1])@O;u_=fu(e)
                    sd=b['side'];ln=Rx(-9*sd[0]*np.sin(np.pi*max(0,q_/m2))) if sd and sd[1]==0 else np.eye(3)
                    tg['g'][jj,p]=Aj@fg_(e);tg['u'][jj,p]=Aj@(u_*(endv[t1,p] if st else 1.));tg['Rc'][jj,p]=Aj@ln@ml(RcW,RcC,nm(x_,-4.5,2.1,ci-n));tg['Rp'][jj,p]=Aj@ml(RpW,RpC,nm(x_,-6.5,2.3,ci-n));endv[jj,p]=endv[t1,p]
                if st:tg['u'][t1,p]=A@(u*endv[t1,p])
                continue
            if strike and role==1 and K in('s','k','h'):       # the parry
                g=gl();u=ul()
                if st:
                    e=end(line,1);endv[t1,p]=e;g=g-u*.10;tg['g'][t1,p]=A@g
                    for jj in range(t0+1,t1+1):
                        if w['u'][jj,p]>0:tg['u'][jj,p]*=e;tg['g'][jj,p]-=0
                    two[t0+n//2:t1+1,p]=1.
                    if K in('k',):two[t0+n//2:t1+1,p]=1.
                if c['par']:
                    cy,cp,cr,py,pp=c['par'];ha=np.degrees(np.arctan2(g[1],max(g[0],.15)));cy=np.clip(cy,ha-22,ha+62)
                    if K!='k':
                        tg['Rc'][t1,p]=A@B3(cy,cp,cr);tg['Rp'][t1,p]=A@B3(py,pp)
                        for jj in range(t0+1,t1):
                            if w['Rc'][jj,p]>0:tg['Rc'][jj,p]=fg.Rz(pm((jj-t0)/n)[1])@O@B3(cy,cp,cr)
                    if allone or line in'2468':two[t0+n//2:t1+1,p]=0.;lh(t1,p,A,c['lhp'])
                elif not st:
                    dy,dp={'djemso':(0,3),'soresu':(0,0)}[name];tg['Rc'][t1,p]=A@(Rz(dy)@Ry(dp)@(A.T@tg['Rc'][t1,p]))
                    if two[t1,p]>.3:two[t0+n//2:t1+1,p]=1.
                continue
            # everything else keeps its own pose; only the hands and the staff differ
            if K=='Y':
                import aggr;mv=b['mv'];S_=aggr.S[mv[0]];tc=w['lh'][t1,p]>0
                if allone and not tc:lh(t1,p,A,c['lhp'])
                if st and mv[1] in S_.get('con',()):tg['g'][t1,p]=tg['g'][t1,p]-tg['u'][t1,p]*.10
                if not allone:two[(t0+n//2):t1+1,p]=0. if tc else 1.
                continue
            if allone and w['lh'][t1,p]==0:lh(t1,p,A,c['lhp'] if K!='T' else (.02,.5,.2))
            if st:
                u=ul();g=gl()
                if K in('L','Q1','Q2','P1','P2'):two[t0+n//2:t1+1,p]=1.;tg['g'][t1,p]=A@(g-u*(.10 if K=='L' else .04))
                elif K in('T','F1'):two[t0+n//2:t1+1,p]=0.
                else:
                    if w['lh'][t1,p]>0 and K not in('Vl','l','u','Vu','b','Vb'):w['lh'][t0+1:t1+1,p]=0
                    two[t0+n//2:t1+1,p]=1. if K not in('l','Vl','b','Vb') else 0.
                    if K[0]=='K':
                        lead=role==_['who'];tg['g'][t1,p]=A@np.array([.34,-.02,-.18]);tg['u'][t1,p]=A@nzn(np.array([.42,.70,.44] if lead else [.50,.62,.60]))
                    elif K in('u','Vu'):tg['g'][t1,p]=A@np.array([.26,-.04,-.30]);tg['u'][t1,p]=A@nzn(np.array([.30,-.94,.05]))
                    elif K in('c','Vc','t','Vt'):pass
                    elif K in('i','Vi','j','Vj','w','Vw','N1','N2','d','D'):tg['g'][t1,p]=A@np.array([.30,-.04,-.14]);tg['u'][t1,p]=A@nzn(np.array([.20,.50 if b['att'] else -.50,.84]))
            elif not allone and name=='maul1' and K[0] in'KNiVw':
                pass
