# vset.py: Vader's full set on the shared time line of all forms (16435 frames for either role). film poses in between, the common points of touch kept
import sys,numpy as np,jax,jax.numpy as jnp,collections;from scipy.ndimage import gaussian_filter1d as gf,maximum_filter1d as mxf;from scipy.spatial.transform import Rotation as R
K=36.5;N=16435;FL=0.
import world4 as W4,legs4 as L4;_B=np.load('/tmp/vs/base.npz');import base as BA;TB=[l.split() for l in BA.table()];PT=BA.path();BW=W4.build(_B,PT);SH=.13
def con(w):
    '''contact points in his scale (metres)'''
    o={}
    for a in TB:
        if a[0]=='contact':
            f=int(a[1]);p=np.array([float(a[3]),float(a[4]),float(a[5])+27.53]);po=PT[f,(1-w)*4:(1-w)*4+2];o[f]=np.r_[(W4.DS*po+p[:2]-po)/W4.SC,W4.ZF+(p[2]-W4.ZF)/W4.SC]/K
    return o
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
# film: hilt from the middle of the shoulders (ahead, to his left, up; metres), blade, turn of the chest (+ = he shows him the right side)
GUARD=((.35,.03,-.25),(.72,.40,.57),41)                                        # Empire 804-884
W1={0:((.18,.24,0.18),(-.80,.32,.51),58),7:((.08,.26,0.16),(-.93,.34,.12),60),6:((.08,.26,0.05),(-.82,.52,-.20),58),5:((.20,.24,-0.10),(-.77,.36,-.50),52),4:((.18,.08,-0.36),(-.35,.90,.15),52),   # the wheel, Empire 942-972
    1:((.08,-.34,0.08),(-.30,-.75,.58),-22),2:((.08,-.34,-0.07),(-.34,-.90,.20),-26),3:((.18,-.28,-0.24),(-.30,-.92,-.18),-22)}                                   # over the right shoulder, Empire 4263-4269
W2={0:((.16,-.14,.32),(-.76,-.38,.50),-26),1:((.09,-.17,.08),(-.86,-.27,.43),-36),2:((.18,-.19,-.05),(-.80,-.56,.14),-34),3:((.18,-.20,-.20),(-.62,-.70,-.30),-32),   # both hands: SC 38 5764-5798, Kenobi 2056-2060
    7:((.16,.12,.26),(-.80,.38,.46),38),6:((.16,.16,.05),(-.80,.55,.05),38),5:((.18,.12,-.16),(-.70,.60,-.36),36),4:((.20,-.10,-.34),(-.05,-.95,.10),-10)}
def frames(kinds):return [(a[0],int(a[1]),int(a[2]),int(a[3]),int(a[4]),int(a[5]),int(a[6]),int(a[7])) for a in TB if a[0] in kinds and len(a)>=8]
def runs(cut):s=[0]+list(np.flatnonzero(cut))+[N];return [(a,b) for a,b in zip(s,s[1:]) if b>a]
def smooth(x,sg,RU):
    y=np.array(x,float)
    for a,b in RU:y[a:b]=gf(y[a:b],sg,axis=0,mode='nearest') if b-a>1 else y[a:b]
    return y
RAW=False;WF=1.6
def setup(w):
    o=1-w;B=BW[w][0];get=lambda f,k,q=w:B[f'{f}_{q}_{k}'].astype(float)
    pel=get('STRIKES','pelvis');cut=np.r_[False,np.linalg.norm(np.diff(pel,axis=0),axis=1)>14];RU=runs(cut)
    STY=np.zeros(N);TWO=np.zeros(N);DJ=np.zeros(N);KEY=[];TOU={};notes=collections.Counter()
    ids=('strike','stepl','stepr','sidel','sider','press','riposte','answer','parry')
    for k,ln,fm,sw,who,a,t,e in frames(ids):
        STY[a:e+1]=1;notes[k]+=1
        if k=='press':TWO[a:e+1]=1;DJ[a:e+1]=1
        TOU[t]=1;two=k=='press'
        if who==w:                                             # he strikes
            p=(W2 if two else W1)[ln];n=t-a;first=fm==-1;amp=1. if first or two else (.80 if n>=11 else .62);KEY.append((t-max(4,round(n*.45)),p,amp,1.2,two));
            if first and n>=11:KEY.append((a+1,GUARD,1.,.8,False))
        elif fm==-1:                                           # he waits, and answers late and small
            for i in range(a,max(a+1,t-6),2):KEY.append((i,GUARD,1.,.7,False))
    for k,ln,fm,sw,who,a,t,e in frames(('dodge','land')):
        TOU[t]=1
        if who==w:STY[a:t+3]=1;n=t-a;KEY.append((t-max(4,round(n*.45)),W1[ln],1.,1.2,False));KEY.append((a+1,GUARD,1.,.8,False))
    for k,ln,fm,sw,who,a,t,e in frames(('out',)):
        STY[t:e+1]=1
        for i in range(e-6,e+1,2):KEY.append((i,GUARD,1.,1.,False))
    for k,ln,fm,sw,who,a,t,e in frames(('hold','strafe','circle','stance')):
        STY[a:e+1]=1
        for i in range(a+(6 if k=='stance' else 2),e+1,3):KEY.append((i,GUARD,1.,.8,False))
    for k,ln,fm,sw,who,a,t,e in frames(('retreat',)):
        STY[a:e+1]=1
        for i in range(a+3,e+1,3):KEY.append((i,GUARD,1.,.5,False))
    for k,ln,fm,sw,who,a,t,e in frames(('exit',)):            # no flourish: he steps back and stands
        STY[a:e+1]=1
        for i in range(a+5,e+1,3):KEY.append((i,GUARD,1.,1.,False))
    for k,ln,fm,sw,who,a,t,e in frames(('lock','knee')):DJ[a:e+1]=1;TWO[a:e+1]=1;STY[a:e+1]=0;TOU[t]=1
    for a in TB:
        if a[0]=='contact':TOU[int(a[1])]=1
    # moves in which the hips turn right round: the whole body goes with them, the chest is not held forward
    ax0=B[f'STRIKES_{o}_pelvis'].astype(float)-pel;ax0[:,2]=0;ax0=nz(ax0);turn=np.zeros(N)
    for f_ in('MAKASHI','DJEMSO'):q=-get(f_,'Rp')[:,:,1];q[:,2]=0;turn=np.maximum(turn,np.degrees(np.arccos(np.clip((nz(q)*ax0).sum(1),-1,1))))
    for a in frames(('strike','out','dodge','land','break','stepl','stepr','sidel','sider','parry','riposte','answer','press','hold','strafe','circle','stance','exit','retreat')):
        if turn[a[5]:a[7]+1].max()>100:
            STY[a[5]:a[7]+1]=0;KEY=[k for k in KEY if not a[5]<=k[0]<=a[7]];notes['turning '+a[0]]+=1
    K_=STY<.5;DJ[K_]=1
    import os,pickle
    FM={i:q for i,q in pickle.load(open(f'/tmp/vs/mesh_{w}.pkl','rb'))[0].items() if STY[i]>.5} if os.path.exists(f'/tmp/vs/mesh_{w}.pkl') and not RAW else {};notes['film frames']=len(FM)
    # his own way to every shared touch (touchfit.py)
    TF=pickle.load(open('/tmp/vs/touch.pkl','rb')) if os.path.exists('/tmp/vs/touch.pkl') and not RAW else {};FIT={}
    for k,ln,fm,sw,who,a,t,e in frames(ids[:7]+('answer',)):
        if (w,'P' if k=='press' else 'S',ln,who==w) in TF:FIT[t]=TF[w,'P' if k=='press' else 'S',ln,who==w]
    for k,ln,fm,sw,who,a,t,e in frames(('dodge','land')):
        if who==w and (w,'S',ln,True) in TF:FIT[t]=TF[w,'S',ln,True]
    STAY=[]
    dj=smooth(DJ,2.5,RU);sty=smooth(STY,2.5,RU)
    # body: one-handed parts stand like the fencer's form (right side leads), pushing parts and falls like the heavy one
    m=lambda k:get('MAKASHI',k)*(1-dj[:,None])+get('DJEMSO',k)*dj[:,None]
    def mr(k):
        a=R.from_matrix(get('MAKASHI',k));b=R.from_matrix(get('DJEMSO',k));return a*R.from_rotvec((a.inv()*b).as_rotvec()*dj[:,None])
    P=m('pelvis');opp=B[f'STRIKES_{o}_pelvis'].astype(float)-P;opp[:,2]=0;D=np.linalg.norm(opp,axis=1,keepdims=True)/K;ax=nz(smooth(opp,4,RU));E=np.stack([ax,np.c_[-ax[:,1],ax[:,0],0*ax[:,0]],np.tile([0,0,1.],(N,1))],1)   # rows: ahead, left, up
    sh=ax*SH*K;P=P+sh;feet={k:m(k)+sh for k in('ltalus','rtalus','ltibia','rtibia')};Rp=mr('Rp');Rb=mr('Rc')
    # his own feet, and hips over nearly straight legs
    HIT=np.zeros(N);STR=np.zeros(N);kn=set()
    for a in TB:
        if len(a)>=8 and a[0] not in('p','twin','//','contact','event'):
            try:kn|={int(a[5]),int(a[6]),int(a[7])}
            except ValueError:pass
    for i in TOU:HIT[i]=1
    ki_=sorted(set(TOU)|{int(k[0]) for k in KEY if k[1] is GUARD});bl=np.zeros(N)
    for a_,b_ in RU:
        f=[i for i in ki_ if a_<=i<b_]
        if f:bl[a_:b_]=np.interp(np.arange(a_,b_),f,[HIT[i] for i in f])
    from scipy.ndimage import binary_opening as bo_,binary_closing as bc_
    _up=np.einsum('nij,nj->ni',E,Rb.as_matrix()[:,:,2])[:,2];_lo=np.minimum(feet['ltalus'][:,2],feet['rtalus'][:,2])/K
    fine=(P[:,2]/K>.76)&(_up>.88)&(_lo<L4.ANK+.05)&(turn<70)
    for a_ in frames(('hard',)):
        if a_[1] in(9,10,11,12,13,14,15,17+1) and False:fine[a_[5]:a_[7]+1]=0
    for a_,b_ in RU:fine[a_:b_]=bo_(bc_(fine[a_:b_],np.ones(5)),np.ones(11))
    STL=np.maximum(STY,fine.astype(float));stl=smooth(STL,2.5,RU);print('   own legs %.2f of the time (own blade %.2f)'%((STL>.5).mean(),(STY>.5).mean()))
    fr_=(STL>.5).astype(float)
    BK=np.zeros(N)
    for a_ in frames(('lock',)):BK[a_[5]+6:a_[7]-6]=1
    P=P-ax*(smooth(BK,2.5,RU)*.09*K)[:,None]
    P0=P.copy();WK=np.zeros(N,bool)
    for a_ in frames(('retreat','shove','recover','break','hard','land','dodge','evade')):WK[a_[5]:a_[7]+1]=1
    for a_,b_ in RU:P[a_:b_,:2]=gf(P[a_:b_,:2],1.6,axis=0,mode='nearest')
    F_,Yf,PIf,STEPS=L4.plan(P/K,E,RU,{k for k in kn if k<N},bl,smooth(fr_,1.2,RU),{k:v for k,v in feet.items()},B[f'MAKASHI_{w}_Rt'].astype(float),WK)
    zz=L4.height(P/K,F_,RU,.9965-.005*bl);sink=np.zeros(N)
    for i in sorted(TOU):
        for d,c_ in((-1,.4),(0,.9),(1,1.),(2,.8),(3,.5),(4,.2)):
            if 0<=i+d<N:sink[i+d]=max(sink[i+d],c_)
    zz=np.minimum(zz,1.000)-.018*smooth(sink,1.,RU);zz=smooth(np.minimum(zz,smooth(zz,3.,RU)+.010),1.3,RU);P[:,2]=(zz*stl+P0[:,2]/K*(1-stl))*K
    for j,s_ in enumerate('lr'):
        feet[s_+'talus']=F_[:,j]*K;ff=np.c_[np.cos(Yf[:,j]),np.sin(Yf[:,j]),np.zeros(N)];hp=P/K;tb_=(hp+F_[:,j])/2+ff*.10;feet[s_+'tibia']=(tb_*stl[:,None]+feet[s_+'tibia']/K*(1-stl)[:,None])*K
    Rtn=B[f'MAKASHI_{w}_Rt'].astype(float).copy()
    for j in(0,1):
        pt=.42+PIf[:,j];f3=np.c_[np.cos(Yf[:,j])*np.cos(pt),np.sin(Yf[:,j])*np.cos(pt),-np.sin(pt)];l3=np.c_[-np.sin(Yf[:,j]),np.cos(Yf[:,j]),np.zeros(N)];own_=np.stack([l3,-f3,np.cross(l3,-f3)],-1);k_=(fr_>.5);Rtn[k_,j]=own_[k_]
    # the trunk is one block: back a little to gather, forward into the blow, upright again
    LK={}
    for i in TOU:LK[i]=5.
    for k,ln,fm,sw,who,a,t,e in frames(ids+('dodge','land')):
        if who==w:LK[t]=15. if k=='press' else 11.;LK.setdefault(t-max(4,round((t-a)*.5)),-3.)
    for i,p,amp,wt,two_ in KEY:
        if p is GUARD:LK.setdefault(int(i),1.)
    for a_ in frames(('lock',)):
        for i in range(a_[5]+4,a_[7]-3,3):LK[i]=2.
    for a_ in frames(('shove','recover')):
        for i in range(a_[5]+2,a_[7]-1,4):LK.setdefault(i,4.)
    for i,q in FM.items():LK[i]=q[3]
    LN=np.full(N,1.)
    for a_,b_ in RU:
        f=[i for i in sorted(LK) if a_<=i<b_]
        if f:LN[a_:b_]=np.interp(np.arange(a_,b_),f,[LK[i] for i in f])
    LN=smooth(LN,1.3,RU)
    # chest
    fb=-np.einsum('nij,nj->ni',E,Rb.as_matrix()[:,:,1]);yb=np.degrees(np.arctan2(fb[:,1],fb[:,0]))
    for a_,b_ in RU:yb[a_:b_]=np.degrees(np.unwrap(np.radians(yb[a_:b_])));
    up=np.einsum('nij,nj->ni',E,Rb.as_matrix()[:,:,2])
    ky=collections.defaultdict(list);tb=sorted(TOU)
    for i in tb:ky[i].append((FIT[i]['yaw'] if i in FIT else (yb[i]+180)%360-180,1.))
    for i,p,amp,wt,two in KEY:ky[int(i)].append((p[2] if amp>.99 else p[2]*amp+np.interp(i,tb,[FIT[j]['yaw'] if j in FIT else yb[j] for j in tb])*(1-amp),1.))
    for i,q in FM.items():
        if i not in TOU:ky[i]=[(q[2],1.)]
    KEY=[k for k in KEY if int(k[0]) not in FM]
    y=yb.copy()
    for a,b in RU:
        f=np.array([i for i in sorted(ky) if a<=i<b]+[]);
        if len(f)<1:continue
        v=np.array([np.mean([q[0] for q in ky[i]]) for i in f]);y[a:b]=np.interp(np.arange(a,b),f,v)
    yb=(y+(yb-y+180)%360-180)*(sty>.001)+yb*(sty<=.001);y=y*sty+yb*(1-sty);y=smooth(y,1.9,RU) if 0 else y;fp=-np.einsum('nij,nj->ni',E,Rp.as_matrix()[:,:,1]);yp=np.degrees(np.arctan2(fp[:,1],fp[:,0]));dy=(y-yp+180)%360-180;y=smooth(yp+dy,0,RU) if 0 else yp+dy
    upv=up.copy();lean=np.radians(LN);u3=nz(np.c_[np.sin(lean),np.zeros(N),np.cos(lean)]);upv=nz(up*(1-stl*.92)[:,None]+u3*(stl*.92)[:,None]);
    # no blade through the helmet: the trunk gives way as one piece
    tilt=np.zeros((N,3))
    for it_ in range(4):
        uq_=nz(upv+tilt);uw_=np.einsum('nji,nj->ni',E,uq_);hc_=P+uw_*(.518+.255)*K;push=np.zeros((N,3));best=np.zeros(N)
        for f_ in('STRIKES','SORESU','DJEMSO'):
            go_,uo_=get(f_,'g',o),nz(get(f_,'u',o));p_=go_+uo_*3.5;s_=np.clip(((hc_-p_)*uo_).sum(1),0,29.);v_=hc_-p_-uo_*s_[:,None];d_=np.linalg.norm(v_,axis=1);n_=np.maximum(7.3-d_,0);k_=n_>best;best[k_]=n_[k_];v_=v_-0*v_;push[k_]=(v_/np.maximum(d_,.6)[:,None]*n_[:,None])[k_]
        if it_==0:print('   blade near the helmet: %d frames, own legs %d'%((best>1).sum(),((best>1)&(stl>.5)).sum()))
        pe_=np.einsum('nij,nj->ni',E,push);pe_[:,2]=0;pe_*=stl[:,None]
        w_=np.zeros(N)
        for a_,b_ in RU:
            q_=pe_[a_:b_];m_=np.abs(q_).max(1)
            tilt[a_:b_]+=gf(q_,2.2,axis=0,mode='nearest')*1.9/(.77*K)
        tilt=np.clip(tilt,-.24,.24)
    upv=nz(upv+tilt);TI=tilt;c,s=np.cos(np.radians(y)),np.sin(np.radians(y));f=np.c_[c,s,0*c];l=np.cross(np.tile([0,0,1.],(N,1)),f);l=nz(l-(l*upv).sum(1,keepdims=True)*upv);C=np.stack([l,np.cross(upv,l),upv],-1);C=np.einsum('nji,njk->nik',E,C)
    Rc=R.from_matrix(C);Rc=Rc*R.from_rotvec((Rc.inv()*Rb).as_rotvec()*(1-stl)[:,None])
    yy=np.radians(y*.55);tl=np.radians(LN*.55);uq=nz(np.c_[np.sin(tl),np.zeros(N),np.cos(tl)]+TI*.4);fq=np.c_[np.cos(yy),np.sin(yy),0*yy];lq=np.cross(np.tile([0,0,1.],(N,1)),fq);lq=nz(lq-(lq*uq).sum(1,keepdims=True)*uq);Q_=np.einsum('nji,njk->nik',E,np.stack([lq,np.cross(uq,lq),uq],-1));Rq=R.from_matrix(Q_);Rp=Rq*R.from_rotvec((Rq.inv()*Rp).as_rotvec()*(1-stl)[:,None])
    sm=P+(Rp.as_matrix()[:,:,2]*.42+Rc.as_matrix()[:,:,2]*.58)*.518*K
    # base blade, moved to his guard where the form he borrows stands in guard
    kq=smooth(mxf(HIT,7),1.5,RU)[:,None];g=m('g')*kq+m('g_own')*(1-kq)+sh*(1-kq);u=nz(m('u'));gl=np.einsum('nij,nj->ni',E,g-sm)/K;ul=np.einsum('nij,nj->ni',E,u);ref=[(np.array([.47,-.14,-.16]),nz(np.array([.79,.2,.58]))),(np.array([.32,-.1,-.17]),nz(np.array([.15,-.09,.98])))]
    gg=np.array(GUARD[0]);gu=nz(np.array(GUARD[1]));c_=np.zeros(N)
    for (a,b),k in zip(ref,(1-dj,dj)):c_=np.maximum(c_,k*np.exp(-(np.linalg.norm(gl+np.array([SH,0,0])-a,axis=1)/.13)**2-(np.linalg.norm(ul-b,axis=1)/.42)**2))
    for t,q in FIT.items():
        un=E[t].T@q['u'];g[t]=g[t]+u[t]*q['s0']*K-un*q['s']*K;u[t]=un;gl[t]=E[t]@(g[t]-sm[t])/K;ul[t]=q['u']
    T0=set(TOU);tm=np.zeros(N);tm[tb]=1;near=mxf(tm,5);c_=np.where(near>0,0,c_);c_=smooth(c_,1.5,RU)[:,None];gt=gl*(1-c_)+gg*c_;ut=nz(ul*(1-c_)+gu*c_)
    lw=np.linalg.norm(get('DJEMSO','lhand')-get('DJEMSO','g'),axis=1);two=np.where(TWO>0,1.,np.where(K_&(smooth(lw,1,RU)<13.5),1.,0.));two=smooth(two,2.2,RU)
    return dict(RU=RU,cut=cut,sty=sty,E=E,P=P,feet=feet,Rp=Rp,Rc=Rc,sm=sm,gt=gt,ut=ut,KEY=KEY,tb=np.array(tb),g=g,u=u,two=two,K_=K_,D=D[:,0],notes=notes,yb=yb,y=y,dj=dj,Rt=Rtn,LN=LN,STEPS=STEPS,bl=bl,TOU=TOU,FM=FM)
def solve(w,it=5000,REP=None):
    B=BW[w][0];S=setup(w);o=1-w;A=lambda x:jnp.array(x,jnp.float32);E=S['E'];sm=S['sm']/K;P=S['P']/K;Rc=S['Rc'].as_matrix();shR=sm-Rc[:,:,0]*.16;shL=sm+Rc[:,:,0]*.16;tb=S['tb'];print('role',w,dict(S['notes']),'runs',len(S['RU']),'styled',S['sty'].mean().round(2),'keys',len(S['KEY']),'touches',len(tb))
    loc=lambda v:np.einsum('nji,nj->ni',E,v);G=sm+loc(S['gt']);U=loc(S['ut'])
    if REP is not None:
        tset=set(tb.tolist())
        for i,g_,u_ in zip(*REP):
            if int(i) in tset:S['g'][int(i)]=g_*K;S['u'][int(i)]=u_
    # where the film poses rule, the borrowed motion only holds the frames near a touch
    wb=np.where(S['K_'],1.,.03);tm=np.zeros(N);tm[tb]=1;wb=np.maximum(wb,mxf(tm,3)*.0)
    ki=np.array([int(k[0]) for k in S['KEY']]);kg=[];ku=[];kw=[]
    pt=np.interp(np.arange(N),tb,tb)
    gl=np.einsum('nij,nj->ni',E,S['g']/K-sm);ul=np.einsum('nij,nj->ni',E,S['u'])
    for i,p,amp,wt,two in S['KEY']:
        i=int(i);g=np.array(p[0],float);u=nz(np.array(p[1],float))
        if amp<.99:j=tb[tb<=i];j=j[-1] if len(j) else i;g=g*amp+gl[j]*(1-amp);u=nz(u*amp+ul[j]*(1-amp)*.9)
        # a wind-up never asks for more than the wrist can turn in the time: at most 95 degrees from the last touch, 120 to the next one
        if p is not GUARD:
            for q,mxd in((tb[tb<i],95.),(tb[tb>i],120.)):
                if not len(q):continue
                q=q[-1] if mxd<100 else q[0]
                if abs(q-i)>9:continue
                b0=ul[q];an=np.degrees(np.arccos(np.clip(b0@u,-1,1)))
                if an>mxd:ax_=np.cross(b0,u);ax_=nz(ax_ if np.linalg.norm(ax_)>.05 else np.cross(b0,[0,0,1.]));u=R.from_rotvec(ax_*np.radians(mxd)).apply(b0)
        kg.append(sm[i]+E[i].T@g);ku.append(E[i].T@u);kw.append(wt)
    rp_=set(int(i) for i in REP[0]) if REP is not None else set()
    for i,q in S['FM'].items():                       # captured motion, frame by frame
        if i in rp_ or i in S['TOU']:continue
        ki=np.r_[ki,i];kg.append(sm[i]+E[i].T@q[0]);ku.append(E[i].T@q[1]);kw.append(WF)
    if REP is not None:       # comfort repair: frames where the wrist was asked too much get a blade nearby that the arm can do
        for i,g_,u_ in [q for q in zip(*REP) if int(q[0]) not in tset]:ki=np.r_[ki,int(i)];kg.append(g_);ku.append(u_);kw.append(2.5);wb[int(i)]=.02
    # after a blow his arm stands: the other man's blade gives, his does not
    ts_=set(tb.tolist())
    for i in tb:
        if S['sty'][i]<.5 or any((i+d) in ts_ or i+d>=N or S['cut'][min(i+d,N-1)] for d in range(1,8)) or i+2 in S['FM']:continue
        for d,wt_ in((2,2.),(3,1.)):kg.append(sm[i+d]+E[i+d].T@gl[i]);ku.append(E[i+d].T@ul[i]);kw.append(wt_);ki=np.r_[ki,i+d]
    kg=A(np.array(kg));ku=A(np.array(ku));kw=A(np.array(kw));kij=jnp.array(ki)
    G0=G.copy();U0=U.copy()
    for j,i in enumerate(ki):G0[i]=np.array(kg[j]);U0[i]=np.array(ku[j])
    known=np.zeros(N,bool);known[ki]=True;known[tb]=True;known[S['K_']]=True
    for i in tb:G0[i]=S['g'][i]/K;U0[i]=S['u'][i]
    for a,b in S['RU']:
        f=np.flatnonzero(known[a:b])+a
        if len(f)>1:
            for v in(G0,U0):
                for c in range(3):v[a:b,c]=np.interp(np.arange(a,b),f,v[f,c])
    U0=nz(U0+1e-4)
    ok2=A((~S['cut'][1:]).astype(float));c=S['cut'];hitm=np.ones(N);hitm[tb]=.06;ok3=A((~(c[1:-1]|c[2:])).astype(float)*hitm[1:-1]);TG=A(S['g'][tb]/K);TU=A(S['u'][tb]);tbj=jnp.array(tb)
    tn=np.zeros(N)
    for d in(-1,1):
        j=np.clip(tb+d,0,N-1);tn[j]=1
    OB=[(A(B[f'{f}_{o}_g']/K),A(B[f'{f}_{o}_u'])) for f in('STRIKES','SORESU')];op=A(B[f'STRIKES_{o}_pelvis']/K);os_=A((B[f'STRIKES_{o}_lhumerus']+B[f'STRIKES_{o}_rhumerus'])/2/K);myP=A(P);myS=A(sm);myU=A(Rc[:,:,2]);sR,sL=A(shR),A(shL);fw=A(-Rc[:,:,1]);two=A(S['two']);wbj=A(wb);sty=A(S['sty']);GT=A(np.where(S['K_'][:,None],S['g']/K,G));UT=A(np.where(S['K_'][:,None],S['u'],U))
    # K parts: borrowed blade, moved into his guard where that applies
    GT=A(G*S['K_'][:,None]+G*(~S['K_'])[:,None]);BL=.92/W4.SC;free=np.ones(N)
    for d in range(-2,3):free[np.clip(tb+d,0,N-1)]=0
    free=A(free*S['sty'])
    def clear(gp,up,lo,hi,r):
        s=lo[:,None]+(hi-lo)[:,None]*jnp.linspace(0,1,6)[None,:,None];w_=s-gp[:,None];c=jnp.clip((w_*up[:,None]).sum(-1),0,BL);return jnp.maximum(r-jnp.linalg.norm(w_-up[:,None]*c[...,None]+1e-6,axis=-1),0)**2
    def seg(p1,d1,p2,d2):
        r=p1-p2;b_=(d1*d2).sum(-1);c_=(d1*r).sum(-1);f_=(d2*r).sum(-1);den=jnp.maximum(1-b_**2,1e-3);s_=jnp.clip((b_*f_-c_)/den,0,BL);t_=jnp.clip(b_*s_+f_,0,BL);s_=jnp.clip(b_*t_-c_,0,BL);return jnp.linalg.norm(p1+d1*s_[:,None]-p2-d2*t_[:,None]+1e-6,axis=-1)
    lo_=jnp.array([1,1,.12])
    def loss(x,k):
        g=x['g'];u=x['u']/jnp.linalg.norm(x['u'],axis=-1,keepdims=True);L=(((g[tbj]-TG)**2).sum(-1)*2500+((u[tbj]-TU)**2).sum(-1)*300).sum()
        L+=(kw*(((g[kij]-kg)**2).sum(-1)*60+((u[kij]-ku)**2).sum(-1)*5)).sum();L+=(wbj*(((g-GT)**2).sum(-1)*60+((u-UT)**2).sum(-1)*8)).sum()
        d=jnp.linalg.norm(g-u*.10-sR+1e-6,axis=-1);L+=(jnp.maximum(d-.52,0)**2*600+jnp.maximum(.20-d,0)**2*400).sum();d=jnp.linalg.norm(g-u*.19-sL+1e-6,axis=-1);L+=(two*jnp.maximum(d-.55,0)**2*500).sum()
        L+=(sty*jnp.maximum(.10-((g-sR)*fw).sum(-1),0)**2*30).sum()
        L+=k*((clear(g+u*.15,u,myP,myS,.17).sum(-1)+clear(g+u*.15,u,myS+myU*.08,myS+myU*.36,.16).sum(-1))*160+clear(g+u*.15,u,myP*lo_,myP,.17).sum(-1)*60).sum()
        L+=k*(free*(clear(g,u,op,os_,.17).sum(-1)+clear(g,u,os_,os_+jnp.array([0,0,.32]),.15).sum(-1))*160).sum()
        for og,ou in OB:L+=k*(free*jnp.maximum(.045-seg(g,u,og,ou),0)**2*900).sum()
        ac=lambda x:x[2:]-2*x[1:-1]+x[:-2]
        L+=((ac(g)**2).sum(-1)*ok3).sum()*170+((ac(u)**2).sum(-1)*ok3).sum()*4.5;dg=(jnp.diff(g-myS,axis=0)**2).sum(-1);L+=(dg*ok2*sty[1:]).sum()*7+((jnp.diff(u,axis=0)**2).sum(-1)*ok2).sum()*.25
        return L
    x=dict(g=A(G0),u=A(U0));m=jax.tree_util.tree_map(jnp.zeros_like,x);v=m
    @jax.jit
    def step(x,m,v,i,k,lr):
        l,gr=jax.value_and_grad(loss)(x,k);m=jax.tree_util.tree_map(lambda a,b:.9*a+.1*b,m,gr);v=jax.tree_util.tree_map(lambda a,b:.999*a+.001*b*b,v,gr);x=jax.tree_util.tree_map(lambda x,a,b:x-lr*(a/(1-.9**i))/(jnp.sqrt(b/(1-.999**i))+1e-8),x,m,v);x['u']=x['u']/jnp.linalg.norm(x['u'],axis=-1,keepdims=True);return x,m,v,l
    for i in range(1,it+1):x,m,v,l=step(x,m,v,i,min(1.,i/(it*.4)),.012*(1-i/it)**1.2+.0003)
    g=np.array(x['g'],float);u=np.array(x['u'],float)
    # what is left at a touch goes: the last millimetres are spread over the neighbours
    dg=np.zeros((N,3));du=np.zeros((N,3))
    for i in tb:
        e=S['g'][i]/K-g[i];f=S['u'][i]-u[i]
        for d,c_ in((-2,.25),(-1,.65),(0,1.),(1,.65),(2,.25)):
            j=i+d
            if 0<=j<N and not S['cut'][min(i,j)+1:max(i,j)+1].any() and (j==i or not tn[j]>1):
                if abs(c_)>=0 and (np.abs(dg[j]).sum()==0 or d==0):dg[j]=e*c_;du[j]=f*c_
    print('  left at the touch cm',np.percentile(np.linalg.norm(S['g'][tb]/K-g[tb],axis=1)*100,[50,95,100]).round(2),'loss %.1f'%float(l));g=g+dg;u=nz(u+du)
    np.savez(f'/tmp/vs/v{w}.npz',g=g,u=u,sm=sm,P=P,Rc=Rc,Rp=S['Rp'].as_matrix(),two=S['two'],sty=S['sty'],cut=S['cut'],E=E,D=S['D'],**{k:v/K for k,v in S['feet'].items()},Rt=S['Rt'],LN=S['LN'],y=S['y'],K_=S['K_'],tb=tb)
    sty=S['sty'][1:]>.9;ok=~S['cut'][1:]&sty;v=np.linalg.norm(np.diff(g-sm,axis=0),axis=1)*30;print('  hand against chest m/s mean %.2f'%v[ok].mean(),'nearly still %.2f'%(v[ok]<.25).mean(),'reach max %.2f'%np.linalg.norm(g-u*.1-shR,axis=1)[S['sty']>.9].max(),'tip m/s at touch',np.percentile(np.linalg.norm(np.diff(g+u*.92,axis=0),axis=1)[tb-1]*30,[10,50,90]).round(1))
def tips(w):
    v=np.load(f'/tmp/vs/v{w}.npz');t=v['g']+v['u']*.92;q=np.linalg.norm(np.diff(t,axis=0),axis=1)*30;k=[q[a[6]-1] for a in frames(('strike','stepl','stepr','press')) if a[4]==w];pk=[q[a[5]:a[6]].max() for a in frames(('strike','stepl','stepr','press')) if a[4]==w];print('  his strikes: tip at touch',np.percentile(k,[10,50,90]).round(1),'peak',np.percentile(pk,[10,50,90]).round(1))
if __name__=='__main__':
    for w in(0,1):solve(w,int(sys.argv[1]) if len(sys.argv)>1 else 900)
    [tips(w) for w in(0,1)]
