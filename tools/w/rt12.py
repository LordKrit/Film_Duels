# captured take (fit.py) -> Movie Duels skeleton
import sys,build as B;from build import *
from scipy.ndimage import maximum_filter1d
from scipy.interpolate import PchipInterpolator
import json
KW=36.5;ABSH=float(__import__('os').environ.get('ABSH','0'))
def seg2(p,u,q,v,L=38.):
    s,t=segc(p,u,q,v,L);return p+u*s-q-v*t,s,t
def lockfoot(p,toe,thr=.42,lift=1.1):
    # a planted foot stays where it is: runs of slow, low frames get one place, moves in between are kept
    n=len(p);q=p.copy();t=toe.copy();v=np.r_[0,np.linalg.norm(np.diff(gf(p[:,:2],2,axis=0),axis=0),axis=1)];low=p[:,2]-GROUND-4.5<lift;on=(gf(v,1.5)<thr)&low;i=0;runs=[]
    while i<n:
        if on[i]:
            j=i
            while j+1<n and on[j+1]:j+=1
            if j-i>=5:runs.append((i,j))
            i=j+1
        else:i+=1
    # a slow drift inside a run: cut it where it left its place by more than 3 units
    out=[]
    for a,b in runs:
        s=a
        for i in range(a,b+1):
            if np.linalg.norm(p[i,:2]-np.median(p[s:i+1,:2],0))>3.2:
                if i-s>=5:out.append((s,i-3))
                s=i+2
        if b-s>=4:out.append((s,b))
    arc=np.zeros(n)
    for (a,b),(c_,d_) in zip(out[:-1],out[1:]):   # a step leaves the floor
        m=np.linalg.norm(np.median(p[c_:d_+1,:2],0)-np.median(p[a:b+1,:2],0));top=(p[b:c_+1,2]-GROUND-4.5).max()
        if m>3.5 and c_-b>2:x=(np.arange(b,c_+1)-b)/(c_-b);arc[b:c_+1]=np.sin(np.pi*x)*max(0,min(3.2,1.2+.09*m)-top)
    d=np.zeros((n,3));w=np.zeros(n);ks=[];kv=[]
    for a,b in out:
        c=np.median(p[a:b+1],0);c[2]=GROUND+4.5
        for i in range(a,b+1):ks.append(i);kv.append(c-p[i])
        yw=np.arctan2(np.median(toe[a:b+1,1]),np.median(toe[a:b+1,0]));L=np.linalg.norm(np.median(toe[a:b+1,:2],0));t[a:b+1]=[np.cos(yw)*L,np.sin(yw)*L,np.median(toe[a:b+1,2])]
    if ks:
        ks=np.array(ks);kv=np.array(kv)
        for x in range(3):d[:,x]=np.interp(np.arange(n),ks,kv[:,x])
        q=p+d
        m=np.zeros(n,bool);m[ks]=True;s_=gf(q,1.2,axis=0);q=np.where(m[:,None],q,s_);q[:,2]=np.maximum(q[:,2],GROUND+4.5)+arc;tt=gf(t,1.5,axis=0);t=np.where(m[:,None],t,tt)
    return q,t,out
def footroll(an,toe,steps,pel,fw):
    '''the foot turns over heel, ball and toes (guide p. 16). degrees, heel up is positive; the ankle moves with it, the pivot stays. steps: when it leaves and when it lands'''
    n=len(an);f=nz(toe[:,:2]);b_=-((an-pel)[:,:2]*nz(fw[:,:2])).sum(1);ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1));base_=gf(15*ss((b_-5)/12),3);P=base_.copy();kp=None
    for j,(b,c) in enumerate(steps):
        i0,i1=int(b),min(n-1,int(np.ceil(c)));m=(an[i1]-an[i0])[:2];D=np.linalg.norm(m)
        if D<1.2:continue
        A=np.clip(D/21,.18,1);F=(m/D)@nz(f[(i0+i1)//2][None])[0];pl=steps[j-1][1] if j else -99;nl=steps[j+1][0] if j+1<len(steps) else n+99;l=max(b-8,pl+min(7,(b-pl)*.5));r=min(c+7,c+(nl-c)*.5);md=(b+c)/2
        if F>.4:v=[(b,34*A),(b+.28*(c-b),46*A),(md+.1*(c-b),12*A),(c,-19*A)]
        elif F<-.4:v=[(b,-9*A),(b+.25*(c-b),4*A),(md,14*A),(c,25*A)]
        else:v=[(b,22*A),(b+.28*(c-b),30*A),(md,14*A),(c,13*A)]
        bs=lambda x:base_[int(np.clip(x,0,n-1))];k=[(l,bs(l)*(l>pl+6 or not j))]+v+[(r,bs(r))];k=[q for i,q in enumerate(k) if i==0 or q[0]>k[i-1][0]+.3];i=np.arange(int(np.ceil(max(l,0))),int(min(r,n-1))+1);P[i]=PchipInterpolator([q[0] for q in k],[q[1] for q in k])(i)
    P=gf(P,.9);th_=np.radians(P);bl,h,q=5.0,4.5,1.8;up=th_>=0
    dx=np.where(up,bl-bl*np.cos(th_)+h*np.sin(th_),q*np.cos(th_)+h*np.sin(th_)-q);dz=np.where(up,h*np.cos(th_)+bl*np.sin(th_)-h,h*np.cos(th_)-q*np.sin(th_)-h)
    return an+np.c_[f*dx[:,None],dz],th_
def dump(T,M,meta):   # for the C tools
    import struct
    with open(f'/tmp/fg/c/{T}.bin','wb') as f:
        f.write(struct.pack('<ii',M.shape[1],M.shape[2]));[f.write(GL.name[k].encode()[:31].ljust(32,b'\0')) for k in range(M.shape[2])];f.write(np.array(PAR[:M.shape[2]],'<i4').tobytes());f.write(np.asarray(base)[:M.shape[2]].astype('<f4').tobytes());M.astype('<f4').tofile(f)
    with open(f'/tmp/fg/c/{T}.txt','w') as f:
        for x in meta['beats']:f.write('%s %s %d %d %d %s\n'%(x['kind']+('f' if x.get('film') else ''),x['line'] or '-',x['att'],x['t0'],x['t1'],x['how'] if isinstance(x['how'],int) else -1))
PT=[('pelvis','thoracic',.30,.35),('thoracic','cervical',.20,.55),('cervical','cranium',.081,1.3),('lfemurYZ','ltibia',.10,.433),('rfemurYZ','rtibia',.10,.433),('ltibia','ltalus',.0465,.433),('rtibia','rtalus',.0465,.433),('ltalus','ltalus',.0145,0),('rtalus','rtalus',.0145,0),('lhumerus','lradius',.028,.436),('rhumerus','rradius',.028,.436),('lradius','lhand',.016,.43),('rradius','rhand',.016,.43),('lhand','lhand',.006,0),('rhand','rhand',.022,0)];LEGB={'lfemurYZ','rfemurYZ','ltibia','rtibia','ltalus','rtalus'}
def comS(M,J,sc):      # centre of mass of the skeleton; the legs (not solved yet here) from the capture
    c=0;t=0;ij=dict(lfemurYZ=6,rfemurYZ=7,ltibia=8,rtibia=9,ltalus=10,rtalus=11)
    for a,b,m,f in PT:
        A,B_=[(sc(J[:,ij[x]]) if x in ij else pt(M,I(x))) for x in(a,b)];c=c+m*(A*(1-f)+B_*f);t+=m
    return c/t
def comF(z,w):         # and of the solved figure
    J=z['J'][:,w].astype(float);sm=z['sm'][:,w];h=J[:,6:8].mean(1);Z=z['Rc'][:,w,:,2];m=lambda a,b,f:J[:,a]*(1-f)+J[:,b]*f
    return .355*(h*.55+sm*.45)+.142*(sm+Z*.02)+.081*(sm+Z*.26)+.10*(m(6,8,.433)+m(7,9,.433))+.0465*(m(8,10,.433)+m(9,11,.433))+.0145*(J[:,12]*.4+J[:,10]*.6+J[:,13]*.4+J[:,11]*.6)+.028*(m(0,2,.436)+m(1,3,.436))+.016*(m(2,4,.43)+m(3,5,.43))+.006*(J[:,4]+J[:,5])+.012*(z['g'][:,w]+z['u'][:,w]*.05)
def retarget(T,rounds=5):
    z=np.load(f'/tmp/vp/{T}_fit.npz');J=z['J'].astype(float);n=len(J);a0=int(z['a0']);B.N=n;g=globals();meta=json.load(open(f'/tmp/vp/{T}.json'));CON=np.array([c[0]-a0 for c in meta['contact']])
    O0=J[:,:,6:8].mean((1,2))[:,:2].mean(0);out=[];st=[]
    form=meta.get('form');XM=None;ENDS=np.ones((n,2))
    if form:      # a form of its own: same floor, same points of touch as the general set
        BT=T[0]+'10';c0=np.load(f'/tmp/vp/{BT}_fit.npz')['J'].astype(float)[:,:,6:8].mean((1,2))[:,:2].mean(0);G0=np.fromfile(f'/tmp/fg/c/{BT}.out','<f4').reshape(2,n,-1,4,4).astype(float);XM=[]
        for i in CON:p_=[bpt(G0[w][i]) for w in(0,1)];u_=[bdr(G0[w][i]) for w in(0,1)];s__,t__=segc(p_[0],u_[0],p_[1],u_[1]);XM.append((p_[0]+u_[0]*s__+p_[1]+u_[1]*t__)/2)
        XM=np.array(XM)
        if form=='staff':import sys as _s;_s.path.insert(0,'/tmp/fg');import forms as FM;ln={b['t1']:(b['line'],b['att'],b['kind']) for b in meta['beats'] if b['line']};ENDS=np.ones((n,2));[ENDS.__setitem__((i,ln[i][1]),1. if ln[i][2]=='kh' else FM.end(ln[i][0],0)) or ENDS.__setitem__((i,1-ln[i][1]),1. if ln[i][2] in('p','q','kh') else FM.end(ln[i][0],1)) for i in CON if i in ln]
    for t_,p_,e_ in meta.get('ends',[]):ENDS[t_,p_]=e_
    live=np.zeros((2,n,3));hitm=np.zeros((2,n));rgh=np.random.default_rng(4);tt_=np.arange(n)
    ring=lambda c,per,dec:np.where(tt_>=c,np.exp(-np.maximum(tt_-c,0)/dec)*np.sin(2*np.pi*np.maximum(tt_-c,0)/per),0)
    for b in meta.get('beats',[]):
        k_,c,a_=b['kind'],b['t1'],b['att'];L_=max(c-b['t0'],1);hump=lambda c0,w0:np.exp(-.5*((tt_-c0)/w0)**2)
        if k_ in('s','k','p','q'):
            sg=rgh.choice([-1,1]);live[1-a_][:,0]-=np.radians(8)*ring(c,17,9);live[1-a_][:,1]+=sg*np.radians(5)*ring(c+1,19,9);live[1-a_][:,2]+=sg*np.radians(5)*ring(c,21,10)
            live[a_][:,0]-=np.radians(5)*ring(c,18,8)
        if k_ in('s','h','d','k','u','l','i','j','w','p','q'):live[a_][:,0]+=np.radians(5)*hump(c-L_*.55,L_*.16)-np.radians(9)*hump(c-1,L_*.17)      # chin up in the wind-up, down into the strike
        if k_ in('R','b1','b0','T','P2','Q2'):
            v=(1-a_) if k_ in('R','b1') else a_ if k_=='b0' else (a_ if b['how']==0 else 1-a_);c0=b['t0'] if k_ in('R','b1','b0','T') else c;live[v][:,0]+=np.radians(26 if k_ in('P2','T') else 14)*np.where(tt_>=c0,np.exp(-(tt_-c0).clip(0)/11.)*np.clip((tt_-c0)/3.,0,1),0);live[v][:,2]+=np.radians(9)*ring(c0,24,12);hitm[v]=np.maximum(hitm[v],np.where(tt_>=c0,np.exp(-(tt_-c0).clip(0)/16.),0))
        if k_=='Y':     # his head snaps round at every blow
            import sys as _q;_q.path.insert(0,'/tmp/fg');import aggr
            for j_,d_,ty_,by_ in aggr.EV_[b['mv'][0]]:
                if j_==b['mv'][1] and ty_ in(aggr.BLOW,aggr.FORCE,aggr.CUT,aggr.FLOOR):
                    wn_=a_ if b['how']==0 else 1-a_;v=1-(wn_ if by_==0 else 1-wn_);c0=c-2*d_;face=b['mv'][0] in('lp','lm','lh') and ty_==aggr.BLOW
                    live[v][:,0]+=np.radians(-20 if ty_==aggr.FLOOR else 24 if face else -16)*np.where(tt_>=c0,np.exp(-(tt_-c0).clip(0)/9.)*np.clip((tt_-c0)/3.,0,1),0);live[v][:,1]+=np.radians((22 if j_%2 else -22) if b['mv'][0]=='lp' else 6)*np.where(tt_>=c0,np.exp(-(tt_-c0).clip(0)/8.)*np.clip((tt_-c0)/3.,0,1),0);hitm[v]=np.maximum(hitm[v],np.where(tt_>=c0,np.exp(-(tt_-c0).clip(0)/14.),0))
        if k_ in('G','C','H1','H2','K1','K2','K3','X'):
            for q in(0,1):live[q][:,1]+=np.radians(rgh.uniform(-7,7))*hump((b['t0']+c)/2,L_*.22);live[q][:,2]+=np.radians(rgh.uniform(-5,5))*hump(b['t0']+L_*.6,L_*.25);live[q][:,0]+=np.radians(rgh.uniform(-5,4))*hump(b['t0']+L_*.4,L_*.2)
    W=dict(RC=[None,None],GW=[None,None],UW=[None,None],ONE=[None,None])
    for w in(0,1):
        L=np.exp(z['p_len'][w])*np.array([.185,.105,.50,.285,.255,.42,.41,.17]);Kz=29.2/(L[5]+L[6]);Rp=R.from_matrix(z['Rp'][:,w].astype(float));Rc=R.from_matrix(z['Rc'][:,w].astype(float))
        hip=J[:,w,6:8].mean(1);pel=np.c_[(hip[:,:2]-O0)*KW,GROUND+4.5+(hip[:,2]-.088)*Kz]
        an=[np.c_[(J[:,w,10+k,:2]-O0)*KW,GROUND+4.5+np.maximum(J[:,w,10+k,2]-.088,0)*Kz] for k in(0,1)]
        kn=[J[:,w,8+k]-J[:,w,6+k] for k in(0,1)];rol=[None,None];bal=[None,None];toe=[J[:,w,12+k]-J[:,w,10+k] for k in(0,1)]
        for k in(0,1):an[k],toe[k],rn=lockfoot(an[k],toe[k],thr=meta.get('lock',{}).get(str(w)+'lr'[k],.42));bal[k]=(an[k].copy(),rn);an[k],rol[k]=footroll(an[k],toe[k],[x[2:] for x in meta.get('steps',[]) if x[0]==w and x[1]==k],pel,-Rp.as_matrix()[:,:,1]);print('DT'[w],'lr'[k],'planted',len(rn),end=' ')
        two=z['two'][:,w];W['RC'][w]=Rc;W['ONE'][w]=gf(two,2)<.5
        st.append(dict(L=L,Kz=Kz,Rp=Rp,Rc=Rc,pel=pel,an=an,kn=kn,toe=toe,rol=rol,bal=bal,two=gf(two.astype(float),2.5),u=nz(z['u'][:,w].astype(float))))
    B.RC=W['RC'];B.ONE=W['ONE'];off=np.zeros((2,n,3))
    def spine(w):
        s=st[w];M=np.tile(np.eye(4),(n,NB,1,1));Rp,Rc=s['Rp'],s['Rc'];dR=(Rp.inv()*Rc).as_rotvec();sh_=lambda a,k:np.concatenate([np.repeat(a[:1],k,0),a[:-k]]);rot={I('pelvis'):Rp,I('lower_lumbar'):Rp*R.from_rotvec(sh_(dR,2)*.24),I('upper_lumbar'):Rp*R.from_rotvec(sh_(dR,1)*.60),I('thoracic'):Rc};pr=I('pelvis');pj={pr:s['pel'].copy()}
        for m in('lower_lumbar','upper_lumbar','thoracic'):c=I(m);pj[c]=pj[pr]+rot[pr].apply(base[c]-base[pr]);pr=c
        for c in pj:M[:,c]=about(rot[c].as_matrix(),pj[c],base[c])
        s['sc']=pj[th]+Rc.apply(np.array([0,.6,54.5])-base[th]);return M
    Ms=[spine(0),spine(1)]
    for w in(0,1):   # grip and elbows relative to the shoulders, scaled to his arms
        s=st[w];rs=J[:,w,1];g_=z['g'][:,w];ka=19.7/(s['L'][3]+s['L'][4]);shR=pt_bone(Ms[w],th,base[I('rhumerus')]);shL=pt_bone(Ms[w],th,base[I('lhumerus')])
        s['gr']=shR+(g_-rs)*ka;s['re']=nz(J[:,w,3]-rs);s['le']=nz(J[:,w,2]-J[:,w,0]);s['lw']=shL+(J[:,w,4]-J[:,w,0])*ka;
        if ABSH>0:      # a take: the hands go where they were in the picture, as far as his arms reach
            ws=lambda x:np.c_[(x[...,:2]-O0)*KW,GROUND+4.5+(x[...,2]-.088)*s['Kz']]
            for key_,sh0,t_ in(('gr',shR,ws(g_)),('lw',shL,ws(J[:,w,4]))):
                v_=s[key_]*(1-ABSH)+t_*ABSH-sh0;l_=np.linalg.norm(v_,axis=1,keepdims=True);s[key_]=sh0+v_*np.minimum(1,19.2/np.maximum(l_,1e-6))
        s['lf']=nz(J[:,w,4]-J[:,w,2]);W['GW'][w]=s['gr']-s['sc'];W['UW'][w]=s['u'].copy()
    B.GW=W['GW'];B.UW=W['UW'];idx=[pick(w) for w in(0,1)]
    # where his eyes are: a hand above the neck, forward of it
    def eyes(q):return pt_bone(Ms[q],th,base[I('cranium')])+np.array([0,0,3.])
    def body(w):
        s=st[w];o=1-w;M=spine(w);Rc=s['Rc'];yaww_=np.unwrap(np.arctan2(*(-Rc.as_matrix()[:,:2,1])[:,::-1].T))
        # head: on the other man, with a life of its own (60 samples a second)
        tgt=eyes(o);eye=eyes(w);d=tgt-eye;hy=np.arctan2(d[:,1],d[:,0]);pt0=np.arctan2(d[:,2],np.linalg.norm(d[:,:2],axis=1))
        ob=st[o]['gr']+W['UW'][o]*26-eye;gy=np.clip(wrap(np.arctan2(ob[:,1],ob[:,0])-hy),-.5,.5);gp=np.clip(np.arctan2(ob[:,2],np.linalg.norm(ob[:,:2],axis=1))-pt0,-.40,.40);LV=live[w];lv_=.40+.60*hitm[w]
        rel=wrap(hy+gf(gy,5)*.07-yaww_);lim=np.radians(84);rel=gf(np.clip(rel,-lim,lim),2.2);pt_=gf(np.clip(pt0+gp*.07,-.6,.5),3)
        vy=gf(np.gradient(yaww_),3)*60;rm=Rc.as_matrix();side_=np.arcsin(np.clip(rm[:,2,0],-1,1));tilt=np.clip(.55*side_-.022*vy,-.24,.24)+LV[:,2]*.8;late=np.clip(.004*vy,-.05,.05)
        Rh=Zr(yaww_+rel-late+LV[:,1]*.35+np.pi/2)*R.from_euler('x',-(pt_-.035+LV[:,0]*lv_)[:,None])*R.from_euler('y',-gf(tilt,2)[:,None]);dH=(Rc.inv()*Rh).as_rotvec();nn=np.linalg.norm(dH,axis=1,keepdims=True);mxn=np.radians(88);dH*=np.where(nn>mxn*.7,(mxn*.7+mxn*.3*np.tanh((nn-mxn*.7)/(mxn*.3)))/np.maximum(nn,1e-6),1)
        for nme,k in(('cervical',.52),('cranium',1.)):c=I(nme);p=PAR[c];q=Rc*R.from_rotvec(dH*k);j=pt_bone(M,p,base[c]);M[:,c]=about(q.as_matrix(),j,base[c])
        # arms: hands and fingers from the nearest real saber pose, the rest from the capture
        q=np.tile(np.eye(4),(n,NB,1,1));q[:,AB]=REL[idx[w]]
        for bn in [x for x in GL.ord if x in AB]:
            p=PAR[bn];Lq=q[:,bn] if p==th else np.linalg.inv(q[:,p])@q[:,bn];u_,_,v_=np.linalg.svd(Lq[:,:3,:3]);Rm=qsm(u_@v_,6.);jp=gf(np.einsum('nij,j->ni',Lq[:,:3,:3],base[bn])+Lq[:,:3,3],6,axis=0);M[:,bn]=M[:,p]@about(Rm,jp,base[bn])
        lrel=np.linalg.inv(M[:,HB])@M[:,HANDL[0]];uw=W['UW'][w];G_=s['gr']+off[w]
        def elbow(side,dirn,hand,sm):    # turn the arm round shoulder-wrist until the elbow is where it was filmed
            u_,m_,e_=I(side+'humerus'),I(side+'radius'),I(side+'hand');h=pt(M,u_);k=pt(M,m_);e=pt(M,e_);a=nz(e-h);v=nz((k-h)-a*((k-h)*a).sum(1,keepdims=True));t=dirn-a*(dirn*a).sum(1,keepdims=True);wt=np.clip(np.linalg.norm(t,axis=1)/.25,0,1);t=nz(t);an_=np.unwrap(np.arctan2((np.cross(v,t)*a).sum(1),(v*t).sum(1)));an_-=2*np.pi*np.round(np.median(an_)/(2*np.pi));an_=gf(an_*wt,sm)
            keep=M[:,hand].copy();rot_at(M,sub(u_),R.from_rotvec(a*an_[:,None]).as_matrix(),h);M[:,hand]=keep
        def grip(k):
            for _ in range(k):rot_at(M,HANDR,aim(bdr(M),uw),pt(M,I('rhand')));wr=pt(M,I('rhand'));ik2(M,I('rhumerus'),I('rradius'),I('rhand'),wr+G_-bpt(M),HANDR)
            rot_at(M,HANDR,aim(bdr(M),uw),pt(M,I('rhand')))
        grip(3);elbow('r',s['re'],HANDR,3)
        # roll of the hilt in the hand: the wrist follows the forearm
        fa=nz(pt(M,I('rhand'))-pt(M,I('rradius')));bend=np.degrees(np.arccos(np.clip((fa*uw).sum(1),-1,1)))
        v=np.einsum('nij,j->ni',M[:,HB,:3,:3],HX);rot_at(M,HANDR,R.from_rotvec(uw*rolldelta(uw,v,5.)[:,None]).as_matrix(),bpt(M));wr=pt(M,I('rhand'));fix_arm(M,'r',pt_after=wr,hand=HANDR);grip(2);elbow('r',s['re'],HANDR,3);calmarms(M,RA);grip(2)
        tw=s['two'];qa=qsm(lrel[:,:3,:3],6.);lp=gf(np.einsum('nij,j->ni',lrel[:,:3,:3],base[I('lhand')])+lrel[:,:3,3],6,axis=0);lrel=about(qa,lp,base[I('lhand')])
        for rnd in range(2):
            want=M[:,HB]@lrel;tl=np.einsum('nij,j->ni',want[:,:3,:3],base[I('lhand')])+want[:,:3,3]-(uw*6.2 if form=='staff' or (meta.get('staff') and w==1) else 0);cur=pt(M,I('lhand'));goal=tl*tw[:,None]+s['lw']*(1-tw)[:,None];ik2(M,I('lhumerus'),I('lradius'),I('lhand'),goal,HANDL);elbow('l',s['le'],HANDL,3)
            # free hand: straight on from the forearm
            FL=M[:,I('lradius'),:3,:3];cl=M[:,I('lhand'),:3,:3];wf=want[:,:3,:3]
            dl=R.from_matrix(wf@np.swapaxes(cl,1,2)).as_rotvec();free=R.from_matrix(FL@np.swapaxes(cl,1,2)).as_rotvec();rot_at(M,HANDL,(R.from_rotvec(dl*tw[:,None])*R.from_rotvec(free*(1-tw)[:,None]*.9)).as_matrix(),pt(M,I('lhand')))
            if rnd==0:calmarms(M,LA)
        return M,bend
    def meet(res):
        e=[];S=[]
        for i in CON:v,s_,t_=seg2(bpt(res[0][i]),bdr(res[0][i])*ENDS[i,0],bpt(res[1][i]),bdr(res[1][i])*ENDS[i,1]);e.append(v);S.append((s_,t_))
        return np.array(e),np.array(S)
    G=np.exp(-.5*((np.arange(n)[:,None]-CON[None])/5.)**2);U0=[u.copy() for u in W['UW']];td=np.zeros((2,n,3))
    for r_ in range(rounds):
        res=[];bd=[]
        for w in(0,1):M,b_=body(w);res.append(M);bd.append(b_)
        for w in(0,1):      # weight: the skeleton is built a little differently, so its centre of mass is put on the way of the solved one
            sc_=lambda x:np.c_[(x[...,:2]-O0)*KW,GROUND+4.5+(x[...,2]-.088)*st[w]['Kz']];dc=sc_(comF(z,w))-comS(res[w],J[:,w],sc_);dc=dc-gf(dc,40,axis=0)*np.array([.6,.6,1.]);lim_=np.linalg.norm(dc,axis=1,keepdims=True);dc*=np.minimum(1,3.2/np.maximum(lim_,1e-6));dc=gf(dc,1.5,axis=0);
            if r_<rounds-1:st[w]['pel']=st[w]['pel']+dc*[.8,.8,.5]
            elif w==0 or w==1:print('mass off cm',np.percentile(np.linalg.norm(dc[:,:2],axis=1)/.365,[50,95]).round(1),end=' ')
        e,S=meet(res)
        if r_==0:print('gap before',np.linalg.norm(e,axis=1).round(1))
        if r_==rounds-1:break
        if XM is not None:
            for w in(0,1):
                p_=bpt(res[w][CON]);b_=bdr(res[w][CON])*ENDS[CON,w][:,None];v=XM-p_;s__=(v*b_).sum(1);v=v-b_*s__[:,None];Wt=G/np.maximum(G.sum(1,keepdims=True),1);off[w]+=.5*(Wt@v);td[w]+=.5*(Wt@(v/np.maximum(s__,10)[:,None]*ENDS[CON,w][:,None]));W['UW'][w]=nz(U0[w]+td[w])
            continue
        Wt=G/np.maximum(G.sum(1,keepdims=True),1);k=Wt@e;S=np.maximum(S,10)
        for w,sg in((0,-1),(1,1)):
            off[w]+=sg*.25*k;td[w]+=sg*.25*(Wt@(e/S[:,w:w+1]*ENDS[CON,w][:,None]));W['UW'][w]=nz(U0[w]+td[w])
    if XM is not None:print('from the common points',[np.linalg.norm((lambda v,b:v-b*(v*b).sum(1,keepdims=True))(XM-bpt(res[w][CON]),bdr(res[w][CON])),axis=1).max().round(2) for w in(0,1)])
    print('gap after',np.linalg.norm(e,axis=1).round(1),'hands moved',np.percentile(np.linalg.norm(off,axis=2),[50,90,100]).round(1))
    kick=np.zeros(n)
    for c in CON:
        x=(np.arange(n)-c)/2.;kick=np.maximum(kick,np.where(x>0,np.minimum(x/1.6,1)*np.exp(-np.maximum(x-1.6,0)/2.6),0))
    ax=[];
    for w in(0,1):   # away from the other blade, felt in the picture as 7 degrees for the attacker and 5 for the defender
        o=1-w;d_=np.stack([np.array(segc(bpt(res[w][i]),bdr(res[w][i])*ENDS[i,w],bpt(res[o][i]),bdr(res[o][i])*ENDS[i,o]))*[ENDS[i,w],ENDS[i,o]] for i in CON]);a_=np.zeros((n,3))
        for j,c in enumerate(CON):
            i0=max(0,c-3);p1=bpt(res[w][i0])+bdr(res[w][i0])*d_[j][0];p0=bpt(res[w][c])+bdr(res[w][c])*d_[j][0];v=p1-p0;u=bdr(res[w][c]);r_=np.cross(u,v);r_=r_/max(np.linalg.norm(r_),1e-3);hi=CON[j+1] if j+1<len(CON) else n;a_[c:hi]=r_
        ax.append(a_)
    for w in(0,1):W['UW'][w]=R.from_rotvec(ax[w]*kick[:,None]*np.radians(7 if w==0 else 6)).apply(W['UW'][w])
    res=[body(w)[0] for w in(0,1)];e,_=meet(res);print('gap with recoil',np.linalg.norm(e,axis=1).round(1))
    for w in(0,1):   # legs
        s=st[w];M=res[w];names=(('lfemurYZ','ltibia','ltalus'),('rfemurYZ','rtibia','rtalus'));mx=(np.linalg.norm(base[I('ltibia')]-base[I('lfemurYZ')])+np.linalg.norm(base[I('ltalus')]-base[I('ltibia')]))*.99;sink=np.zeros(n)
        for k in(0,1):
            hip=pt_bone(M,I('pelvis'),base[I(names[k][0])]);h=np.linalg.norm((s['an'][k]-hip)[:,:2],axis=1);sink=np.maximum(sink,(hip[:,2]-s['an'][k][:,2])-np.sqrt(np.maximum(mx*mx-h*h,25)))
        s['sink']=gf(maximum_filter1d(np.maximum(sink,0),5),2);T_=np.tile(np.eye(4),(n,1,1));T_[:,2,3]=-s['sink'];M=np.einsum('nij,nbjk->nbik',T_,M)
        for k in(0,1):
            a,b_,c=[I(x) for x in names[k]];hip=pt_bone(M,I('pelvis'),base[a]);l1=np.linalg.norm(base[b_]-base[a]);l2=np.linalg.norm(base[c]-base[b_]);v=s['an'][k]-hip;l=np.clip(np.linalg.norm(v,axis=1),6,(l1+l2)*.997);v=nz(v)
            fw=-s['Rp'].as_matrix()[:,:,1];pole=s['kn'][k]-v*(s['kn'][k]*v).sum(1,keepdims=True)+fw*.05;pole=nz(pole-v*(pole*v).sum(1,keepdims=True));x=(l1*l1-l2*l2+l*l)/(2*l);hh=np.sqrt(np.maximum(l1*l1-x*x,.01));kn=hip+v*x[:,None]+pole*hh[:,None];an2=hip+v*l[:,None]
            fb=np.tile([0,-1.,0],(n,1));F0=frame(np.tile(base[b_]-base[a],(n,1)),fb);R1=frame(kn-hip,pole)@np.swapaxes(F0,1,2);F1=frame(np.tile(base[c]-base[b_],(n,1)),fb);R2=frame(an2-kn,pole)@np.swapaxes(F1,1,2);M[:,a]=about(R1,hip,base[a]);M[:,b_]=about(R2,kn,base[b_])
            for m in(('lfemurX','ltail'),('rfemurX','rtail'))[k]:M[:,I(m)]=M[:,a]
            t=s['toe'][k];yw_=np.unwrap(np.arctan2(t[:,1],t[:,0]));lift=np.clip((s['bal'][k][0][:,2]-GROUND-4.5-7)/4,0,1);pit=np.arctan2(-t[:,2],np.linalg.norm(t[:,:2],axis=1))-.36;pit=np.clip(pit,-.6,1.2)*gf(lift,3)+s['rol'][k];M[:,c]=about((Zr(gf(yw_,2)+np.pi/2)*R.from_euler('x',gf(pit,.6)[:,None])).as_matrix(),an2,base[c])
        M[:,I('Motion')]=M[:,I('pelvis')]
        for m in('face','ceyebrow','jaw','lblip2','leye','rblip2','ltlip2','rtlip2','reye'):M[:,I(m)]=M[:,I('cranium')]
        M[:,0]=np.eye(4);out.append(M)
        ft=[pt(M,I(x)) for x in('ltalus','rtalus')];sl=[np.linalg.norm(np.diff(f[:,:2],axis=0),axis=1) for f in ft];print('DT'[w],'sink',np.percentile(s['sink'],[50,95,100]).round(1),'slide',[np.percentile(np.r_[0,a[f[1:,2]<GROUND+4.9]],[50,90,97]).round(2) for a,f in zip(sl,ft)],'wrist bend',np.percentile(bd[w],[50,95]).round(0))
    M=np.array(out);np.savez_compressed(f'/tmp/vp/{T}_md.npz',M=M.astype('f4'),a0=a0,CON=CON);dump(T,M,meta);return M
if __name__=='__main__':
    for T in sys.argv[1:]:retarget(T)
