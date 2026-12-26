# new strikes: from any touch to any other, for the man who strikes and the man who answers. 60 samples a second.
import sys,json,os;from canon import *;from scipy.ndimage import gaussian_filter1d as gf
cz=dict(np.load('canon.npz'));cz['FT']=cz['FT'].copy();cz['FT'][:,0,0,0]+=.14;cz['FT'][:,1,0,0]-=.10;NAMES=[str(n) for n in cz['names']];CP={k:cz[k] for k in KEYS};LEN={'4':9,'1':9,'2':9,'3':10,'5':9,'6':10,'7':10,'8':11}
LEADA={n:1 for n in '12345678'};LEADD=dict(LEADA)     # right foot in front, always
Rz=lambda t:np.array([[np.cos(t),-np.sin(t),0],[np.sin(t),np.cos(t),0],[0,0,1.]])
cq={k:np.array(v) for k,v in joints({k:jnp.array(CP[k]) for k in KEYS}).items()}
# the chest goes with the hands (guide p. 71: chest = angle of the hand - 40): the man who parries low or on his right was turned away from his own hands
for n_,(yc,yp) in {'2':(-46,-20),'3':(-40,-30),'6':(-58,-30),'1':(-14,0),'5':(-10,0)}.items():
    i_=NAMES.index(n_);cq['Rc'][i_,1]=Rz(np.radians(yc))@cq['Rc'][i_,1];cq['Rp'][i_,1]=Rz(np.radians(yp))@cq['Rp'][i_,1]
# ---- how real bodies wind up for each line (only the shape: chest, hips, hands and blade seen from the shoulders)
REF={}
for i,n in enumerate(NAMES):
    if n in NEW:n0=NEW[n]['base']
    else:n0=n
    T,f,att=SRC[n0];z,a0=load(T);m,R0=pairframe(z,f-a0,att);w,c=WIND[n0];o={}
    for who,p in((0,att),(1,1-att)):
        s=slice(w-a0,c-a0+1);Rp=z['Rp'][s,p];Rc=z['Rc'][s,p];g=z['g'][s,p]-z['sm'][s,p];u=z['u'][s,p];l=np.exp(z['p_len'][p])*np.array([.185,.105,.50,.285,.255,.42,.41,.17]);k=(L[3]+L[4])/(l[3]+l[4])
        o[who]=dict(Rp=R0@Rp,Rc=R0@Rc,g=g@R0.T*k,u=u@R0.T)
        # end exactly in the designed touch: spread the difference over the way
        x=np.linspace(0,1,len(g))[:,None]**1.5
        for kk,cn in(('g',cq['g'][i,who]-cq['sm'][i,who]),('u',cq['u'][i,who])):o[who][kk]=o[who][kk]+(cn-o[who][kk][-1])*x
        o[who]['u']=nzn(o[who]['u'])
        for kk in('Rp','Rc'):d=Q.from_matrix(cq[kk][i,who])*Q.from_matrix(o[who][kk][-1]).inv();o[who][kk]=(Q.from_rotvec(d.as_rotvec()*x)*Q.from_matrix(o[who][kk])).as_matrix()
    tip=o[0]['g']+o[0]['u'];s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(tip,axis=0),axis=1))];o['s']=s_/s_[-1];v=tip[-1]-tip[max(0,len(tip)-7)];o['cut']=v/np.linalg.norm(v);REF[n]=o
# ---- designed wind-ups of the striker, seen along his line of attack: hands from the shoulders, blade, chest turn, chest lean (side, forward)
LAT=lambda n:{'1':-1,'2':-1,'3':-1,'6':-1,'4':1,'5':1,'7':1,'8':0}[n]
Ry=lambda a:Q.from_euler('y',np.radians(a)).as_matrix();Rx=lambda a:Q.from_euler('x',np.radians(a)).as_matrix()
for i,n in enumerate(NAMES):
    lo=n in'367';cq['Rc'][i,0]=Ry(20 if lo else 17)@Rx(-5*LAT(n))@Rz(np.radians(9*LAT(n)))@cq['Rc'][i,0];cq['Rc'][i,1]=Ry(-4 if lo else 7)@Rx(7*LAT(n))@Rz(np.radians(-6*LAT(n)))@cq['Rc'][i,1]
# eighth version: the blade goes right behind him, hands and chest from the guide's pose table (p. 97-98, frame -3), two hands
WU={'1':((.20,.17,.18),(-.88,.42,.22),40),'2':((.21,.18,.12),(-.90,.42,.12),40),'3':((.18,.12,.27),(-.86,.34,.40),30),'6':((.18,.22,.00),(-.88,.46,.10),48),
    '4':((.02,-.31,.17),(-.92,-.24,.28),-48),'5':((.02,-.33,.07),(-.93,-.32,.14),-50),'7':((.06,-.28,.22),(-.86,-.28,.42),-42),'8':((.08,-.06,.41),(-.93,-.05,.34),-14)}
APEX=8;KEEP=.75      # samples from the furthest point to the touch; share of the turn that is left from frame to frame (guide .70; the game blends frames in a straight line, more would shrink the hand)
FACE=np.stack([[0,1,0],[-1,0,0],[0,0,1]],1).astype(float)
def arcs(n,i,k=1.,g1=None,u1=None):
    'poses of hands, blade, chest, hips for progress 0 (wound up) to 1 (touch)'
    gW,uW,yw=WU[n];gW=np.array(gW)+[.06,0,0];uW=nzn(np.array(uW));gC=cq['g'][i,0]-cq['sm'][i,0] if g1 is None else g1;uC=cq['u'][i,0] if u1 is None else u1;gW=gC+(gW-gC)*k;uW=Q.from_rotvec(nzn(np.cross(uC,uW))*np.arccos(np.clip(uC@uW,-1,1))*(.35+.65*k)).apply(uC);yw=yw*(.62+.50*k);ax=np.cross(uW,uC);an=np.arctan2(np.linalg.norm(ax),uW@uC);ax=nzn(ax);RcW=Rz(np.radians(yw))@Ry(-14 if n in'148' else -8)@Rx(-np.sign(yw)*(11 if n!='8' else 3))@FACE;RpW=Rz(np.radians(yw*.60))@FACE;RcC=cq['Rc'][i,0];RpC=cq['Rp'][i,0];out=nzn(np.array([.6,(gW[1]+gC[1]),.35]))
    f=lambda A,B,e:(Q.from_rotvec((Q.from_matrix(B)*Q.from_matrix(A).inv()).as_rotvec()*e)*Q.from_matrix(A)).as_matrix()
    return (lambda e:gW+(gC-gW)*e+out*.10*np.sin(np.pi*e)),(lambda e:Q.from_rotvec(ax*an*e).apply(uW)),(lambda e:f(RcW,RcC,e)),(lambda e:f(RpW,RpC,e))
for i,n in enumerate(NAMES):
    fu=arcs(n,i)[1];tp=[arcs(n,i)[0](e)+fu(e) for e in(.9,1.)];v=tp[1]-tp[0];REF[n]['cut']=v/np.linalg.norm(v)
# ---- guard
def guard(y1=16,y2=10):
    p={k:np.zeros((2,)+CP[k].shape[2:]) for k in KEYS}
    for w,(x,yaw) in enumerate(((-.98,0.),(.98,np.pi))):
        R=Rz(yaw);Rb=R@Rz(np.radians(y1));face=np.stack([[0,1,0],[-1,0,0],[0,0,1]],1).astype(float)   # columns: his left, his back, up when he looks along x
        Rp=Rb@face;Rc=R@Rz(np.radians(y2))@face;p['root'][w]=[x,0,.86];p['Rp'][w]=np.r_[Rp[:,0],Rp[:,1]];p['Rc'][w]=np.r_[Rc[:,0],Rc[:,1]];p['u'][w]=R@nzn(np.array([.50,.10,.86]))
        p['grip'][w]=R@np.array([.06,0,.03]);p['d'][w]=(R@np.array([[.25,.45,-.85],[.45,-.35,-.8],[.75,-.45,.1],[.7,.4,.2],[.5,.12,-.85],[-.1,-.2,-.97],[.0,.05,-1],[-.35,-.05,-.93],[.95,.1,-.1],[.6,-.7,-.1]]).T).T
    return p
GP=guard();gq={k:np.array(v) for k,v in joints({k:jnp.array(GP[k]) for k in KEYS}).items()};GPg=np.array([[.36,-.02,-.33],[-.36,.02,-.33]]) # hands from the shoulders
GF=np.array([[[-1.22,.15],[-.72,-.13]],[[1.22,-.15],[.72,.13]]]);GT=np.array([[58,-8],[238,172.]])
SP=guard(-24,-16);sq={k:np.array(v) for k,v in joints({k:jnp.array(SP[k]) for k in KEYS}).items()};SF=np.array([[[-.72,.13],[-1.22,-.15]],[[.72,-.13],[1.22,.15]]]);ST_=np.array([[8,-58],[188,122.]])
# ---- the walk through all beats:  ('G',) guard, ('s',line,swap) strike, ('h',line) strike that lands
def euler(names,seed=3):
    """every line into every other, once with the same man striking and once with the other"""
    rng=np.random.default_rng(seed);E={a:[(b,s) for b in names for s in(0,1)] for a in names}
    for a in E:rng.shuffle(E[a])
    st=[('8',None)];out=[]
    while st:
        v,e=st[-1]
        if E[v]:b,s=E[v].pop();b=str(b);st.append((b,int(s)))
        else:out.append(st.pop())
    out=out[::-1];return out      # first is the start, each next (line, swap)
EVK='ulijwbct'                                                   # b bends right back, c crouches and turns under it, t leaps away turning
EV={'b':'145','c':'1425','t':'3678','u':'1425','l':'148','i':'837','j':'376','w':'256'}      # duck, lean back, side slip, leap over, spin away: against which lines
RIP={'b1':'5','b4':'2','b5':'4','b8':'7','c1':'6','c4':'3','c2':'3','c5':'6','t3':'8','t6':'8','t7':'4','t8':'1','u1':'5','u4':'5','u2':'4','u5':'7','l1':'5','l4':'5','l8':'7','i8':'4','i3':'4','i7':'1','j3':'8','j7':'8','j6':'8','w2':'1','w5':'4','w6':'1','p2':'1','p5':'4','p6':'8','q1':'2','q4':'5','q8':'4'}
PA={'p':'256','q':'148'}      # other parries: the blade hanging from one hand, and the blade behind the back   # the answer out of it
OWN=lambda role:Rz(np.pi*role)
def body(role,g,u,cy,cp,cr,py,pp,rt,feet,to,lh=None,tw=1.,turn=0.,fz=(0.,0.)):
    '''a pose in the man's own view (x ahead, y to his left), angles in degrees, pitch forward. Feet and hips from the guard's place'''
    A=OWN(role)@Rz(np.radians(turn));R_=lambda y,p,r=0:A@Rz(np.radians(y))@Q.from_euler('y',np.radians(p)).as_matrix()@Q.from_euler('x',np.radians(r)).as_matrix()@FACE
    c=OWN(role)@np.array([-.98,0,0]);r0=c+A@np.array([rt[0],rt[1],0])+[0,0,rt[2]];F=np.array([(c+A@np.array([f[0],f[1],0]))[:2] for f in feet]);TT=np.degrees(np.pi*role)+turn+np.array(to,float)
    return dict(g=np.array(g)@A.T,u=nzn(np.array(u,float))@A.T,Rp=R_(py,pp),Rc=R_(cy,cp,cr),root=r0,F=F,TT=TT,tw=tw,lh=None if lh is None else np.array(lh)@A.T,fz=fz)
def script(role,sp,asdict=False):
    '''a key pose of aggr.py: the feet are given from the hips, and turn with the body'''
    gr=None
    if FORM is not None:import forms;gr=forms.F[FORM]['guard']
    g,u,lh=sp['g'],sp['u'],sp['lh']
    if g is None:
        g,u=(gr['g'],gr['u']) if gr else ((.36,-.02,-.33),(.50,.10,.86))
        if gr and lh is None:lh=gr['lh']
    t=sp['turn'];x,y,z=sp['at'];b=body(role,g,u,*sp['ch'],*sp['hp'],(0,0,z),[(0,0),(0,0)],sp['to'],lh=lh,tw=1. if lh is None else 0.,turn=t,fz=sp['fz']);c=OWN(role)@np.array([-.98+x,y,0]);A=OWN(role)@Rz(np.radians(t));b['root']=c+[0,0,z];b['F']=np.array([(c+A@np.array([f[0],f[1],0]))[:2] for f in sp['ft']])
    return b if asdict else tuple(b[z_] for z_ in('g','u','Rp','Rc','root','F','TT','tw','lh','fz'))
G_F=[(-.24,.15),(.26,-.13)];G_T=(58,-8)          # the guard's feet: left behind, right in front
def parry(K,line,lat,ph):
    if K=='p':                  # 14.0 and 17.2 s: the hand high, the blade hangs down in front of him, the left arm free
        side=.16*lat;return body(1,(.40,-.10,.24) if ph==0 else (.34,-.12,.26),(.20,side,-.97) if ph==0 else (.06,side*1.6,-.98),10,3 if ph==0 else -5,-5*lat,8,2,(.27,0,.80),[(-.04,.16),(.54,-.14)],(60,-10),lh=(-.16,.48,-.16),tw=0.)
    t=(158 if ph==0 else 172)*(1 if lat>0 else -1)      # 43.6 s: his back to the strike, the blade down behind the shoulder
    b=body(1,(.02,-.24,.26),(-.52,.36*np.sign(t),-.78),-10*np.sign(t),10,0,-6*np.sign(t),6,(0,0,.77),[(0,0),(0,0)],(48,-10),turn=t);c=np.array([.98,0,0]);A=Rz(np.radians(t));rr=np.array([.20,0,0]);b['root']=c+OWN(1)@rr+[0,0,.77];b['F']=np.array([(c+OWN(1)@(A@np.array([x_,y_,0])+rr))[:2] for x_,y_ in((-.24,.15),(.25,-.14))]);return b
def evade(K,line,lat,ph):
    '''the man who evades (role 1). ph 0 at the moment the blade passes, 1 a little later. lat: way of the blade across, seen by the striker'''
    o=-lat                      # the same across, in his own view (he faces the other way)
    if K=='u' and line in'14':  # 18.2 s: folds flat, both hands low
        z=.50 if ph==0 else .55;return body(1,(.20,-.16,-.30),(.42,-.88,.02),-10,86 if ph==0 else 76,0,4,42,(-.16,0,z),[(-.42,.20),(.22,-.18)],(62,-12))
    if K=='u':                  # 23.9 s: wide and low, the left arm flung out
        z=.47 if ph==0 else .54;return body(1,(.20,-.30,-.32),(.15,-.93,-.05),-22,74 if ph==0 else 60,-8,-6,36,(-.12,0,z),[(-.40,.34),(.20,-.26)],(70,-20),lh=(-.12,.56,.02),tw=0.)
    if K=='l':                  # sways back from the hips, feet stay
        return body(1,(.17,-.25,-.40),(.40,-.62,-.62),-26,-44 if ph==0 else -34,0,-8,-16,(-.20,0,.76),[(-.34,.17),(.24,-.13)],(62,-8),lh=(-.22,.50,-.12),tw=0.)
    if K=='i':                  # slips off the line and lets it pass beside him
        sd=-o*.60;w=-o;return body(1,(.30,.10*w,-.22),(.30,.40*w,.86),-52*w,8,6*w,-40*w,3,(-.04,sd,.78),[(-.26,sd+.15),(.22,sd-.13)] if w<0 else [(-.24,sd+.16),(.20,sd-.10)],(40 if w<0 else 66,-30 if w>0 else -8))
    if K=='j':                  # over the low cut, knees up
        up=ph==0;return body(1,(.24,-.12,-.12 if up else -.24),(-.10,-.22,.97),4,16 if up else 24,0,8,8,(-.18,0,1.02 if up else .74),[(-.36,.17),(.16,-.13)],(50,-8),fz=(.40,.36) if up else (0,0))
    if K=='b':                  # DOTF 202: the hips go forward, the chest right back, the blade passes over his face
        return body(1,(.10,-.44,-.22),(.10,-.85,-.30),-14,-74 if ph==0 else -52,0,-6,-38 if ph==0 else -24,(-.02,0,.66 if ph==0 else .70),[(-.44,.20),(.26,-.18)],(58,-14),lh=(-.12,.52,-.10),tw=0.)
    if K=='c':                  # DOTF 46.7: down on his heels and round under it
        t={0:150,1:285}[ph]*(1 if lat>0 else -1);z=.44 if ph==0 else .56;return script(1,dict(at=(-.10 if ph==0 else -.16,0,z),ch=(8*np.sign(t),38 if ph==0 else 26,0),hp=(-6*np.sign(t),14),ft=[(-.26,.20),(.28,-.20)],to=(56,-18),g=(.30,-.14,-.12),u=(.36,-.80*np.sign(t),.20),lh=None,turn=t,fz=(0.,0.)),True)
    if K=='t':                  # DOTF 53.8: off the ground and away, turning in the air
        s_=1 if lat>0 else -1;return script(1,dict(at=(-.55,0,1.16),ch=(10*s_,14,0),hp=(-4*s_,8),ft=[(-.16,.13),(.12,-.13)],to=(40,-10),g=(.26,-.14,.0),u=(.20,-.70*s_,.60),lh=None,turn=165*s_,fz=(.50,.56)) if ph==0 else dict(at=(-.98,0,.72),ch=(6*s_,22,0),hp=(4*s_,8),ft=[(-.34,.18),(.28,-.16)],to=(56,-12),g=(.32,-.10,-.16),u=(.40,-.30,.80),lh=None,turn=345*s_,fz=(0.,0.)),True)
    if K=='w':                  # 37.2 s: a full turn away
        t={0:140,1:255}[ph]*(1 if lat>0 else -1);rr=(-.40,0,.78) if ph==0 else (-.52,0,.80);A=Rz(np.radians(t));f=[A@np.array([x-0.,y,0])+[rr[0],0,0] for x,y in((-.22,.14),(.22,-.14))]
        b=body(1,(.30,-.12,-.14),(.22,-.20,.95),6*np.sign(t),6,0,-6*np.sign(t),2,(0,0,.78),[(0,0),(0,0)],(50,-8),turn=t);c=np.array([.98,0,0]);b['root']=c+OWN(1)@np.array([rr[0],0,0])+[0,0,rr[2]];b['F']=np.array([(c+OWN(1)@x)[:2] for x in f]);return b
def swing(K,line,lat,ph):
    '''the striker, whose blade meets nothing'''
    if K in'ul' and line!='8':  # flat, at the height of the neck
        return ((.42,-.02-.06*lat,.16),nzn(np.array([.90,-.42*lat,.10]))) if ph==0 else ((.32,.24*lat,.14),nzn(np.array([.30,.94*lat,.08])))
    if K=='j':                  # flat, at the shins
        return ((.40,-.02-.06*lat,-.40),nzn(np.array([.78,-.36*lat,-.52]))) if ph==0 else ((.28,.24*lat,-.34),nzn(np.array([.32,.86*lat,-.42])))
    return None
def sides():
    '''steps to the side: the striker round the man he strikes, the man who parries round the striker, and just round each other'''
    P=[('G',30)];SL={1:'457',-1:'126'}
    for d in(1,-1):
        for w_ in(0,1):P+=[('A',(d,w_),14)]*3+[('G',16)]
    for d in(1,-1):
        for n in SL[d]:P+=[('s',n,0,(d,0),LEN[n]+4),('G',14)]
    for d in(1,-1):
        for n in NAMES:P+=[('s',n,0,(d,1),LEN[n]+4),('G',14)]
    rg=np.random.default_rng(11);E={a:[] for a in NAMES}
    for a in NAMES:
        for s_ in(0,1):
            for d in(1,-1):
                E[a]+=[(b,s_,(d,0)) for b in SL[d]]+[(b,s_,(d,1)) for b in NAMES]
    need=[n for n in'83' for _ in range(12)];src=[n for n in'457126' for _ in range(4)];rg.shuffle(src)
    for a,b in zip(src,need):E[str(a)].append((b,0,None))
    for a in E:E[a]=[E[a][i] for i in rg.permutation(len(E[a]))]
    st=[('8',None,None)];out=[]
    while st:
        v=st[-1][0]
        if E[v]:st.append(E[v].pop())
        else:out.append(st.pop())
    out=out[::-1];P+=[('s',out[0][0],0,LEN[out[0][0]]+3)]
    for b,s_,q in out[1:]:P+=[('s',b,s_,q,LEN[b]+1) if q else ('s',b,s_,LEN[b])]
    return P+[('G',20)]
TW={'M1':50,'M2':58,'S1':56,'S2':50}
def program():
    P=[('G',30)]
    for n in NAMES:P+=[('s',n,0,LEN[n]+3),('G',18)]
    for n in NAMES:P+=[('h',n,0,LEN[n]+3),('R',n,9),('G',22)]
    for n in NAMES:P+=[('d',n,0,LEN[n]+3),('D',n,8),('G',18)]
    for n in NAMES:P+=[('s',n,0,LEN[n]+3),('b1',n,8),('w1',n,5),('G',18)]
    for n in NAMES:P+=[('s',n,0,LEN[n]+3),('b0',n,8),('w0',n,5),('G',18)]
    P+=[('s','8',0,LEN['8']+3),('L',0,9),('L',1,14),('L',-1,26),('G',20)]
    for c in(1,-1):P+=[('C',c,40)]
    for K in 'ulijw':
        for n in EV[K]:P+=[(K,n,0,LEN[n]+3),('V'+K,n,9 if K=='w' else 6),('G',16)]
    for K in'pq':
        for n in PA[K]:P+=[(K,n,0,LEN[n]+3),('Z'+K,n,5),('G',16)]
    P+=[('k','8',0,LEN['8']+3),('kh','8',7),('G',22)]
    for r in(0,1):P+=[('K1',r,12),('K2',r,12),('K3',r,12),('K4',r,12),('G',14)]      # walking: one foot passes the other, 10 frames a step
    for r in(0,1):P+=[('N1',r,9),('N2',r,8),('G',12)]
    for v in(0,1):P+=[('F1',v,8),('T',v,12),('G',26)]
    for v in(0,1):
        for kd,ms in(('Q',0),('P',1)):
            # who is Mace: the man who gets it, or the other one
            ty=[None,None];ty[v]='M1' if ms==0 else 'S2';ty[1-v]='S1' if ms==0 else 'M2'
            P+=[('s','8',0,LEN['8']+3),('L',0,9),(kd+'1',v,7),(kd+'2',v,5),('T',v,12),('X',tuple(ty),58),('G',24)]
    for ty in(0,1):
        for r in(0,1):P+=[('H1',(ty,r),14),('H2',(ty,r),18),('G',14)]
    for a,b in(('M1','S1'),('S2','M1'),('M2','S2'),('S1','M2')):P+=[('X',(a,b),max(TW[a],TW[b])),('G',24)]
    for K in 'ulijw':
        for n in EV[K]:P+=[(K,n,0,LEN[n]+3),('V'+K,n,9 if K=='w' else 4),('s',RIP[K+n],1,LEN[RIP[K+n]]+1),('G',15)]
    for K in'pq':
        for n in PA[K]:P+=[(K,n,0,LEN[n]+3),('Z'+K,n,3 if K=='p' else 4),('s',RIP[K+n],1,LEN[RIP[K+n]]+(1 if K=='p' else 2)),('G',15)]
    e=euler(NAMES);P+=[('s',e[0][0],0,LEN[e[0][0]]+3)]
    for b,s in e[1:]:P+=[('s',b,s,LEN[b])]
    P+=[('G',18)];q=[[b for b in NAMES if 1] for _ in NAMES];rg=np.random.default_rng(8)
    for z_ in q:rg.shuffle(z_)
    st=['8'];out=[]
    while st:
        v=st[-1];z_=q[NAMES.index(v)]
        if z_:st.append(str(z_.pop()))
        else:out.append(st.pop())
    out=out[::-1];P+=[('s',out[0],0,LEN[out[0]]+3)]+[('s',b,0,1,LEN[b]+1) for b in out[1:]]      # driving him back: every line into every other, with real ground
    P+=[('G',20)];return P
def twirl(kind,y):
    """his own view: x ahead, y to his left. hands from the shoulders, blade, chest turn, weight"""
    ss=lambda a,b:(lambda t:t*t*t*(10-15*t+6*t*t))(np.clip((y-a)/(b-a),0,1));g0,u0=GPg[0],GP['u'][0];g1,u1=GPg[0],GP['u'][0]
    if kind in('M1','M2'):     # Mace: one or two full circles beside him, from the wrist, then straight back into the guard
        n=1 if kind=='M1' else 2;p=ss(.10,.74)*n;a=np.radians(60-360*p);side=(-.30 if n==1 else .34*np.cos(np.pi*np.clip(p,0,1)*1.)*(1 if p<1 else 0)-(.30 if p>=1 else 0))
        if n==2:side=np.interp(p,[0,.35,.65,1.,1.35,2],[.05,.36,.36,0,-.32,-.25])
        c=np.sin(np.pi*np.clip(p/n,0,1))**.7;u=nzn(np.array([np.cos(a),side,np.sin(a)]));g=np.array([.40,(.05 if n==2 and p<.9 else -.24)*c-.02*(1-c),-.27+.05*np.cos(a)*c]);yaw=(-10*c if n==1 else np.interp(p,[0,.5,1.,1.5,2],[0,-24,0,18,0]))
    elif kind=='S1':           # Sidious: a wide circle over his head, then the blade at the other man, arm out, and home
        p=ss(.08,.50);a=2*np.pi*p;c=np.sin(np.pi*p)**.6;u=nzn(np.array([np.cos(a),np.sin(a),.22+.6*(1-c)]));g=np.array([.30-.08*c,-.16*c,-.33+.66*c]);yaw=-22*c
        q=ss(.40,.60)*(1-ss(.76,.96));u=nzn(u*(1-q)+np.array([.97,.06,-.10])*q);g=g*(1-q)+np.array([.62,-.20,-.12])*q;yaw=yaw*(1-q)+34*q
    else:                      # Sidious: a circle upwards beside him, blade drawn back low
        p=ss(.08,.62);a=np.radians(60+360*p);c=np.sin(np.pi*p)**.7;u=nzn(np.array([np.cos(a),-.34*c,np.sin(a)]));g=np.array([.38,-.27*c,-.28-.03*np.sin(a)*c]);yaw=-26*c
    e=ss(.80,1.);u=nzn(u*(1-e)+u1*e);g=g*(1-e)+g1*e;return g,u,yaw
STEPS=[];FEND=[]
import aggr,films
# room for the arms (guide p. 64-78): the bodies stand further back, the hands stay where the blades meet. metres: how far the body goes back, how far the hands go out
def room(K,role):
    if K in('Q1','Q2','P1','P2'):return .03,.03
    if K=='q' or K=='Zq':return (.14,.14) if role==0 else (.05,.05)
    if K in('h','R'):return (.12,(.12 if K=='h' else .10)) if role==0 else ((.01,.0) if K=='h' else (.05,.13))      # nothing stops him, and the other one is still where he was
    if K in('s','k','kh','p'):return (.07,.07) if role==0 else (.11,.11)       # the stunt men stand 1.0-1.2 m apart, arms bent 64-73 degrees
    if K in('s','h','d','k','kh','p','b0','b1') or K in'uli':return .14,(.14 if not(K in'uli' and role==1) else .05)
    if K in'jw':return .14,(.14 if role==0 else .02)
    if K in('G','C','A'):return .11,.06
    if K=='L':return .09,.09
    if K=='Y':return 0.,0.
    if K in('b','c','t'):return .14,(.14 if role==0 else .03)
    if K=='X':return .11,.06
    if K[0]in'RDVZ' or K in('w0','w1'):return .14,(.10 if role==0 else .06)
    if K[0]=='K':return .11,.06
    return .11,.04
def build(P,turn=None,adv=.27,start=(0.,0.,0.)):
    """targets on a time line of 60 samples a second"""
    T=2*sum(x[-1] for x in P)+1;tg={k:np.zeros((T,2)+s) for k,s in(('g',(3,)),('u',(3,)),('Rp',(3,3)),('Rc',(3,3)),('root',(3,)),('ft',(2,3)),('to',(2,)))};w={k:np.zeros((T,2)) for k in('g','u','Rp','Rc','root')};two=np.ones((T,2));tg['lh']=np.zeros((T,2,3));w['lh']=np.zeros((T,2));tg['d']=np.zeros((T,2,8,3));w['d']=np.zeros((T,2));fdir=np.zeros((T,2,3));DG=np.zeros((T,2));DR=np.zeros((T,2));lim=np.full((T,2),.76);top=np.full((T,2),.90);hipl=np.full((T,2),.74)
    m=np.array(start[:2]);th=start[2];att=0;t=0;con=[];beats=[];rng=np.random.default_rng(5);foot=[None,None];FZ=[[0.,0.],[0.,0.]];reb=[];keys=[];prev=None;leadn=None
    def world(v,p_role,rot):return v@Rz(rot).T
    for k,x in enumerate(P):
        n=2*x[-1];t1=t+n if k else 0
        if x[0]=='s' and x[2]:att=1-att;th+=np.pi
        K=x[0];who=x[1] if K[0] in'KNFHTQPYE' else None;ev=K if K in EVK else K[1] if K[0]=='V' else None;pa=K if K in('p','q') else K[1] if K[0]=='Z' else None;line=x[1] if K not in'GCXLA' and who is None else None;strike=K in('s','h','d','k','p','q') or K in EVK;lh=None;tw=1.;press=K=='s' and len(x)==5 and x[3]==1;sd=x[3] if K=='s' and len(x)==5 and x[3]!=1 else x[1] if K=='A' else None
        if K=='C':th+=x[1]*.50
        pm=lambda y,m=m,th=th:(np.array([m[0],m[1],0]),th)
        if sd:   # a step to the side, round the other man. (1 to his own left, -1 to his right; who steps: 0 the striker, 1 the other)
            D_=1.09 if K=='A' else .85;ph_=-sd[0]*np.radians(22.5 if K=='A' else 23);dv=lambda a:np.array([np.cos(a),np.sin(a)]);sq_=1 if sd[1]==0 else -1
            def pm(y,m=m,th=th):
                e=np.clip(y,0,1);e=e*e*(3-2*e);q=m+sq_*D_*dv(th)-sq_*D_*dv(th+ph_*e)+.08*e*(dv(th+ph_*e) if K=='s' else 0);return np.array([q[0],q[1],0]),th+ph_*e
            M_,th=pm(1.);m=M_[:2]
        if k and strike and not sd:
            th+=np.radians((turn[k] if turn else rng.uniform(-14,17)));a_=(.74 if press else adv*(1.35 if x[0] in'hd' or K in EVK+'k' else 1.));m=m+a_*np.array([np.cos(th),np.sin(th)])
        if who is not None:
            r_=who if K[0] not in'HE' else 0;sg=1 if r_==1 else -1;m=m+{'K1':.54,'K2':.56,'K3':.56,'K4':.46,'N1':.36,'N2':.34}.get(K,0)*sg*np.array([np.cos(th),np.sin(th)])
        if K=='G' and k and P[k-1][0]=='Y':m=m+aggr.S[P[k-1][2]]['end']*(1 if P[k-1][1]==0 else -1)*np.array([np.cos(th),np.sin(th)])
        if K in'GX' and P[k-1][0]=='T':m=m+1.10*(1 if P[k-1][1]==1 else -1)*np.array([np.cos(th),np.sin(th)])
        film=None
        if K=='Y' and 'film' in aggr.S[x[2]]:
            if x[3]==0:
                fp_=films.piece(x[2]);FQ=films.sample(fp_,who);FQ['root']=FQ['p_root'].copy();FQ['root'][...,2]+=.035;FQ['J']=FQ['J'].copy();FQ['J'][...,2]+=.035;td=films.nzn(FQ['J'][:,:,12:14,:2]-FQ['J'][:,:,10:12,:2]);FQ['to']=np.degrees(np.unwrap(np.arctan2(td[...,1],td[...,0]),axis=0));fm_=(m.copy(),th)
            film=FQ;kf=fp_['marks'][x[3]];kp=fp_['marks'][x[3]-1] if x[3] else 0;m=fm_[0].copy();th=fm_[1];ro_=lambda r:0 if r==who else 1
        rot=th;M=np.array([m[0],m[1],0])
        fz=(0.,0.)
        for role in(0,1):
            p=att if role==0 else 1-att;fz=(0.,0.);lh=None
            if K in('G','C','A'):
                side=role;g=GPg[side];u=GP['u'][side];Rp=gq['Rp'][side];Rc=gq['Rc'][side];rt=GP['root'][side];F=GF[side];TT=GT[side];tw=1.
            elif K=='Y' and film:
                g=film['g'][kf,ro_(role)]-film['sm'][kf,ro_(role)];u=film['u'][kf,ro_(role)];Rp=film['Rp'][kf,ro_(role)];Rc=film['Rc'][kf,ro_(role)];rt=film['root'][kf,ro_(role)];F=film['J'][kf,ro_(role),10:12,:2];tw=film['two'][kf,ro_(role)];lh=None;TT=film['to'][kf,ro_(role)];fz=(0.,0.)
            elif K=='Y':
                sp=aggr.S[x[2]]['ph'][x[3]][1 if role==who else 2];g,u,Rp,Rc,rt,F,TT,tw,lh,fz=script(role,sp)
                if sp['at'][2]<.6:hipl[max(0,t):t1+1,p]=.15
                lim[max(0,t-(0 if x[3] else 4)):t1+(24 if x[3]+1==len(aggr.S[x[2]]['ph']) else 1),p]=-1. if min(sp['ch'][1],0)<-24 or sp['ch'][1]>34 or sp['at'][2]<.5 else .3
                if sp['at'][2]>.9:top[t:t1+6,p]=1.5
            elif who is not None or (ev or pa) and role==1 or K in('k','kh') and role==1:
                b=None
                if ev:
                    cy=REF[line]['cut'][1];lat=np.sign(cy) if abs(cy)>.15 else -1.;b=evade(ev,line,lat,0 if K==ev else 1)
                elif pa:
                    cy=REF[line]['cut'][1];lat=np.sign(cy) if abs(cy)>.15 else -1.;b=parry(pa,line,lat,0 if K==pa else 1)
                elif K in('k','kh'):   # 42.8 s: down on one knee, the blade across over his head
                    b=body(1,(.26,-.16,.24),(.10,.97,.16),-12,-6,0,-10,4,(-.16,0,.50 if K=='k' else .47),[(-.62,.14),(.24,-.15)],(20,-10),fz=(.05,0))
                elif K[0]=='K':        # 9.5 s: hunched and low, going back, the left arm behind him; the other man comes after
                    od=K in('K1','K3');fk=[(.22,.14),(-.24,-.12)] if od else ([(-.27,.14),(.25,-.12)] if K=='K2' else G_F);tk=((22,-24) if od else (34,-10)) if K!='K4' else G_T
                    if role==who:b=body(role,(.46,-.20,-.24),(.93,.12,-.16),27 if od else 18,24,-2 if od else 2,-3 if od else 13,9,(-.05,0,.765),fk,tk,lh=(-.30,.42,-.30),tw=0.)
                    else:b=body(role,(.34,-.04,-.30),(.62,.10,.76),15 if od else 6,10,2 if od else -2,-2 if od else 15,3,(.04,0,.83),fk,tk)
                elif K[0]=='N':
                    if role==who:
                        tn={'N1':120,'N2':240}[K];A=Rz(np.radians(tn));f=[A@np.array([x_,y_,0]) for x_,y_ in((-.22,.14),(.22,-.14))];b=body(role,(.30,-.10,-.02 if K=='N1' else .16),(.10,-.16,.98),8,2,0,-8,0,(0,0,.82),[(0,0),(0,0)],(50,-8),turn=tn);c=OWN(role)@np.array([-.98,0,0]);b['F']=np.array([(c+OWN(role)@z_)[:2] for z_ in f])
                    else:b=body(role,(.34,-.04,-.30),(.66,.08,.72),10,10,0,14,3,(.0,0,.82),G_F,G_T)
                elif K=='T':           # 34.9 s: thrown back, arms wide, skidding on his heels
                    if role==who:b=body(role,(.04,-.54,.20),(-.30,-.62,.72),-8,-32,-4,-4,-16,(-1.10,0,.85),[(-1.24,.17),(-.72,-.15)],(46,-12),lh=(.02,.56,.26),tw=0.)
                    else:b=body(role,(.32,-.12,-.28),(.72,-.10,.62),4,12,0,8,4,(.06,0,.82),[(-.22,.15),(.28,-.13)],G_T)
                elif K[0]=='F':        # 34.7 s: the open left hand. who is the man who gets it
                    if role!=who:b=body(role,(.12,-.34,-.34),(.72,-.22,.36),-36,10,0,-14,4,(.10,0,.80),[(-.24,.15),(.30,-.13)],G_T,lh=(.60,.10,.12),tw=0.)
                    else:b=body(role,(.30,-.04,-.26),(.40,.10,.90),6,-8,0,10,-2,(-.06,0,.82),G_F,G_T)
                elif K in('Q1','Q2'):  # the kick out of the bind: the back leg comes through, chest back, blades still press
                    if role!=who:b=body(role,(.42,-.06,.04) if K=='Q1' else (.42,-.10,.10),(.10,.42,.90),(-14 if K=='Q1' else -30),(-6 if K=='Q1' else -24),0,(-12 if K=='Q1' else -26),(0 if K=='Q1' else -10),(.44,0,.84) if K=='Q1' else (.42,0,.85),[(.52,.06),(.44,-.13)] if K=='Q1' else [(1.20,-.02),(.44,-.13)],(4,-16) if K=='Q1' else (0,-34),fz=(.42,0) if K=='Q1' else (.86,0))
                    else:b=body(role,(.40,-.07,-.02) if K=='Q1' else (.34,-.05,.02),(.06,.50,.86),10,(4 if K=='Q1' else 26),0,12,(2 if K=='Q1' else 6),(.46,0,.79) if K=='Q1' else (.40,0,.76),[(.08,.16),(.74,-.14)] if K=='Q1' else [(.04,.16),(.70,-.14)],G_T)
                elif K in('P1','P2'):  # the hilt: a step in, the blade swings back over his shoulder, the pommel at the face
                    if role!=who:b=body(role,(.22,-.26,.10) if K=='P1' else (.52,-.02,.12),(-.30,-.40,.86) if K=='P1' else (-.86,-.30,.42),(-34 if K=='P1' else 30),(-4 if K=='P1' else 14),(-6 if K=='P1' else 6),(-16 if K=='P1' else 14),4,(.50,0,.80) if K=='P1' else (.60,0,.79),[(.10,.16),(.80,-.12)],G_T)
                    else:b=body(role,(.36,-.06,-.10) if K=='P1' else (.26,-.12,-.12),(.10,.40,.90) if K=='P1' else (.10,.10,.98),8,(-2 if K=='P1' else -26),(0 if K=='P1' else -8),10,(0 if K=='P1' else -6),(.40,0,.80) if K=='P1' else (.30,0,.78),[(.04,.16),(.70,-.14)],G_T)
                elif K[0]=='E':b=body(role,(.50,-.24,-.26),(.97,.14,-.10),30,24 if K=='E2' else 20,0,12,10,(-.06,0,.70),[(-.42,.18),(.26,-.14)],(66,-6),lh=(-.34,.40,-.34),tw=0.)      # the stance after the duel
                else:                  # 12.3 s and 38.5 s: they wait and read each other
                    ty,r_=who;sid=role==r_;h2=K=='H2'
                    if ty==0:b=body(role,(.50,-.24,-.26),(.97,.14,-.10),30,24 if h2 else 20,0,12,10,(-.06,0,.68),[(-.42,.18),(.26,-.14)],(66,-6),lh=(-.34,.40,-.34),tw=0.) if sid else body(role,(.44,-.02,-.36),(.80,.06,-.58),12,14,0,12,5,(.0,0,.84),G_F,G_T)
                    else:b=body(role,(.10,-.03,.44),(-.34,.16,.92),4,-4,0,10,0,(.0,0,.84),G_F,G_T) if sid else body(role,(.28,-.16,.04),(-.22,.10,.96),18,4,0,16,2,(.0,.10*(1 if h2 else -.5),.82),G_F,G_T)
                g,u,Rp,Rc,rt,F,TT,tw,lh,fz=(b[z_] for z_ in('g','u','Rp','Rc','root','F','TT','tw','lh','fz'))
                if ev in('b','c'):lim[max(0,t-8):t1+26,p]=-.3;hipl[max(0,t-8):t1+26,p]=.35
                if ev=='t':top[t:t1+20,p]=1.5;lim[max(0,t-8):t1+26,p]=.3
                if ev in('u','l'):lim[max(0,t-8):t1+26,p]=-.05;hipl[max(0,t-8):t1+26,p]=.35
                if ev=='j':top[t:t1+20,p]=1.3
                if K[0] in'TQP':lim[max(0,t-4):t1+24,p]=.45;hipl[t:t1+20,p]=.45
            elif K=='L':          # blades locked. 0 even, 1 the striker presses, -1 the other one does
                side=role;fx=1-2*role;pr=x[1]*fx;Rr=Rz(np.pi*role);g=np.array([.40+.06*pr,-.07,-.04+.03*pr]);u=nzn(np.array([.22+.16*pr,.50,.84]))@Rr.T;g=g@Rr.T
                Rc=Rr@Rz(np.radians(10))@Q.from_euler('y',.10+.20*pr if pr>0 else .10+.34*pr).as_matrix()@FACE;Rp=Rr@Rz(np.radians(16))@FACE;sh=x[1]*.10;rt=np.array([-.52*fx+sh,0,.80-.05*(pr<0)-.02]);F=np.array([[-.90*fx,.16*fx],[-.24*fx,-.14*fx]]);TT=GT[side];tw=1.
            elif K=='X':          # out: a step back, his own flourish, and the stance with the left foot in front
                side=role;yo=np.pi*role;g=GPg[side];u=GP['u'][side];Rp=sq['Rp'][side];Rc=sq['Rc'][side];bk=np.array([-.42 if role==0 else .42,0]);rt=SP['root'][side]+np.r_[bk,0];F=SF[side]+bk;TT=ST_[side];tw=1.;kd=x[1][role]
                for jj in range(t+4,t1):
                    g_,u_,yw=twirl(kd,(jj-t)/n);Rr=Rz(rot+yo);bl=1. if (jj-t)/n<.94 else .3;tg['g'][jj,p]=g_@Rr.T;tg['u'][jj,p]=u_@Rr.T;w['g'][jj,p]=.5*bl;w['u'][jj,p]=.9*bl
                    if jj%4==0:tg['Rc'][jj,p]=Rr@Rz(np.radians(yw-6))@FACE;w['Rc'][jj,p]=.35
            else:
                i=NAMES.index(line);g=cq['g'][i,role]-cq['sm'][i,role];u=cq['u'][i,role];Rp=cq['Rp'][i,role];Rc=cq['Rc'][i,role];rt=CP['root'][i,role];F=cz['FT'][i,role];TT=cz['TO'][i,role];tw=cz['two'][i,role]
                if x[0] in'hd' and role==0:   # nothing stops him: he reaches the man, not the blade
                    if line=='7':u=nzn(u+[.62,0,.16]);g=g+[.13,0,-.04]
                    if line=='8':u=nzn(u+[.55,0,-.30]);g=g+[.06,0,0]
                if ev and role==0:
                    cy=REF[line]['cut'][1];lat=np.sign(cy) if abs(cy)>.15 else -1.;sw=swing(ev,line,lat,0 if K==ev else 1)
                    if sw is not None:g,u=np.array(sw[0]),sw[1]
                    if K!=ev:Rc=Rz(lat*np.radians(34))@Rc;Rp=Rz(lat*np.radians(18))@Rp;rt=rt+[.10,0,-.04]
                    if K!=ev and sw is None:q=Q.from_rotvec(nzn(np.cross(u,REF[line]['cut']))*np.radians(74));u=q.apply(u);g=g+.20*REF[line]['cut']+[-.05,0,-.03]
                    if K==ev and ev in'iw' and line in'8':u=nzn(u+[.35,0,-.30])
                if K in('k','kh') and role==0:g=g+[.02,0,-.20 if K=='k' else -.25];u=nzn(np.array([.90,.04,.20 if K=='k' else .12]));rt=rt+[.08,0,-.06]
                if x[0]=='h' and role==1:   # too late: still half in his guard
                    g=.6*GPg[1]+.4*g;u=nzn(.65*GP['u'][1]+.35*u);Rp=gq['Rp'][1];Rc=gq['Rc'][1]
                    if line in'148':   # high strikes: he looked for it low, his blade is down and out of the way
                        cy=REF[line]['cut'][1];lat=np.sign(cy) if abs(cy)>.15 else -1.
                        g=GPg[1]+[.0,-lat*.12,-.10];u=nzn(np.array([-.50,-lat*.70,-.42]));early=(t+int(n*.60),g@Rz(rot).T,u@Rz(rot).T)
                cy=REF[line]['cut'][1];lat=np.sign(cy) if abs(cy)>.15 else -1.
                if K in'dD' and role==1:     # he springs back out of the way: the blade cuts air
                    lo=line in'367';fb=1. if K=='d' else 1.12;g=GPg[1]+[.10,-lat*.13,-.06];u=nzn(np.array([-.72,-lat*.40,-.52]));Rc=(Q.from_rotvec(np.array([0,-.10 if lo else .30,0]))*Q.from_matrix(Rz(-lat*np.radians(16))@gq['Rc'][1])).as_matrix();Rp=gq['Rp'][1];rt=GP['root'][1]+[.30*fb,-lat*.06,-.09];F=GF[1]+np.array([.36*fb,-lat*.04]);TT=GT[1];tw=1.
                    if K=='D':g=GPg[1]+[-.02,-lat*.05,-.03];u=nzn(np.array([-.86,-lat*.16,.12]))
                if K in('b1','w1'):          # guard broken: his blade is beaten aside, arms wide
                    hi=line in'148'
                    if role==1:e_=1. if K=='b1' else 1.15;g=GPg[1]*np.array([.50,1,1])+[.04,lat*.40*e_,(-.14 if hi else .10)];u=nzn(np.array([.30,lat*.85,-.55 if hi else .35]));Rc=(Q.from_rotvec(np.array([0,.44,0]))*Q.from_matrix(Rz(-lat*np.radians(44))@gq['Rc'][1])).as_matrix();Rp=Rz(-lat*np.radians(20))@gq['Rp'][1];rt=GP['root'][1]+[.20*e_,lat*.06,-.12];F=GF[1]+np.array([.24*e_,lat*.03]);TT=GT[1];tw=0.
                    else:q=Q.from_rotvec(nzn(np.cross(u,REF[line]['cut']))*np.radians(46));u=q.apply(u);g=g+.12*REF[line]['cut'];Rc=Rz(lat*np.radians(20))@Rc
                    if role==0 and K=='w1':g=GPg[0]+[.06,0,.06];u=GP['u'][0];Rp=gq['Rp'][0];Rc=gq['Rc'][0]
                if K in('b0','w0'):          # his counter is beaten away: the striker stands open
                    if role==0:e_=1. if K=='b0' else 1.15;g=GPg[0]*np.array([.50,1,1])+[-.04,-lat*.38*e_,.16];u=nzn(np.array([-.30,-lat*.80,.52]));Rc=(Q.from_rotvec(np.array([0,-.42,0]))*Q.from_matrix(Rz(-lat*np.radians(44))@gq['Rc'][0])).as_matrix();Rp=Rz(-lat*np.radians(20))@gq['Rp'][0];rt=GP['root'][0]+[-.20*e_,-lat*.06,-.12];F=GF[0]+np.array([-.24*e_,-lat*.03]);TT=GT[0];tw=0.
                    else:q=Q.from_rotvec(nzn(np.array([0,-.55,0])+np.array([0,0,lat*.8]))*np.radians(40));u=nzn(u*.4+np.array([-.75,-lat*.45,.25]));g=g+[-.10,-lat*.14,.04]
                    if role==1 and K=='w0':g=GPg[1]+[-.06,0,.06];u=GP['u'][1];Rp=gq['Rp'][1];Rc=gq['Rc'][1]
                if x[0]=='R' or K=='D' and role==0:
                    cut=REF[line]['cut'];ax=nzn(np.cross([0,0,1.],np.array([1.,0,0])));lat=np.sign(cut[1]) if abs(cut[1])>.15 else -1.
                    if role==0:    # follow through
                        q=Q.from_rotvec(nzn(np.cross(u,cut))*np.radians(100));u=q.apply(u);g=g+.24*cut+[-.08,0,-.05];Rc=Rz(lat*np.radians(38))@Rc;Rp=Rz(lat*np.radians(20))@Rp;rt=rt+[.08,0,-.03]
                    else:          # thrown round and back, the hands lose the guard
                        low=line in'3567';Rc=Q.from_rotvec(np.array([0,-.62 if low else .60,0])+np.array([-.30*lat,0,0]))*Q.from_matrix(Rz(lat*np.radians(58))@gq['Rc'][1]);Rc=Rc.as_matrix();Rp=Rz(lat*np.radians(30))@gq['Rp'][1];g=GPg[1]*np.array([.55,1,1])+[0,lat*.24,-.16];u=nzn(np.array([.1,lat*.75,-.25]));rt=rt+[.30,lat*.10,-.15];F=F+[.24,lat*.04]
                        if line in'148':g=GPg[1]*np.array([.55,1,1])+[0,-lat*(.24 if line=='8' else .10),-.20];u=nzn(np.array([.20,-lat*.85,-.40] if line=='8' else [-.05,-lat*.62,-.60]))
            if FORM is not None:import forms;F=forms.stance(FORM,F,K) if K!='Y' else F
            dr_,dg_=(0.,0.) if film else room(K,role);ex=({'6':.26,'3':.12,'2':.13,'5':.07,'1':-.05,'8':-.02}.get(line,0) if role==1 and K in('s','k','p','b0','b1') else 0);dr_+=ex;dg_+=ex;dr_-={'2':.20,'1':.05,'3':.05,'5':.06}.get(line,0) if role==0 and K in('h','R') else 0;own=OWN(role)@np.array([1.,0,0]);f1=Rz(rot)@own
            for jj in range(t+1 if k else 0,t1+1):fdir[jj,p]=Rz(pm((jj-t)/max(n,1))[1] if sd else rot)@own;DG[jj,p]=dg_*(1-(.0 if not(strike and role==0) else np.exp(-.5*((jj-(t1-APEX-1))/4.2)**2)*(1-max(0,(jj-t1+APEX)/APEX)**2*.0 )) if jj<t1 else 1);DR[jj,p]=dr_
            W=dict(g=g@Rz(rot).T,u=u@Rz(rot).T,Rp=Rz(rot)@Rp,Rc=Rz(rot)@Rc,root=rt@Rz(rot).T+M);Fw=F@Rz(rot)[:2,:2].T+m-dr_*f1[:2];Tw=TT+np.degrees(rot)
            if lh is not None:
                tg['lh'][t1,p]=lh@Rz(rot).T;w['lh'][t1,p]=2.5 if K=='Y' else 1.
                if K in('H2','T','kh','K2'):tg['lh'][(t+t1)//2,p]=lh@Rz(rot).T;w['lh'][(t+t1)//2,p]=.5
            if K=='s':
                bk=1 if role==1 else 0;R1=Rz(rot)@Ry(10 if role==1 else 9)@Rx((11 if role==1 else -8)*LAT(line))@Rz(np.radians((-13 if role==1 else 11)*LAT(line)))@Rc;reb.append((t1,p,R1,W['root']+[0,0,-.052]+(.035 if role==1 else 0)*np.array([np.cos(rot),np.sin(rot),0])))
            if K in'GCLA' or who is not None and K[0] in'KH':
                for f__,sg_ in((.36,1),(.72,-1)):
                    j_=t+int(n*f__)
                    if n>=20 and w['Rc'][j_,p]==0:tg['Rc'][j_,p]=Rz(rot)@Ry(sg_*rng.uniform(3,8))@Rx(sg_*rng.uniform(-7,7))@Rz(np.radians(sg_*rng.uniform(3,10)))@Rc;w['Rc'][j_,p]=.30
            for kk in W:tg[kk][t1,p]=W[kk];w[kk][t1,p]=(1. if film else sp['w']) if K=='Y' else 1. if K not in('R','b0','b1') and K[0]!='V' else 3.
            if x[0]=='h' and role==1 and line in'148':tg['g'][early[0],p]=early[1];tg['u'][early[0],p]=early[2];w['g'][early[0],p]=w['u'][early[0],p]=.6
            # way to it, shaped like a real wind-up
            if strike and role==0:
                near=k and P[k-1][0]=='s' and K=='s';near=near or (k>1 and P[k-1][0][0] in'VZ' and K=='s');fg,fu,fc,fp=arcs(line,NAMES.index(line),(1.24 if press else .98) if near else 1.12,*((g,u) if ev or K=='k' else (None,None)));m2=APEX;tw_=n-m2;ks=KEEP**.5;ci=int(n*.46);lg=lambda x,c,w_:1/(1+np.exp(-(x-c)/w_));nm_=lambda x,c,w_,x0:(lg(x,c,w_)-lg(x0,c,w_))/(lg(0,c,w_)-lg(x0,c,w_))
                for q_ in range(ci-tw_,m2):      # chest and hips first, hands and blade last and ever faster until the blades meet
                    jj=t+tw_+q_;x_=q_-m2;y=max(0,q_/m2);e=0. if q_<=0 else (ks**(m2-q_)-ks**m2)/(1-ks**m2);ec=nm_(x_,-4.5,2.1,ci-n);ep=nm_(x_,-6.5,2.3,ci-n)
                    lam=.9 if q_>=-1 else .10*(q_-(ci-tw_)+1)/(tw_-ci+1)
                    rj=pm((jj-t)/n)[1] if sd else rot;ln_=Rx(-9*sd[0]*np.sin(np.pi*y)) if sd and sd[1]==0 else np.eye(3)
                    tg['g'][jj,p]=fg(e)@Rz(rj).T;tg['u'][jj,p]=fu(e)@Rz(rj).T;tg['Rc'][jj,p]=Rz(rj)@ln_@fc(ec);tg['Rp'][jj,p]=Rz(rj)@fp(ep);w['g'][jj,p]=lam*(2.2 if q_<4 else 1.);w['u'][jj,p]=lam*4.;w['Rc'][jj,p]=1.1;w['Rp'][jj,p]=.9
                # weight: up and back while he winds up, then down into the strike
                back=np.array([np.cos(rot),np.sin(rot),0]);i=NAMES.index(line);ay=0. if sd else a_;My,ry=pm(.52) if sd else (M,rot);lt_=np.sign(REF[line]['cut'][1]) if abs(REF[line]['cut'][1])>.15 else 0.
                tw_=int(n*.52);tg['root'][t+tw_,p]=(CP['root'][i,0]@Rz(ry).T+My)-back*(ay*.55+.05)-np.array([-np.sin(ry),np.cos(ry),0])*.055*lt_+[0,0,(.085 if line=='8' else .058 if line in'14' else .045)*(1.5 if press else 1.)];w['root'][t+tw_,p]=.60
                if sd:
                    for f__ in(.25,.72):
                        My,ry=pm(f__);j_=t+int(n*f__)
                        if w['root'][j_,p]==0:tg['root'][j_,p]=CP['root'][i,0]@Rz(ry).T+My+[0,0,-.02];w['root'][j_,p]=.45
            if x[0]=='s' and role==1:
                o=REF[line][role];nr=len(o['g']);mm=int(n*.42)
                for q_,jj in enumerate(range(t1-mm+1,t1)):
                    y=(q_+1)/mm;src=(nr-1)*(.35+.65*y);i0=int(min(src,nr-2));fr=src-i0;lam=.10+.55*y**1.5
                    rj=pm((jj-t)/n)[1] if sd else rot
                    for kk in('g','u'):tg[kk][jj,p]=(o[kk][i0]*(1-fr)+o[kk][i0+1]*fr)@Rz(rj).T;w[kk][jj,p]=lam
                    for kk in('Rp','Rc'):tg[kk][jj,p]=Rz(rj)@o[kk][i0];w[kk][jj,p]=lam*.8
                i=NAMES.index(line);My,ry=pm(.45) if sd else (M,rot);tg['root'][t+int(n*.45),p]=(CP['root'][i,1]@Rz(ry).T+My)-np.array([np.cos(ry),np.sin(ry),0])*(0 if sd else a_*.45)+[0,0,.045 if not sd or sd[1]==0 else -.015];w['root'][t+int(n*.45),p]=.4
                if sd and sd[1]==1 and w['Rc'][t+int(n*.4),p]==0:tg['Rc'][t+int(n*.4),p]=Rz(ry)@Rx(8*sd[0])@cq['Rc'][i,1];w['Rc'][t+int(n*.4),p]=.35
            if K=='G' and k and P[k-1][0]in('s','p','q') and n>=26:
                pr_=P[k-1][1];lt=LAT(pr_) or 1;sd_=1 if role==0 else -1;f_=.40 if role==0 else .46;j_=t+int(n*f_);A_=Rz(rot)@OWN(role)
                if w['u'][j_,p]==0:
                    tg['u'][j_,p]=nzn(A_@(np.array([.90,.34*lt,.26 if pr_ in'367' else .40]) if role==0 else np.array([.16,-.80*lt,.58])));w['u'][j_,p]=.8;gm=.5*(tg['g'][t,p]+GPg[role]@Rz(rot).T);tg['g'][j_,p]=gm+A_@np.array([.02,-.10*lt,.10 if pr_ in'367' else -.09]);w['g'][j_,p]=.45
            if K=='A':
                My,ry=pm(.5);j_=t+n//2;rl=(-1 if role==0 else 1)*6*sd[0]*(role==sd[1])
                tg['root'][j_,p]=GP['root'][role]@Rz(ry).T+My+[0,0,-.03 if role==sd[1] else .01];w['root'][j_,p]=.5;tg['Rc'][j_,p]=Rz(ry)@Rx(rl)@gq['Rc'][role];w['Rc'][j_,p]=.5;tg['Rp'][j_,p]=Rz(ry)@gq['Rp'][role];w['Rp'][j_,p]=.4;tg['g'][j_,p]=GPg[role]@Rz(ry).T;w['g'][j_,p]=.3;tg['u'][j_,p]=GP['u'][role]@Rz(ry).T;w['u'][j_,p]=.3
            if K[0]=='K':   # contact, down, passing, up (guide p. 27): lowest a third after the contact, highest over the standing leg, a little towards it
                od=K in('K1','K3');mv=(1 if od else 0) if role==who else (0 if od else 1);sw=.028*(1 if mv==1 else -1);r0=tg['root'][t,p].copy() if w['root'][t,p]>0 else None
                if r0 is not None:
                    lf=np.array([-np.sin(rot),np.cos(rot),0])*(1 if role==0 else -1)
                    for f__,dz in((.28,-.028),(.66,.022)):
                        j_=t+int(n*f__);tg['root'][j_,p]=r0+(W['root']-r0)*f__+lf*sw+[0,0,dz];w['root'][j_,p]=.6
            if film and x[3]>0:
                Rw=Rz(rot);r_=ro_(role);kk_=np.arange(kp,kf+1);jj=t+kk_-kp;edge=np.clip(np.minimum(kk_,fp_['marks'][-1]-kk_)/6.,.15,1);tg['g'][jj,p]=(film['g'][kk_,r_]-film['sm'][kk_,r_])@Rw.T;tg['u'][jj,p]=film['u'][kk_,r_]@Rw.T;tg['Rp'][jj,p]=Rw@film['Rp'][kk_,r_];tg['Rc'][jj,p]=Rw@film['Rc'][kk_,r_];tg['root'][jj,p]=film['root'][kk_,r_]@Rw.T+M
                FW_=float(os.environ.get('FW','1'))
                for z_,v_ in(('g',.9),('u',1.6),('Rp',.8),('Rc',1.1),('root',.7)):w[z_][jj,p]=v_*edge*FW_
                dd=film['J'][kk_,r_];sg_=films.nzn(np.stack([dd[:,b_]-dd[:,a__] for a__,b_ in((0,2),(1,3),(2,4),(3,5),(6,8),(7,9),(8,10),(9,11))],1));tg['d'][jj,p]=sg_@Rw.T;w['d'][jj,p]=edge*FW_;tg['lh'][jj,p]=(dd[:,4]-film['sm'][kk_,r_]-[0,0,.035])@Rw.T;w['lh'][jj,p]=.8*edge*(1-film['two'][kk_,r_]);two[jj,p]=film['two'][kk_,r_];lim[jj,p]=-1.;top[jj,p]=1.6;hipl[jj,p]=.3;DG[jj,p]=0;DR[jj,p]=0
                tg['ft'][jj,p,:,:2]=dd[:,10:12,:2]@Rw[:2,:2].T+m;tg['ft'][jj,p,:,2]=np.where(film['on'][kk_,r_]>0,0,np.maximum(0,dd[:,10:12,2]-.123));tg['to'][jj,p]=film['to'][kk_,r_]+np.degrees(rot)
                for f_ in(0,1):
                    tg['ft'][t1+1:,p,f_,:2]=tg['ft'][t1,p,f_,:2];tg['ft'][t1+1:,p,f_,2]=0;tg['to'][t1+1:,p,f_]=tg['to'][t1,p,f_];o_=film['on'][kk_,r_,f_]>0;c_=np.where(np.diff(o_.astype(int))==-1)[0]
                    if x[3]==1:
                        O_=film['on'][:,r_,f_]>0;q_=np.where(np.diff(O_.astype(int))!=0)[0]
                        for a__ in[v for v in q_ if O_[v]]:
                            b_=[v for v in q_ if v>a__]
                            if b_:STEPS.append([p,f_,float(t+a__),float(t+b_[0])])
                foot[p]=(tg['ft'][t1,p,:,:2].copy(),tg['to'][t1,p].copy());FZ[p]=[0.,0.];continue
            # steps
            if foot[p] is None:foot[p]=(Fw,Tw);tg['ft'][:,p,:,:2]=Fw;tg['to'][:,p]=Tw
            F0,T0=foot[p];ld=(LEADA if role==0 else LEADD).get(line,0) if line else 0
            if K=='X':win=[(.30,.62),(.06,.38)]
            elif sd and role==sd[1]:win=[(.03,.52),(.44,.955)] if sd[0]>0 else [(.44,.955),(.03,.52)]
            elif sd:win=[(.42,.92),(.06,.50)] if K=='A' else [(.04,.50),(.42,.92)]
            elif K=='L':win=[(.30,.85),(.05,.60)]
            elif K=='C':win=[(.06,.40),(.34,.66)] if x[1]*(1-2*role)>0 else [(.34,.66),(.06,.40)]
            elif ev and role==1:
                if ev=='j':win=[(.30,1.),(.20,1.)] if K==ev else [(.0,.70),(.0,.80)]
                elif ev=='t':win=[(.30,1.),(.24,1.)] if K==ev else [(.0,.80),(.0,.86)]
                elif ev=='c':win=[(.10,.62),(.40,.98)] if K==ev else [(.05,.55),(.45,.98)]
                elif ev=='w':win=[(.08,.55),(.45,.98)] if K==ev else [(.05,.55),(.45,.98)]
                elif ev=='i':win=[(.40,.90),(.10,.62)]
                else:win=[(.20,.70),(.35,.85)]
            elif pa=='q' and role==1:win=[(.10,.60),(.40,.92)] if K==pa else [(.05,.6),(.3,.95)]
            elif K[0]=='K':mv=((1 if K in('K1','K3') else 0) if role==who else (0 if K in('K1','K3') else 1));win=[(.05,.93),(.30,.80)] if mv==0 else [(.30,.80),(.05,.93)]
            elif K=='G' and P[k-1][0]=='T' and role!=P[k-1][1]:win=[(.02,.46),(.44,.90)]
            elif K=='Y':win=(None if film else sp['win']) or [(.05,.62),(.36,.95)]
            elif K[0]=='E':win=[(.10,.60),(.34,.90)]
            elif K[0]=='N':win=[(.04,.50),(.46,.94)]
            elif K=='T':win=[(.05,.60),(.05,.50)] if role!=who else [(.02,.62),(.10,.80)]
            elif K in('Q1','Q2'):win=[(.05,1.),(.10,.60)]
            elif K in('P1','P2'):win=[(.05,.5),(.35,.95)]
            elif K[0] in'FH':win=[(.10,.60),(.34,.90)]
            elif K in('k','kh') and role==1:win=[(.20,.80),(.10,.60)]
            elif K in'dD' and role==1:win=[(.18,.66),(.30,.84)] if K=='d' else [(.0,.8),(.0,.8)]
            elif K in('b0','b1','w0','w1'):win=[(.10,.62),(.34,.90)]
            elif x[0]=='G':win=[(.10,.60),(.40,.92)] if role==0 else [(.40,.92),(.10,.60)]
            else:win=[None,None];win[ld]=(.44,.955) if role==0 else (.40,.90);win[1-ld]=(.04,.52) if role==0 else (.04,.50)
            for f_ in(0,1):
                D=np.linalg.norm(Fw[f_]-F0[f_]);dT=(Tw[f_]-T0[f_]+180)%360-180;a_,b_=win[f_];jj=np.arange(t+1,t1+1);y=np.clip(((jj-t)/n-a_)/(b_-a_),0,1);e=y*y*y*(10-15*y+6*y*y);tg['ft'][jj,p,f_,:2]=F0[f_]+(Fw[f_]-F0[f_])*e[:,None];tg['ft'][jj,p,f_,2]=np.sin(np.pi*y)**1.2*(0 if D<.03 else min(.14,.045+.11*D));tg['to'][jj,p,f_]=T0[f_]+dT*e
                z0=FZ[p][f_];z1=fz[f_]
                if D>.045 and not z0 and not z1:q_=(b_-a_)*n;STEPS.append([p,f_,round(t+a_*n+.13*q_,1),round(t+b_*n-.12*q_,1)])
                if z0 or z1:tg['ft'][jj,p,f_,2]=z0+(z1-z0)*(np.sin(np.pi/2*y)**1.2 if z1>z0 else 1-np.cos(np.pi/2*y)**1.4 if z1<z0 else 0)
                FZ[p][f_]=z1
                tg['ft'][t1+1:,p,f_,:2]=Fw[f_];tg['to'][t1+1:,p,f_]=T0[f_]+dT
            foot[p]=(Fw,np.array([T0[f_]+((Tw[f_]-T0[f_]+180)%360-180) for f_ in(0,1)]))
            two[(t+n//2 if k else 0):t1+n//2+1,p]=tw
        if x[0] in('s','k','p','q'):con.append((t1,line,att))
        if K=='kh':con.append((t1,line,att))
        if K=='Y' and not film and x[3] in aggr.S[x[2]].get('con',()):con.append((t1,'8',att if who==0 else 1-att))
        if film and x[3] in aggr.S[x[2]]['con']:
            con.append((t1,'8',att if who==0 else 1-att))
            e_=films.ends(film,kf);FEND.append((t1,att if who==0 else 1-att,e_[0]));FEND.append((t1,1-(att if who==0 else 1-att),e_[1]))
        if film and x[3]==len(aggr.S[x[2]]['ph'])-1:
            r2=Rz(rot)[:2,:2];m=r2@film['end'][0]+m;th=rot+film['end'][1]
        beats.append(dict(_=dict(pm=pm,rot=rot,M=M,a=(0. if sd or not strike else a_),near=bool(k and (P[k-1][0]=='s' and K=='s' or (k>1 and P[k-1][0][0] in'VZ' and K=='s')) and strike),ev=ev,pa=pa,who=who),kind=x[0],line=line,how=x[1] if K in'CXLA' or who is not None else None,mv=[x[2],x[3]] if K=='Y' else None,film=int(bool(film)),side=list(sd) if sd else None,swap=int(x[2]) if x[0]=='s' else 0,press=int(press),att=att,t0=t,t1=t1));t=t1
    aux=dict(lim=lim,top=top,hipl=hipl,reb=reb,DG=DG,DR=DR,fdir=fdir)
    if FORM is not None:import forms;aux_.update(end=np.ones((T,2)));[aux_['end'].__setitem__((t_,p_),e_) for t_,p_,e_ in FEND];aux['end']=aux_['end'];forms.restyle(sys.modules[__name__],FORM,tg,w,two,con,beats,aux)
    rb={(t_+5,p_) for t_,p_,_,_ in reb};on=w['g']>0;tg['g'][on]+=(fdir*DG[...,None])[on];on=w['root']>0;tg['root'][on]-=(fdir*DR[...,None])[on]
    for t_,p_,R1,r1 in reb:
        if t_+6<T and w['Rc'][t_+5,p_]==0:tg['Rc'][t_+5,p_]=R1;w['Rc'][t_+5,p_]=.34;tg['root'][t_+5,p_]=r1-fdir[t_,p_]*DR[t_,p_];w['root'][t_+5,p_]=.45
    w['lim'],w['top'],w['hipl']=lim,top,hipl;return T,tg,w,two,con,beats
FORM=None;BASE=None;aux_={}
SMO=.22
AMP=.55
def prior():
    S=[]
    for T in('c1h','d1h'):
        z,_=load(T)
        for p in(0,1):
            Rc,Rp=z['Rc'][:,p],z['Rp'][:,p];d=nzn(z['p_d'][:,p].astype(float));a=lambda v,R:np.einsum('nji,nkj->nki',R,v).reshape(len(R),-1);S.append(np.concatenate([a(d[:,:4],Rc),a(d[:,4:8],Rp)*.5,a(np.stack([z['g'][:,p]-z['sm'][:,p]],1),Rc)*1.5,a(z['u'][:,p][:,None],Rc)*.5,np.einsum('nji,njk->nik',Rp,Rc)[:,:,:2].reshape(len(R:=Rc),-1)*1.5],1))
    for T in('A1','A3','A2'):        # the fast takes, every third picture of the 60 a second
        z=np.load(f'/tmp/vp/{T}_fit.npz')
        for p in(0,1):
            q_=slice(0,None,3);Rc,Rp=z['Rc'][q_,p],z['Rp'][q_,p];d=nzn(z['p_d'][q_,p].astype(float));a=lambda v,R:np.einsum('nji,nkj->nki',R,v).reshape(len(R),-1);S.append(np.concatenate([a(d[:,:4],Rc),a(d[:,4:8],Rp)*.5,a(np.stack([z['g'][q_,p]-z['sm'][q_,p]],1),Rc)*1.5,a(z['u'][q_,p][:,None],Rc)*.5,np.einsum('nji,njk->nik',Rp,Rc)[:,:,:2].reshape(len(Rc),-1)*1.5],1))
    S=np.concatenate(S);mu=S.mean(0);U,s,V=np.linalg.svd(S-mu,full_matrices=False);sd=s/np.sqrt(len(S));return mu,V,1/(sd**2+.02)
def solve(T,tg,w,two,con,beats,it=2600,quiet=False):
    mu,V_,iv=[jnp.array(x,jnp.float32) for x in prior()];tj={k:jnp.array(v,jnp.float32) for k,v in tg.items()};wj={k:jnp.array(v,jnp.float32) for k,v in w.items()};tw=jnp.array(gf(two,4,axis=0),jnp.float32);LIM,TOP,HIPL=[jnp.array(gf(w[k_],5,axis=0),jnp.float32) for k_ in('lim','top','hipl')]
    # start: straight between the targets
    idx=np.arange(T);p={};kt=[b['t1'] for b in beats];kt=sorted(set([0]+kt));sl=lambda A:np.stack([np.interp(idx,kt,A[kt].reshape(len(kt),-1)[:,c]) for c in range(int(np.prod(A.shape[1:])))],1).reshape(A.shape)
    root=sl(tg['root']);Rc=sl(tg['Rc']);Rp=sl(tg['Rp']);f6=lambda R:np.concatenate([R[...,:,0],R[...,:,1]],-1);g0=sl(tg['g']);u0=sl(tg['u']);rng=np.random.default_rng(1)
    fw=-Rp[...,:,1];lf=Rp[...,:,0];dn=np.array([0,0,-1.]);d=np.stack([fw*.3+lf*.3+dn*.8,fw*.3-lf*.5+dn*.7,fw*.8-lf*.4,fw*.8+lf*.2,fw*.4+dn,fw*.3+dn,dn-fw*.2,dn-fw*.3,np.concatenate([np.cos(np.radians(tg['to'][:,:,:1])),np.sin(np.radians(tg['to'][:,:,:1])),0*tg['to'][:,:,:1]-.1],-1),np.concatenate([np.cos(np.radians(tg['to'][:,:,1:])),np.sin(np.radians(tg['to'][:,:,1:])),0*tg['to'][:,:,1:]-.1],-1)],2)
    p=dict(root=root,Rp=f6(Rp),Rc=f6(Rc),d=d,clav=np.zeros((T,2,2,3)),grip=fw*.075,u=u0+rng.normal(0,.03,u0.shape));p={k:jnp.array(v,jnp.float32) for k,v in p.items()}
    CI=np.array([c[0] for c in con]);hm=np.ones(T-2);
    for c in CI:
        for q,v in((-3,.5),(-2,.2),(-1,.05),(0,1.2),(1,1.6),(2,1.4)):
            if 0<=c+q<T-2:hm[c+q]=v
    for b in beats:
        if b['kind'] in('s','h','d','k','p','q') or b['kind'] in EVK:
            for q in range(-APEX-1,-3):
                if 0<=b['t1']+q<T-2:hm[b['t1']+q]=min(hm[b['t1']+q],.15)
    hm=jnp.array(hm,jnp.float32)[:,None,None];ftg=tj['ft']+jnp.array([0,0,.123]);tv=jnp.stack([jnp.cos(jnp.radians(tj['to'])),jnp.sin(jnp.radians(tj['to']))],-1)
    acc=lambda x:x[2:]-2*x[1:-1]+x[:-2];jrk=lambda x:x[3:]-3*x[2:-1]+3*x[1:-2]-x[:-3]
    attk=np.zeros(T,int);bz=np.zeros(T)
    for b in beats:
        attk[b['t0']+1:b['t1']+1]=b['att'];n=b['t1']-b['t0']
        if b['kind'] in('s','d','p','q') or b['kind'] in EVK:bz[b['t0']+5:b['t1']-3]=1
    CE=np.ones((len(CI),2))
    for t_,p_,e_ in FEND:CE[list(CI).index(t_),p_]=e_
    CE=jnp.array(CE,jnp.float32)
    BI=np.array([j for b in beats if b['kind']=='L' for j in range(b['t0']+(8 if b['how']==0 else 1),b['t1']+1)],int)
    ix=jnp.arange(T);aj=jnp.array(attk);bz=jnp.array(bz,jnp.float32)
    ST=FORM=='staff';HO=.27 if ST else .10
    # weight: what the ground has to carry. where the soles stand is known; the pressure point (centre of mass minus height x push / weight) has to lie on them,
    # and nobody hangs in the air: with both feet off the ground he falls
    PW=float(os.environ.get('PHYS','1'));ftz=tg['ft'][...,2];ond=ftz<.03;tdv=np.stack([np.cos(np.radians(tg['to'])),np.sin(np.radians(tg['to']))],-1);so=np.stack([tg['ft'][...,:2]-tdv*.05,tg['ft'][...,:2]+tdv*.15],3).reshape(T,2,4,2);oo=np.repeat(ond,2,axis=2)
    sf=np.where(oo[...,None],so,np.take_along_axis(so,oo.argmax(-1)[...,None,None],2));prs=[(a_,b_) for a_ in range(4) for b_ in range(a_+1,4)];SA=jnp.array(np.stack([sf[:,:,a_] for a_,b_ in prs],2),jnp.float32);SB=jnp.array(np.stack([sf[:,:,b_] for a_,b_ in prs],2),jnp.float32)
    lie=np.zeros((T,2),bool)
    for b in beats:
        if b['kind']=='Y' and not b.get('film'):
            for r_ in(0,1):
                ph=aggr.S[b['mv'][0]]['ph'][b['mv'][1]][1 if r_==b['how'] else 2]
                if ph['at'][2]<.47 or min(ph['ch'][1],0)<-48:p_=b['att'] if r_==0 else 1-b['att'];lie[max(0,b['t0']-6):b['t1']+8,p_]=True
    grd=jnp.array((ond.any(-1)&~lie)[3:-3],jnp.float32);fly=(~ond.any(-1))&~lie;fly[1:-1]&=fly[2:]&fly[:-2];fly=jnp.array(fly[3:-3],jnp.float32)
    def mass(q,p):
        J=q['J'];h=p['root'];sm=q['sm'];Z=q['Rc'][...,2];m_=lambda a,b,f:J[:,:,a]*(1-f)+J[:,:,b]*f
        return .355*(h*.55+sm*.45)+.142*(sm+Z*.02)+.081*(sm+Z*.26)+.10*(m_(6,8,.433)+m_(7,9,.433))+.0465*(m_(8,10,.433)+m_(9,11,.433))+.0145*(J[:,:,12]*.4+J[:,:,10]*.6+J[:,:,13]*.4+J[:,:,11]*.6)+.028*(m_(0,2,.436)+m_(1,3,.436))+.016*(m_(2,4,.43)+m_(3,5,.43))+.006*(J[:,:,4]+J[:,:,5])+.012*(q['g']+q['u']*.05)
    def push(q,p):
        c=mass(q,p);A=(c[6:]-2*c[3:-3]+c[:-6])/(3/60.)**2;gz=jnp.maximum(9.81+A[...,2],3.4);zp=c[3:-3,:,:2]-(c[3:-3,:,2:3]/gz[...,None])*A[...,:2];d=SB[3:-3]-SA[3:-3];v=zp[:,:,None]-SA[3:-3];t=jnp.clip((v*d).sum(-1)/((d*d).sum(-1)+1e-6),0,1);D=jnp.sqrt((( v-d*t[...,None])**2).sum(-1)+1e-6).min(-1);return A,jnp.maximum(D-.055,0),gz
    if FORM is not None:      # the point where the blades meet is given (from the general form), so that every form fits every other one
        z0=np.load(f'/tmp/vp/{BASE}_fit.npz');zg=z0['g'].astype(float)+[0,0,.035];zu=z0['u'].astype(float);tt=np.unique(np.r_[CI,BI]).astype(int);EE=np.ones((len(tt),2));[EE.__setitem__((list(tt).index(t_),p_),e_) for t_,p_,e_ in FEND];zu=zu.copy();zu[tt]*=EE[...,None];e0,s0,t0_=[np.array(x) for x in seg(jnp.array(zg[tt,0]),jnp.array(zu[tt,0]),jnp.array(zg[tt,1]),jnp.array(zu[tt,1]))]
        XP=.5*(zg[tt,0]+zu[tt,0]*s0[:,None]+zg[tt,1]+zu[tt,1]*t0_[:,None]);XT=jnp.array(tt);XP=jnp.array(XP,jnp.float32);XE=jnp.array(aux_['end'][tt],jnp.float32);XW=jnp.array(np.where(np.isin(tt,CI),1.,.35),jnp.float32)
    def loss(p,k):
        q=joints(p);J=q['J'];g=q['g'];u=q['u'];E={};n=T/60.
        E['tar']=((wj['g']*((g-q['sm']-tj['g'])**2).sum(-1)).sum()*260+(wj['u']*((u-tj['u'])**2).sum(-1)).sum()*55+(wj['Rc']*((q['Rc']-tj['Rc'])**2).sum((-1,-2))).sum()*22+(wj['Rp']*((q['Rp']-tj['Rp'])**2).sum((-1,-2))).sum()*22+(wj['root']*((p['root']-tj['root'])**2).sum(-1)).sum()*420+(wj['d']*((nz(p['d'])[:,:,:8]-tj['d'])**2).sum((-1,-2))).sum()*9)/n
        E['foot']=(((J[:,:,10:12]-ftg)**2).sum()*5000+((nz(J[:,:,12:14]-J[:,:,10:12])[...,:2]-tv*.95)**2).sum()*6+(jnp.maximum(.03-J[:,:,12:14,2],0)**2).sum()*3000)/n*.25
        Rc,Rp=q['Rc'],q['Rp'];d_=nz(p['d']);a=lambda v,R:jnp.einsum('nwji,nwkj->nwki',R,v).reshape(T,2,-1);X=jnp.concatenate([a(d_[:,:,:4],Rc),a(d_[:,:,4:8],Rp)*.5,a((g-q['sm'])[:,:,None],Rc)*1.5,a(u[:,:,None],Rc)*.5,jnp.einsum('nwji,nwjk->nwik',Rp,Rc)[:,:,:,:2].reshape(T,2,-1)*1.5],-1)-mu;Y=X@V_.T;E['pri']=((Y**2)*iv).sum()/n*.0016
        pel=p['root'];E['sm']=((acc(J)**2).sum()*3.2e3+(acc(pel)**2).sum()*1.0e4+(acc(Rc)**2).sum()*360+(acc(Rp)**2).sum()*850+(jrk(pel)**2).sum()*6e3+(hm*acc(g)**2).sum()*2.6e3+(hm*acc(g+u)**2).sum()*3.2e2+(acc(p['clav'])**2).sum()*2.4e3)/n*k['s']
        lw=J[:,:,4];E['lh']=(wj['lh']*((lw-q['sm']-tj['lh'])**2).sum(-1)).sum()*160/n+(jnp.maximum(.05-J[:,:,8:10,2],0)**2).sum()*3000/n;E['hand']=((jnp.linalg.norm(p['grip'],axis=-1)-.075)**2).sum()*900/n+(tw[...,None]*(lw+d_[:,:,2]*.06-(g-u*HO))**2).sum()*260/n+(1-(nz(p['grip'])*d_[:,:,3]).sum(-1)).sum()*.25/n+(p['clav']**2).sum()*17/n
        kn=lambda t,s_:((s_-(s_*t).sum(-1,keepdims=True)*t)*(-Rp[...,:,1])).sum(-1);E['bend']=(jnp.maximum(.03+kn(d_[:,:,4],d_[:,:,6]),0)**2+jnp.maximum(.03+kn(d_[:,:,5],d_[:,:,7]),0)**2).sum()*70/n
        E['twist']=(jnp.maximum(HIPL-(Rp[...,0]*Rc[...,0]).sum(-1),0)**2).sum()*60/n+(jnp.maximum(LIM-Rc[...,2,2],0)**2).sum()*60/n+(jnp.maximum(pel[...,2]-TOP,0)**2).sum()*3000/n
        E['near']=((jnp.maximum(.25-jnp.linalg.norm(g-J[:,:,1]+1e-6,axis=-1),0)**2).sum()+(jnp.maximum(.25-jnp.linalg.norm(lw-J[:,:,0]+1e-6,axis=-1),0)**2).sum())*1500/n+(jnp.maximum(-.60-(u*d_[:,:,3]).sum(-1),0)**2).sum()*60/n
        ue=u[CI]*CE[...,None];e,s,t=seg(g[CI,0],ue[:,0],g[CI,1],ue[:,1]);E['con']=((e**2).sum()*9000+((s-.6)**2).sum()*1.+((t-.55)**2).sum()*1.)/n*k['c']
        if FORM is not None:
            b=XE[...,None]*u[XT];v=XP[:,None]-g[XT];s=(v*b).sum(-1);e=v-b*s[...,None];E['con']=(((e**2).sum(-1)*XW[:,None]).sum()*7000+(jnp.maximum(.38-s,0)**2+jnp.maximum(s-.86,0)**2).sum()*400)/n*k['c']
        # the striker's blade keeps clear of the other body and of his own, before the touch
        def clear(gp,up,lo,hi,r):
            v=hi-lo;ts=jnp.linspace(0,1,7)[None,:,None];S=lo[:,None]+v[:,None]*ts;w_=S-gp[:,None];c=jnp.clip((w_*up[:,None]).sum(-1),0,BL);dd=jnp.linalg.norm(w_-up[:,None]*c[...,None]+1e-6,axis=-1);return jnp.maximum(r-dd,0)**2
        o=[1,0];E['clr']=sum((clear(g[:,w],u[:,w],p['root'][:,o[w]],q['sm'][:,o[w]]+jnp.array([0,0,.24]),.17)*bz[:,None]).sum()*220+clear(g[:,w]+u[:,w]*.12,u[:,w]*.95,p['root'][:,w]-jnp.array([0,0,.15]),q['sm'][:,w]+jnp.array([0,0,.27]),.16).sum()*160 for w in(0,1))/n+sum(clear(g[:,w]+u[:,w]*.12,u[:,w]*.95,q['sm'][:,w]+jnp.array([0,0,.02]),q['sm'][:,w]+Rc[:,w,:,2]*.33,.17).sum()*600 for w in(0,1))/n
        if ST:   # the other blade of the staff: clear of his own body and legs, of the other man, of the ground
            q0=g-u*.40;q1=-u*.92;ho=jnp.array([0,0,.15])
            E['clr2']=sum(clear(q0[:,w],q1[:,w],p['root'][:,w]-ho,q['sm'][:,w]+jnp.array([0,0,.27]),.17).sum()*420+clear(q0[:,w],q1[:,w],J[:,w,6],J[:,w,8],.13).sum()*260+clear(q0[:,w],q1[:,w],J[:,w,7],J[:,w,9],.13).sum()*260+clear(q0[:,w],q1[:,w],J[:,w,8],J[:,w,10],.11).sum()*200+clear(q0[:,w],q1[:,w],J[:,w,9],J[:,w,11],.11).sum()*200+clear(g[:,w]+u[:,w]*.18,u[:,w]*.92,J[:,w,7],J[:,w,9],.12).sum()*200+clear(g[:,w]+u[:,w]*.18,u[:,w]*.92,J[:,w,6],J[:,w,8],.12).sum()*200 for w in(0,1))/n+(jnp.maximum(.05-(q0+q1)[...,2],0)**2).sum()*500/n
        if len(BI) and FORM is None:
            eb,sb,tb=seg(g[BI,0],u[BI,0],g[BI,1],u[BI,1]);E['bind']=((eb**2).sum()*3000+((sb-.34)**2).sum()*1.5+((tb-.34)**2).sum()*1.5)/n*k['c']
        if PW>0:
            A_,out_,gz_=push(q,p);E['zmp']=(grd*hub(out_,.12)).sum()*650*PW/n*k['p'];E['fly']=(fly*(((A_/9.81+jnp.array([0,0,1.]))**2).sum(-1))).sum()*6*PW/n*k['p'];E['gz']=(grd*(jnp.maximum(3.4-9.81-A_[...,2],0)**2+.3*jnp.maximum(A_[...,2]-11.,0)**2)).sum()*.02*PW/n*k['p']
        E['flo']=(jnp.maximum(.06-(g+u*BL)[...,2],0)**2).sum()*400/n
        return sum(E.values()),E
    def run(p,k,it,lr):
        m=jax.tree_util.tree_map(jnp.zeros_like,p);v=m;kk={a:jnp.float32(b) for a,b in k.items()};sc=dict(root=.6,Rp=1.,Rc=1.,d=1.,clav=.2,grip=.25,u=1.2)
        def st(c,i):
            p,m,v=c;(l,E),g=jax.value_and_grad(loss,has_aux=True)(p,kk);g=jax.tree_util.tree_map(jnp.nan_to_num,g);m=jax.tree_util.tree_map(lambda a,b:.9*a+.1*b,m,g);v=jax.tree_util.tree_map(lambda a,b:.99*a+.01*b*b,v,g);t=i+1.;r=lr*.5*(1+jnp.cos(jnp.pi*i/it))+lr*.02
            return ({q:p[q]-r*sc[q]*(m[q]/(1-.9**t))/(jnp.sqrt(v[q]/(1-.99**t))+1e-8) for q in p},m,v),l
        (p,_,_),ls=jax.lax.scan(st,(p,m,v),jnp.arange(it,dtype=jnp.float32));l,E=loss(p,kk)
        if not quiet:print(k,'%.1f -> %.1f'%(ls[0],l),{a:round(float(b),2) for a,b in E.items()},flush=True)
        return p
    if os.environ.get('SELF'):      # another pass over what is there
        zb=np.load('/tmp/vp/%s_fit.npz'%os.environ['SELF'])
        for k_ in p:
            x_=zb['p_'+k_].astype(np.float32).copy()
            if k_=='root':x_[...,2]+=.035
            p[k_]=jnp.array(x_)
        p={k_:np.array(x_) for k_,x_ in p.items()};fr_=(w['Rc'][...]>0)&(w['d'][...]>0)&(w['Rp'][...]>0);import unwind
        for p_ in(0,1):
            j_=np.where(fr_[:,p_])[0];o3=lambda x:(lambda a,b:np.stack([a,nzn(b-a*(a*b).sum(-1,keepdims=True)),np.cross(a,nzn(b-a*(a*b).sum(-1,keepdims=True)))],-1))(nzn(x[:,:3].astype(float)),x[:,3:].astype(float))
            Rq,Rr=o3(p['Rp'][:,p_]),o3(p['Rc'][:,p_]);Rq[j_]=tg['Rp'][j_,p_];Rr[j_]=tg['Rc'][j_,p_];p['d'][j_,p_,:8]=tg['d'][j_,p_]
            Rq,Rr,n_=unwind.unwind(Rq,Rr,45,7,'turned right way about: man %d'%p_);p['Rp'][:,p_]=f6(Rq);p['Rc'][:,p_]=f6(Rr)
        p={k_:jnp.array(x_,jnp.float32) for k_,x_ in p.items()}
        p=run(p,dict(s=SMO,c=1.,p=1.),it,.012)
    elif FORM is not None and os.environ.get('WARM','1')=='1':       # start from the general form: same steps, same touches, only another body
        zb=np.load(f'/tmp/vp/{BASE}_fit.npz')
        for k_ in('root','Rp','Rc','d','clav')+(() if ST or os.environ.get('ARMS')=='new' else ('grip','u')):
            x_=zb['p_'+k_].astype(np.float32).copy()
            if k_=='root':x_[...,2]+=.035
            if k_=='d' and FORM in('makashi','maul1'):x_[:,:,([0,1,2,3] if os.environ.get('ARMS')=='new' else [0,2])]=np.array(p['d'])[:,:,([0,1,2,3] if os.environ.get('ARMS')=='new' else [0,2])]       # the free arm is somewhere else altogether
            p[k_]=jnp.array(x_)
        p=run(p,dict(s=.17,c=.6,p=.6),int(it*.25),.014);p=run(p,dict(s=SMO,c=1.,p=1.),int(it*.75),.010)
    else:p=run(p,dict(s=.12,c=.1,p=.15),int(it*.35),.02);p=run(p,dict(s=SMO,c=1.,p=1.),int(it*.65),.012)
    q=joints(p);e,s,t=seg(q['g'][CI,0],q['u'][CI,0],q['g'][CI,1],q['u'][CI,1])
    if not quiet:
        if len(BI):eb,sb,tb=seg(q['g'][BI,0],q['u'][BI,0],q['g'][BI,1],q['u'][BI,1]);print('lock gap cm',np.percentile(np.linalg.norm(np.array(eb),axis=1)*100,[50,100]).round(1),'on blades',np.array(sb).mean().round(2),np.array(tb).mean().round(2))
        if FORM is not None:
            b=np.array(XE)[...,None]*np.array(q['u'])[tt];v_=np.array(XP)[:,None]-np.array(q['g'])[tt];s_=(v_*b).sum(-1);k_=np.isin(tt,CI);print('from the common point cm',np.percentile(np.linalg.norm(v_-b*s_[...,None],axis=-1)[k_]*100,[50,95,100]).round(1),'on blade',np.percentile(s_[k_],[0,50,100]).round(2))
        print('touch gap cm',np.percentile(np.linalg.norm(np.array(e),axis=1)*100,[50,95,100]).round(1),'striker on blade',np.percentile(np.array(s),[5,50,95]).round(2))
    return p,q
def save(name,T,p,q,two,con,beats):
    q={k:np.array(v).copy() for k,v in q.items()};p={k:np.array(v).copy() for k,v in p.items()}
    for x in(q['J'],q['g'],q['sm'],p['root']):x[...,2]-=.035     # rt.py counts a standing ankle as 0.088 m
    base_=np.array([.185,.105,.50,.285,.255,.42,.41,.17]);np.savez(f'/tmp/vp/{name}_fit.npz',a0=0,two=two,BC=np.ones((T,2)),p_len=np.tile(np.log(L/base_),(2,1)),p_bl=BL,p_cpos=np.zeros((T,2)),**{k:np.array(v) for k,v in q.items()},**{'p_'+k:np.array(v) for k,v in p.items()})
    [b.pop('_',None) for b in beats];json.dump(dict(form=FORM,lock={a+b:.06 for a in '01' for b in 'lr'},contact=[[int(c[0]),1] for c in con],ends=[[int(a_),int(b_),float(c_)] for a_,b_,c_ in FEND],beats=beats,steps=STEPS),open(f'/tmp/vp/{name}.json','w'))
if __name__=='__main__':
    import time
    if len(sys.argv)>4:FORM=sys.argv[4];BASE=sys.argv[5]
    if sys.argv[1]=='test':P=[('G',20),('s','8',0,18),('s','1',0,14),('s','5',0,14),('s','2',1,14),('s','7',0,15),('s','6',1,14),('s','3',0,15),('G',18),('h','1',0,17),('R','1',9),('G',20)]
    elif sys.argv[1]=='hits':P=[('G',30)]+[q for n in NAMES for q in(('h',n,0,LEN[n]+3),('R',n,9),('G',22))]+[('s','8',0,14),('G',15)]
    elif sys.argv[1]=='sides':P=sides()
    elif sys.argv[1]=='aggr':P=aggr.program(sys.modules[__name__])
    elif sys.argv[1]=='evt':P=[('G',20)]+sum([[(K,n,0,LEN[n]+3),('V'+K,n,10 if K in'ct' else 7),('G',18)] for K,n in('b1','b8','c1','c5','t3','t6')],[])+sum([[(K,n,0,LEN[n]+3),('V'+K,n,8 if K in'ct' else 5),('s',RIP[K+n],1,LEN[RIP[K+n]]+2),('G',16)] for K,n in('b4','c1','t7')],[])+[('X',('M1','S2'),58),('E1',(0,0),18),('E2',(0,0),36),('G',24)]
    elif sys.argv[1].startswith('mv'):P=[('G',20)]+sum([([('s','8',0,14),('L',0,9)] if n in aggr.LOCK else [])+[('Y',0,n,i,aggr.S[n]['ph'][i][0]) for i in range(len(aggr.S[n]['ph']))]+[('G',20)] for n in sys.argv[1][3:].split(',')],[])
    elif sys.argv[1]=='l8':P=[('G',20)]+[('s',str(c),int(j%3==2),LEN[c]) for j,c in enumerate('8263751426538147236')]+[('G',20)]
    elif sys.argv[1]=='ft':P=[('G',20)]+[('s',str(c),int(j%3==2),LEN[c]) for j,c in enumerate('82637514265')]+[('G',20),('X',('M1','S2'),58),('G',24),('H1',(0,0),14),('H2',(0,0),18),('G',16),('H1',(1,1),14),('H2',(1,1),18),('G',16),('K1',1,12),('K2',1,12),('K3',1,12),('K4',1,12),('G',14),('s','1',0,1,12),('s','5',0,1,11),('s','8',0,(1,0),12),('G',22),('X',('M2','S1'),58),('G',24),('u','4',0,12),('Vu','4',4),('s','5',1,10),('p','2',0,12),('Zp','2',3),('s','1',1,10),('s','8',0,14),('L',0,9),('L',1,14),('G',20),('h','5',0,15),('R','5',9),('G',22)]
    elif sys.argv[1]=='wk':P=[('G',20),('K1',1,12),('K2',1,12),('K3',1,12),('K4',1,12),('G',16),('s','8',0,14),('s','5',0,1,11),('s','2',0,1,10),('s','1',0,9),('s','4',1,9),('s','6',1,10),('G',18),('F1',1,8),('T',1,12),('G',26),('K1',0,12),('K2',0,12),('K3',0,12),('K4',0,12),('G',16)]
    elif sys.argv[1]=='st':P=[('G',20)]+[('A',(1,0),15)]*2+[('A',(-1,1),15)]*2+[('G',12),('s','5',0,(1,0),13),('s','2',0,(-1,0),10),('s','1',1,(-1,0),10),('s','4',1,(1,1),10),('s','8',0,(-1,1),12),('s','5',0,10),('G',20)]
    else:P=program()
    t0=time.time();T,tg,w,two,con,beats=build(P);print('samples',T,'beats',len(beats));p,q=solve(T,tg,w,two,con,beats,it=int(sys.argv[3]) if len(sys.argv)>3 else 2600);save(sys.argv[2],T,p,q,two,con,beats);print(round(time.time()-t0),'s')
