# shot.py NAME: one film shot -> both men in 3D, at the film's own timing. World: X picture right, Y away from the camera, Z up. Output like the solver: /tmp/vp/s_NAME_fit.npz + camera
import sys,json,pickle,cv2,numpy as np,jax,jax.numpy as jnp;from shotkeys import S
from scipy.ndimage import gaussian_filter1d as gf,median_filter as mf;from scipy.interpolate import PchipInterpolator as PC
C='/home/claude/v/';FPS=60.;TR=.518;BL=.92/1.13;OS=dict(luke_rotj=.95/1.13,Obiwan_Exile=1.01/1.13)   # the other man's size beside Vader, as in the game
P=dict(guard=dict(s=640,D=8,r=1,HV=.90,HO=.86,pV={750:72,775:60,804:42},pO={750:12},zf=0),
 wheel=dict(s=286,D=9,r=1,HV=.88,HO=.80,pV={884:40,930:40,936:35,942:55,946:68,950:62,958:50,964:35,968:45,972:62,978:58,986:50,996:42},pO={884:20,934:-10,940:-5,946:15,964:10,996:20}),
 press=dict(s=450,D=2.4,r=1.45,HV=.88,HO=.76,pV={4206:0,4218:-5,4224:-10,4236:-25,4245:-38,4254:-55,4263:-72,4266:-76,4269:-66,4273:-48},pO={4206:35}),
 hold=dict(s=700,D=7,r=1,HV=.88,HO=.72,pV={3675:42},pO={3675:20}),
 answer=dict(s=175,D=12,r=1,HV=.84,HO=.80,pV={2053:15,2056:42,2059:50,2062:12,2065:-5,2078:0},pO={2053:-25,2059:-40,2063:0,2067:-5,2071:-40,2075:0,2078:0}),
 heavy=dict(s=240,D=10,r=1,HV=.84,HO=.74,pV={5764:38,5770:36,5774:8,5780:0,5790:22,5796:34,5800:38,5804:5},pO={5764:5,5776:0,5782:-40,5788:-18,5792:0,5798:22,5804:0}))
def pan(clip,a,b,V):
    # how the camera itself moves: background flow, robust fit -> offset of the picture in pixels since the first frame
    c=cv2.VideoCapture(C+'c/'+clip+'.mp4');c.set(1,a);pr=None;off=[np.eye(3)]
    for f in range(a,b+1):
        im=cv2.cvtColor(c.read()[1],cv2.COLOR_BGR2GRAY)
        if pr is not None:
            p=cv2.goodFeaturesToTrack(pr,600,.004,12);M=None
            if p is not None and len(p)>20:
                q,st,_=cv2.calcOpticalFlowPyrLK(pr,im,p,None);ok=st[:,0]>0
                if ok.sum()>15:M,inl=cv2.estimateAffinePartial2D(p[ok],q[ok],ransacReprojThreshold=2)
            M=np.eye(2,3) if M is None or abs(M[:,2]).max()>60 or abs(np.hypot(M[0,0],M[1,0])-1)>.05 else M;off.append(np.r_[M,[[0,0,1]]]@off[-1])
        pr=im
    return np.array(off)
def body(clip,a,b,side,s):
    D=pickle.load(open(C+f't/{clip}.pkl','rb'));y0=float(D['y0']);R={0:{},1:{}}
    for f in range(a,b+1):
        x=D['f'].get(f)
        if x is None:continue
        K=[k for k,c in zip(x['K'],x['C']) if c>.3 and k[[5,6],2].min()>.3 and np.linalg.norm(k[5:7,:2].mean(0)-k[11:13,:2].mean(0))>.22*s]
        if not K:continue
        K=[k+np.array([0,y0,0]) for k in K];mx=[k[5:7,0].mean() for k in K]
        for w in(0,1):   # w 0 = Vader; side -1: he is on the right
            R[w].setdefault(f,[]);R[w][f]=K,mx
    return R[0]
def curve(d,a,b,t,sg):
    f=np.array(sorted(d));v=np.array([d[i] for i in f],float);v=mf(v,(5,)+(1,)*(v.ndim-1),mode='nearest') if len(f)>6 else v
    fr=np.arange(a,b+1);v=np.stack([np.interp(fr,f,v[:,j]) for j in range(v.shape[1])],1);v=gf(v,sg,axis=0,mode='nearest');return PC(fr,v,axis=0)(t)
def yaw(d,t):f=np.array(sorted(d),float);return np.interp(t,f,[d[int(i)] for i in f]) if len(f)<2 else np.interp(np.arange(0),[0],[0]) if 0 else gf(np.interp(t,f,[d[int(i)] for i in f]),5,mode='nearest')
def solve(N,rt=1):
    q=S[N];p=dict(P[N]);qs=OS[q['who']];p['HO']=p['HO']*qs;p['HV']={'answer':.925,'heavy':.93}.get(N,.955);SZ=(1.,qs);UP={'guard':.135,'wheel':.15,'press':.14,'hold':.12}.get(N,0.);STEP=N in('guard','wheel','press');a,b=q['a'],q['b'];fps=24.;T=int((b-a)/fps*FPS)+1;t=a+np.arange(T)*fps/FPS;s,D=p['s'],p['D'];x0,y0,x1,y1=q['crop'];cx,cy=(x0+x1)/2,(y0+y1)/2;sd=q['side'];fo=s*D
    off=np.repeat(np.eye(3)[None],b-a+1,0) if q['static'] else pan(q['clip'],a,b,None);tr=np.array([(np.linalg.inv(o)@np.array([cx,cy,1]))[:2]-[cx,cy] for o in off]);tr=gf(tr,1.5,axis=0,mode='nearest');tr=np.stack([np.interp(t,np.arange(a,b+1),tr[:,j]) for j in(0,1)],1)
    if N=='press':tr[:,1]=0
    B=body(q['clip'],a,b,sd,s);px={0:{},1:{}};
    # who is who: by the side they stand on, near to where they were
    last={}
    for f in sorted(B):
        K,mx=B[f];o=np.argsort(mx);
        if len(K)>=2:c={0:K[o[-1]] if sd<0 else K[o[0]],1:K[o[0]] if sd<0 else K[o[-1]]}
        else:
            if len(last)<2:continue
            w=min((0,1),key=lambda w:abs(last[w]-mx[0]));c={w:K[0]}
        for w,k in c.items():
            m=k[5:7,:2].mean(0);h=k[11:13,:2].mean(0);r=np.linalg.norm(m-h)/s/TR*(p['r'] if w else 1)
            if w in last and abs(last[w]-m[0])>.5*s:continue
            last[w]=m[0];v=(h-m)/np.linalg.norm(h-m);px[w][f]=np.r_[m,v,k[15:17,0].mean() if k[15:17,2].min()>.5 else np.nan,abs(k[15,0]-k[16,0]) if k[15:17,2].min()>.5 else np.nan]
    print(N,'frames',b-a+1,'Vader seen',len(px[0]),'other',len(px[1]),'camera drift px',np.abs(tr).max(0).round())
    ov=q.get('body',{})
    sm=[];hp=[];ft=[]
    dep=[0.,(p['r']-1)*D]
    for w in(0,1):
        d={f:v[:4] for f,v in px[w].items()};d.update({f:np.array(v,float) for (ww,f),v in ov.items() if ww==w});c=curve(d,a,b,t,2.2 if w==0 else 1.6);k=(D+dep[w])/fo
        if w==0:c[:,1]-=UP*fo/D
        X=(c[:,0]-cx+tr[:,0])*k;Z=-(c[:,1]-cy+tr[:,1])*k;v=c[:,2:4]/np.linalg.norm(c[:,2:4],axis=1,keepdims=True);v[:,1]=np.maximum(v[:,1],.35)
        m=np.c_[X,np.full(T,dep[w]),Z];h=m+np.c_[v[:,0],np.zeros(T),-v[:,1]]*TR*SZ[w];sm.append(m);hp.append(h)
        an=[x[5]*k for x in px[w].values() if np.isfinite(x[5])];ft.append(float(np.median(an)) if len(an)>4 else None)
    hc=p['HV']-np.median(hp[0][:,2]);dz=[hc,p['HO']-np.median(hp[1][:,2])]
    if N=='heavy':dz[1]=p.get('HO')-np.percentile(hp[1][:,2],60)
    print('  floor of the two men differs in the picture by cm %.0f'%((dz[0]-dz[1])*100*1.13));dH=[0,0]
    if STEP:raise_=dz[0]-dz[1];dz[1]=dz[0]
    else:raise_=0.
    for w in(0,1):
        H=hp[w][:,2]+dz[w];hi=.975 if w==0 else .905*qs+raise_;lo=(.86 if N=='answer' else .90) if w==0 else .50*qs+raise_;H2=np.clip(H,lo,hi);sm[w][:,2]+=dz[w]+H2-H;hp[w][:,2]=H2;dH[w]=H2-H
    ph=[np.radians(yaw(p['pV'],t) if len(p['pV'])>1 else np.full(T,list(p['pV'].values())[0])),np.radians(yaw(p['pO'],t) if len(p['pO'])>1 else np.full(T,list(p['pO'].values())[0]))]
    def frame(w,phi,sm_,h_):
        fx=sd*(1 if w==0 else -1);f=np.c_[fx*np.cos(phi),-np.sin(phi),np.zeros(T)];up=sm_-h_;up/=np.linalg.norm(up,axis=1,keepdims=True);l=np.cross(np.tile([0,0,1.],(T,1)),f);l-=(l*up).sum(1,keepdims=True)*up;l/=np.linalg.norm(l,axis=1,keepdims=True);return np.stack([l,np.cross(up,l),up],-1)
    Rc=[frame(w,ph[w],sm[w],hp[w]) for w in(0,1)];Rp=[]
    for w in(0,1):
        u_=hp[w]+np.array([0,0,1.])*.4+(sm[w]-hp[w])*.35;Rp.append(frame(w,ph[w]*.62,u_,hp[w]))
    shR=[sm[w]-Rc[w][:,:,0]*.16*SZ[w] for w in(0,1)];shL=[sm[w]+Rc[w][:,:,0]*.16*SZ[w] for w in(0,1)]
    # blades: what the picture says at the frames read by eye
    sc,ox,oy=q['T'];KF=[];
    for w,nm,dn in((0,'V','dv'),(1,'O','do')):
        k=np.array(sorted(q[nm]));v=np.array([q[nm][i] for i in k],float);ks=[k[0]]
        for i0,i1 in zip(k,k[1:]):
            if i1-i0>4:m_=int(np.ceil((i1-i0)/2));ks+=list(i0+(i1-i0)*np.arange(1,m_)/m_)
            ks.append(i1)
        ks=np.array(ks,float);v=PC(k,v,axis=0)(ks);k=ks;v=v*sc+np.array([ox,oy,ox,oy]);L=np.hypot(v[:,2]-v[:,0],v[:,3]-v[:,1]);mx=q.get('L'+nm,np.percentile(L,94));sg=np.array([q[dn][max([j for j in q[dn] if j<=i] or [min(q[dn])])] for i in k],float)
        i=np.clip(np.round((k-a)/fps*FPS).astype(int),0,T-1);tx=np.stack([np.interp(k,t,tr[:,0]),np.interp(k,t,tr[:,1])],1);kk=(D+dep[w])/fo
        hx=(v[:,0]-cx+tx[:,0])*kk;hz=-(v[:,1]-cy+tx[:,1])*kk+dz[w]+dH[w][i];dr=np.c_[v[:,2]-v[:,0],-(v[:,3]-v[:,1])]/np.maximum(L,1e-6)[:,None];ra=np.clip(L/mx,.12,1.);uy=sg*np.sqrt(np.maximum(1-ra**2,0));KF.append(dict(i=i,h=np.c_[hx,hz],u=np.c_[dr[:,0]*ra,uy,dr[:,1]*ra]))
    if N in('guard','hold','press'):   # who is only half seen: his body height may be off, take the hilt relative to the shoulders
        pass
    hit=np.array([int(round((h-a)/fps*FPS)) for h in q['hit']],int);two=np.array(q['two'],float)
    # start: depth just in front of the chest
    G0=np.zeros((T,2,3));U0=np.zeros((T,2,3));tt=np.arange(T)
    for w in(0,1):
        k=KF[w];G0[:,w,0]=np.interp(tt,k['i'],k['h'][:,0]);G0[:,w,2]=np.interp(tt,k['i'],k['h'][:,1]);fr=-Rc[w][:,:,1];pl=np.hypot(G0[:,w,0]-shR[w][:,0],G0[:,w,2]-shR[w][:,2]);G0[:,w,1]=shR[w][:,1]+fr[:,1]*np.sqrt(np.maximum(.45**2-pl**2,.0))*.8;v=np.stack([np.interp(tt,k['i'],k['u'][:,j]) for j in range(3)],1);U0[:,w]=v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),.05)
    A=lambda x:jnp.array(x,jnp.float32);shr=A(np.stack(shR,1));shl=A(np.stack(shL,1));hpj=A(np.stack(hp,1));smj=A(np.stack(sm,1));up_=A(np.stack([r[:,:,2] for r in Rc],1));fw_=A(np.stack([-r[:,:,1] for r in Rc],1))
    W=[1.,.22];nh=jnp.array([w for w in(0,1)]);hs=len(hit)
    free=np.ones(T)
    for h in hit:free[max(0,h-3):h+4]=0
    free=A(free)
    def seg(p1,d1,p2,d2):
        r=p1-p2;b_=(d1*d2).sum(-1);c_=(d1*r).sum(-1);f_=(d2*r).sum(-1);den=jnp.maximum(1-b_**2,1e-3);s_=jnp.clip((b_*f_-c_)/den,0,BL);t_=jnp.clip(b_*s_+f_,0,BL);s_=jnp.clip(b_*t_-c_,0,BL);return p1+d1*s_[...,None]-p2-d2*t_[...,None],s_,t_
    def clear(gp,up,lo,hi,r):
        S_=lo[:,None]+(hi-lo)[:,None]*jnp.linspace(0,1,6)[None,:,None];w_=S_-gp[:,None];c=jnp.clip((w_*up[:,None]).sum(-1),0,BL);return jnp.maximum(r-jnp.linalg.norm(w_-up[:,None]*c[...,None]+1e-6,axis=-1),0)**2
    sgn=jnp.sign  
    def loss(x,k):
        g=x['g'];u=x['u']/jnp.linalg.norm(x['u'],axis=-1,keepdims=True);L=0.
        for w in(0,1):
            K=KF[w];e=g[K['i'],w];L+=W[w]*(((e[:,0]-A(K['h'][:,0]))**2+(e[:,2]-A(K['h'][:,1]))**2)*400).mean();du=u[K['i'],w]-A(K['u']);L+=W[w]*((du[:,0]**2+du[:,2]**2)*60+du[:,1]**2*10).mean()
            wr=g[:,w]-u[:,w]*.10;d=jnp.linalg.norm(wr-shr[:,w]+1e-6,axis=-1);L+=(jnp.maximum(d-(.50 if w==0 else .53*qs),0)**2*2500+jnp.maximum(.20-d,0)**2*1500).mean()
            if two[w]>0:d=jnp.linalg.norm(g[:,w]-u[:,w]*.19-shl[:,w]+1e-6,axis=-1);L+=(jnp.maximum(d-.56,0)**2*1800).mean()
            fr=((g[:,w]-shr[:,w])*fw_[:,w]).sum(-1);L+=(jnp.maximum(.10-fr,0)**2*160).mean()
            for v in(0,1):
                st=.15 if v==w else 0.;L+=(clear(g[:,w]+u[:,w]*st,u[:,w],hpj[:,v],smj[:,v],.19).sum(-1)*900+clear(g[:,w]+u[:,w]*st,u[:,w],smj[:,v]+up_[:,v]*.08,smj[:,v]+up_[:,v]*.36,.17).sum(-1)*900).mean()*k
                lg=hpj[:,v]*jnp.array([1,1,.1]);L+=(clear(g[:,w]+u[:,w]*st,u[:,w],lg,hpj[:,v],.17).sum(-1)*(900 if v==w else 250)).mean()*k
        ac=lambda x:x[2:]-2*x[1:-1]+x[:-2]
        wt=jnp.array([1.,.8])[None,:,None];L+=((ac(g)**2)*wt).sum(-1).mean()*9000+((ac(u)**2)*wt).sum(-1).mean()*350
        L+=(jnp.diff(g,axis=0)**2).sum(-1).mean()*15
        v,s_,t_=seg(g[:,0],u[:,0],g[:,1],u[:,1]);d=jnp.linalg.norm(v+1e-6,axis=-1)
        if hs:L+=((v[hit]**2).sum(-1)*6000).mean()*k+(jnp.maximum(.12-s_[hit],0)**2+jnp.maximum(.12-t_[hit],0)**2).mean()*200
        L+=(jnp.maximum(.035-d,0)**2*free*9000).mean()*k
        # never change sides through each other
        r=g[:,0]-g[:,1];nn=jnp.cross(u[:,0],u[:,1]);sd_=(r*nn).sum(-1)/jnp.maximum(jnp.linalg.norm(nn+1e-6,axis=-1),.05);cl=jnp.exp(-(d/.10)**2)
        L+=(jnp.maximum(-(sd_[1:]*sd_[:-1]),0)*cl[1:]*cl[:-1]).mean()*k*4e4
        return L
    x=dict(g=A(G0),u=A(U0));m=jax.tree_util.tree_map(jnp.zeros_like,x);v=m;vg=jax.jit(jax.value_and_grad(loss))
    @jax.jit
    def step(x,m,v,i,k,lr):
        l,g=jax.value_and_grad(loss)(x,k);m=jax.tree_util.tree_map(lambda a,b:.9*a+.1*b,m,g);v=jax.tree_util.tree_map(lambda a,b:.999*a+.001*b*b,v,g);x=jax.tree_util.tree_map(lambda x,a,b:x-lr*(a/(1-.9**i))/(jnp.sqrt(b/(1-.999**i))+1e-8),x,m,v);x['u']=x['u']/jnp.linalg.norm(x['u'],axis=-1,keepdims=True);return x,m,v,l
    n=4000
    for i in range(1,n+1):x,m,v,l=step(x,m,v,i,min(1.,i/1500),.012*(1-i/n)**1.2+.0004)
    g=np.array(x['g'],float);u=np.array(x['u'],float)
    e=[np.hypot(*(g[KF[w]['i'],w][:,[0,2]]-KF[w]['h']).T) for w in(0,1)];an=[np.degrees(np.arccos(np.clip([(a_[[0,2]]@b_[[0,2]])/np.linalg.norm(a_[[0,2]])/np.linalg.norm(b_[[0,2]]) for a_,b_ in zip(u[KF[w]['i'],w],KF[w]['u'])],-1,1))) for w in(0,1)]
    vv,ss,_=seg(A(g[:,0]),A(u[:,0]),A(g[:,1]),A(u[:,1]));dd=np.linalg.norm(np.array(vv),axis=1);print('  loss %.3f'%l,'| Vader hilt off cm (median, 90%%) %.1f %.1f, blade angle off deg %.1f %.1f'%(np.median(e[0])*100,np.percentile(e[0],90)*100,np.median(an[0]),np.percentile(an[0],90)),'| other %.1f cm %.1f deg'%(np.median(e[1])*100,np.median(an[1])),'| touches cm',(dd[hit]*100).round(1),'| arm reach max',[round(float(np.linalg.norm(g[:,w]-u[:,w]*.1-shR[w],axis=1).max()),2) for w in(0,1)])
    # feet: they stand, and step only when the hips have moved on; one at a time
    J=np.zeros((T,2,14,3))
    for w in(0,1):
        fx=sd*(1 if w==0 else -1);h=hp[w];lead=1 if np.mean(ph[w])>-.15 else 0;st=ft[w] if ft[w] else (.34 if w==0 else .62);st=np.clip(st,.26,.36) if w==0 else np.clip(st,.35*qs,.80*qs);la=np.r_[h[18:],np.repeat(h[-1:],18,0)] if T>18 else h
        opp=hp[1-w]-h;opp[:,2]=0;opp=gf(opp,20,axis=0,mode='nearest');opp/=np.linalg.norm(opp,axis=1,keepdims=True);sdv=np.c_[-opp[:,1],opp[:,0],0*opp[:,0]]
        tg={}
        for k in(0,1):fr=(.5 if k==lead else -.5)*st;lat=(.09 if k==0 else -.09);tg[k]=h*[1,1,0]+[0,0,raise_*w]+opp*fr+sdv*lat
        pos={0:tg[0][0].copy(),1:tg[1][0].copy()};mv=None;F=np.zeros((T,2,3));YW=np.zeros((T,2))
        thr=.13 if w==0 else .11;dur=(24 if N not in('heavy','answer') else 15) if w==0 else 17
        for i in range(T):
            if mv is None:
                er={k:np.linalg.norm(tg[k][min(T-1,i+dur)]-pos[k]) for k in(0,1)};k=max(er,key=er.get)
                if er[k]>thr:mv=(k,i,pos[k].copy(),tg[k][min(T-1,i+dur)].copy())
            for k in(0,1):F[i,k]=pos[k]
            if mv:
                k,i0,p0,p1=mv;c=(i-i0+1)/dur;c2=c*c*(3-2*c);F[i,k]=p0+(p1-p0)*c2;F[i,k,2]=raise_*w+.055*np.sin(np.pi*c)*min(1,np.linalg.norm(p1-p0)/.25)
                if c>=1:pos[k]=p1.copy();mv=None
        for k in(0,1):
            J[:,w,10+k]=F[:,k]+[0,0,.085*SZ[w]];tu=np.radians(8 if k==lead else 48)*(1 if k==0 else -1);yw=opp*np.cos(tu)+sdv*np.sin(tu);J[:,w,12+k]=J[:,w,10+k]+(yw*.16-[0,0,.06])*SZ[w]
        J[:,w,6]=h+Rp[w][:,:,0]*.0985*SZ[w];J[:,w,7]=h-Rp[w][:,:,0]*.0985*SZ[w];J[:,w,0]=shL[w];J[:,w,1]=shR[w];J[:,w,5]=g[:,w]-u[:,w]*.075;f=-Rc[w][:,:,1];l=Rc[w][:,:,0];U_=Rc[w][:,:,2]
        han=shL[w]-np.array([0,0,1.])*.47*SZ[w]+l*.10+f*.05;J[:,w,4]=(g[:,w]-u[:,w]*.17)*two[w]+han*(1-two[w])
        def ik(a_,c_,l1,l2,po):
            v=c_-a_;L=np.linalg.norm(v,axis=1,keepdims=True);Lc=np.clip(L,.05,(l1+l2)*.998);dn=v/L;x_=(l1*l1-l2*l2+Lc*Lc)/(2*Lc);po=po-(po*dn).sum(1,keepdims=True)*dn;po/=np.linalg.norm(po,axis=1,keepdims=True)+1e-9;return a_+dn*x_+po*np.sqrt(np.maximum(l1*l1-x_*x_,0))
        J[:,w,3]=ik(J[:,w,1],J[:,w,5],.299*SZ[w],.24*SZ[w],-np.array([0,0,1.])*1.+(-l)*.45-f*.15);J[:,w,2]=ik(J[:,w,0],J[:,w,4],.299*SZ[w],.24*SZ[w],-np.array([0,0,1.])*1.+l*.6-f*.12)
        for k in(0,1):J[:,w,8+k]=ik(J[:,w,6+k],J[:,w,10+k],.403*SZ[w],.397*SZ[w],(J[:,w,12+k]-J[:,w,10+k])*[1,1,0]*3+opp*.3)
    camx=np.c_[tr[:,0]*D/fo,np.full(T,-D),-tr[:,1]*D/fo+hc] ;half=(x1-x0)/2/fo
    np.savez(f'/tmp/vp/s_{N}_fit.npz',J=J.astype('f4'),g=g.astype('f4'),u=u.astype('f4'),sm=np.stack(sm,1).astype('f4'),Rp=np.stack(Rp,1).astype('f4'),Rc=np.stack(Rc,1).astype('f4'),two=np.tile(two,(T,1)).astype('f4'),cam=camx,qs=qs,raise_=raise_,fov=np.degrees(2*np.arctan(half)),t=t,hit=hit)
if __name__=='__main__':
    for n in sys.argv[1:] or S:solve(n)
