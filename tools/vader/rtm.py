# rtm.py: solved duel (metres) -> the skin matrices of a real model, on that model's OWN skeleton (stock _humanoid or vader_kenobi / vader_bf2)
import sys,numpy as np,struct;sys.path.insert(0,'/home/claude/v/fd/tools/w')
from jk import GLA,GLM;import tag as TG,armdp as AD
from scipy.spatial.transform import Rotation as R;from scipy.ndimage import gaussian_filter1d as gf
P='/mnt/user-data/uploads/players/';KW=36.5
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def fr(d,p):d=nz(d);p=nz(p-(p*d).sum(-1,keepdims=True)*d);return np.stack([d,p,np.cross(d,p)],-1)
def Tm(Rm,t):
    M=np.zeros(Rm.shape[:-2]+(4,4));M[...,:3,:3]=Rm;M[...,:3,3]=t;M[...,3,3]=1;return M
def ap(M,p):return np.einsum('...ij,...j->...i',M[...,:3,:3],p)+M[...,:3,3]
class Skel:
    def __init__(s,gla,cfgp,glm):
        s.G=G=GLA(gla);s.nb=G.nb;s.b=G.base[:,:3,3];s.i=lambda n:G.low[n.lower()];C={}
        for l in open(cfgp,encoding='latin1'):
            t=l.split()
            if len(t)>4 and t[1].isdigit():C[t[0]]=int(t[1])
        s.kids={}
        for x in range(s.nb):
            q=x
            while q>=0:s.kids.setdefault(q,[]).append(x);q=G.par[q]
        s.d=open(glm,'rb').read();s.HR=[b for b in range(s.nb) if G.name[b].lower().startswith(('r_d','rhand','righthand','rhang'))];s.HL=[b for b in range(s.nb) if G.name[b].lower().startswith(('l_d','lhand','lefthand','lhang'))]
        # blade in the space of the hand tag, taken from the stock skeleton and its measured axis
        A=np.array([-20.079641,-3.504111,37.484693]);B=np.array([-20.143368,-4.489259,37.644138]);A0=GLA(P+'_humanoid/_humanoid.gla');od=open(P+'Obiwan_Exile/model.glm','rb').read();T0,_=TG.tag(od,'*r_hand');pa,pb=[np.linalg.inv(T0)@np.r_[x,1] for x in(A,B)]
        T1,s.tb=TG.tag(s.d,'*r_hand');s.bp=(T1@pa)[:3];s.bd=nz((T1@pb-T1@pa)[:3])
        rows=[];rl=[]
        def fing(M,bs,wr,el,g,u):
            q=np.array([ap(M[x],s.b[x]) for x in bs])-g;al=q@u;rr=q-al[:,None]*u;d=np.linalg.norm(rr,axis=1);r=ap(M[wr],s.b[wr])-g;c_=nz(r-(r@u)*u);an=np.degrees(np.arccos(np.clip((rr/np.maximum(d,1e-6)[:,None])@c_,-1,1)));e=ap(M[el],s.b[el])-g
            return d.mean()+.02*(180-an.max()),al.mean(),float(nz(r-e)@u),float(np.linalg.norm(r-(r@u)*u))
        sel=lambda bs:[x for x in bs if G.name[x].lower().startswith(('r_d','righthand','l_d','lefthand')) and 'humb' not in G.name[x].lower() and not G.name[x].lower().startswith(('r_d1','l_d1'))]
        fr_b,fl_b=sel(s.HR),sel(s.HL);seen=set()
        for n,f in C.items():
            if f>=G.n or f in seen or not n.startswith('BOTH_'):continue
            seen.add(f);M=G.pose(f);g=ap(M[s.tb],s.bp);u=nz(M[s.tb][:3,:3]@s.bd);c,al,bd,w=fing(M,fr_b,s.i('rhand'),s.i('rradius'),g,u);rows.append((c+abs(al+4.3)*.5+max(0,.35-bd)*1.5+max(0,bd-.6)*2,n,f,round(c,2),round(al,1),round(bd,2),round(w,1)))
            c,al,bd,w=fing(M,fl_b,s.i('lhand'),s.i('lradius'),g,u)
            if abs(al+7.5)<5 and w<3.6 and not (len(s.HL)<12 and 'MD' in n):rl.append((c+abs(al+7)*.04+max(0,.1-bd)+max(0,bd-.7)*2,n,f,round(c,2),round(al,1),round(bd,2),round(w,1)))
        best=min(rows);bl=min(rl);print('left',bl)
        s.ref=G.pose(best[2]);LM=G.pose(bl[2]);RT=s.ref[s.tb]@np.linalg.inv(LM[s.tb]);
        for h in s.HL:s.ref[h]=RT@LM[h]
        s.lal=bl[4];s.fre=G.pose(C['BOTH_STAND1']);print(glm.split('/')[-2],'grip from',best[1:],'arm',[round(float(np.linalg.norm(s.b[s.i(a)]-s.b[s.i(c)])),2) for a,c in(('rhumerus','rradius'),('rradius','rhand'))],'leg',[round(float(np.linalg.norm(s.b[s.i(a)]-s.b[s.i(c)])),2) for a,c in(('rfemurYZ','rtibia'),('rtibia','rtalus'))],'hip',s.b[s.i('pelvis')][2].round(1),'ankle',s.b[s.i('rtalus')].round(1))
def ik(h,t,l1,l2,pole):
    v=t-h;l=np.linalg.norm(v,axis=1);lc=np.clip(l,abs(l1-l2)+.5,(l1+l2)*.998);d=nz(v);t=h+d*lc[:,None];pl=nz(pole-(pole*d).sum(1,keepdims=True)*d);x=(l1*l1-l2*l2+lc*lc)/(2*lc);return h+d*x[:,None]+pl*np.sqrt(np.maximum(l1*l1-x*x,.01))[:,None],t,l-lc
def retarget(sk,z,w,chin=0.,fps=60.):
    I=sk.i;b=sk.b;n=len(z['J']);up=np.array([0,0,.035]);J=(z['J'][:,w].astype(float)+up)*KW;Jo=(z['J'][:,1-w].astype(float)+up)*KW;g=(z['g'][:,w].astype(float)+up)*KW;u=nz(z['u'][:,w].astype(float));sm=(z['sm'][:,w].astype(float)+up)*KW
    o3=lambda A:R.from_matrix(A.astype(float));Rp,Rc=o3(z['Rp'][:,w]),o3(z['Rc'][:,w]);M=np.tile(np.eye(4),(n,sk.nb,1,1));two=gf(np.clip(z['two'][:,w].astype(float),0,1),3)
    leg=lambda a,c:np.linalg.norm(b[I(a)]-b[I(c)]);ll=leg('rfemurYZ','rtibia')+leg('rtibia','rtalus');kz=1. if __import__('os').environ.get('OWN') else ll/29.2;hip=J[:,6:8].mean(1).copy();hip[:,2]=4.5+(hip[:,2]-4.5)*kz
    ar=(leg('rhumerus','rradius')+leg('rradius','rhand'))/19.65
    dR=(Rp.inv()*Rc).as_rotvec();rot={'pelvis':Rp,'lower_lumbar':Rp*R.from_rotvec(dR*.24),'upper_lumbar':Rp*R.from_rotvec(dR*.6),'thoracic':Rc}
    def setb(nm,Rm,c):M[:,I(nm)]=Tm(Rm,c-np.einsum('nij,j->ni',Rm,b[I(nm)]))
    at=lambda nm,by:ap(M[:,I(by)],np.broadcast_to(b[I(nm)],(n,3)))
    # feet first: how deep the pelvis must be
    an=[J[:,10+k].copy() for k in(0,1)]
    for k in(0,1):an[k][:,2]=np.maximum(an[k][:,2],4.5)
    pr=None
    for it in range(2):
        pr=None
        for nm in('pelvis','lower_lumbar','upper_lumbar','thoracic'):c=hip if pr is None else at(nm,pr);setb(nm,rot[nm].as_matrix(),c);pr=nm
        if it==0:
            sk_=np.zeros(n)
            for k,s in((0,'l'),(1,'r')):h=at(s+'femurYZ','pelvis');q=np.linalg.norm((an[k]-h)[:,:2],axis=1);sk_=np.maximum(sk_,h[:,2]-an[k][:,2]-np.sqrt(np.maximum((ll*.9965)**2-q*q,20)))
            hip[:,2]-=gf(np.maximum(sk_,0),2)
    # head on the other man
    eye=at('cranium','thoracic')+[0,0,3];to=Jo[:,:2].mean(1)+[0,0,9.];d=to-eye;f=-Rc.as_matrix()[:,:,1];yc=np.unwrap(np.arctan2(f[:,1],f[:,0]));rel=(np.arctan2(d[:,1],d[:,0])-yc+np.pi)%(2*np.pi)-np.pi;rel=gf(np.clip(rel,-1.35,1.35),3);pt=gf(np.clip(np.arctan2(d[:,2],np.linalg.norm(d[:,:2],axis=1)),-.5,.45),4)-chin
    Rh=R.from_euler('z',(yc+rel+np.pi/2)[:,None])*R.from_euler('x',-pt[:,None]);dh=(Rc.inv()*Rh).as_rotvec()
    for nm,k_,p in(('cervical',.5,'thoracic'),('cranium',1.,'cervical')):setb(nm,(Rc*R.from_rotvec(dh*k_)).as_matrix(),at(nm,p))
    for nm in sk.kids[I('cranium')]:
        if nm!=I('cranium'):M[:,nm]=M[:,I('cranium')]
    for nm in('lclavical','rclavical'):M[:,I(nm)]=M[:,I('thoracic')]
    def clav(s_,sh_,to_,am):
        # the shoulder reaches: the collar bone turns towards the hand
        c=at(s_+'clavical','thoracic');v0=sh_-c;v1=v0+nz(to_-sh_)*am[:,None];l0=np.linalg.norm(v0,axis=1,keepdims=True);v1=nz(v1)*l0;ax=np.cross(v0,v1);sn=np.linalg.norm(ax,axis=1);an_=np.arctan2(sn,(v0*v1).sum(1));D=R.from_rotvec(nz(ax)*an_[:,None])
        setb(s_+'clavical',(D*Rc).as_matrix(),c);return c+v1
    # right arm: the hilt goes where the blades met, the hand rolls round it with the forearm
    tr=sk.ref[sk.tb];g0=ap(tr,sk.bp);u0=nz(tr[:3,:3]@sk.bd);w0=ap(sk.ref[I('rhand')],b[I('rhand')]);e0=ap(sk.ref[I('rradius')],b[I('rradius')]);sh=at('rhumerus','thoracic');el=J[:,3]-J[:,1];F0=fr(np.tile(u0,(n,1)),np.tile(e0-w0,(n,1)))
    hr0=sk.ref[I('rhand')][:3,:3]
    for it in range(2):
        X,P,wr,t_,e_,mi,Rf,angR,c0_,c_=AD.solve('r',sh,g,u,Rc.as_matrix(),b[I('rhand')],b[I('rradius')],leg('rhumerus','rradius'),leg('rradius','rhand'),hr0,w0,g0,u0,e0,fps=fps)
        if it==0:
            sh0=at('rhumerus','thoracic');am=gf(np.clip(np.linalg.norm(wr-sh0,axis=1)-(leg('rhumerus','rradius')+leg('rradius','rhand'))*.975,0,2.8),3*fps/60)
            if am.max()<.05:break
            sh=clav('r',sh0,wr,am)
    g_=g+(t_-wr)
    for h in sk.HR:
        bone=sk.G.name[h].lower()
        # the blade hangs on its own bone and stays on its line; palm and fingers give a little
        M[:,h]=(Tm(X,g_-np.einsum('nij,j->ni',X,g0)) if bone.startswith('rhang') else Tm(P,c_+(t_-wr)-np.einsum('nij,j->ni',P,c0_)))@sk.ref[h]
    sk.angR=angR
    def limb(a,c,e,h,k,t,pole,hand):
        B0=lambda x,y:np.tile(b[I(y)]-b[I(x)],(n,1));bk=np.tile([0,1.,0] if a.endswith('humerus') else [0,-1.,0],(n,1));p1=nz(pole)
        R1=fr(k-h,p1)@np.swapaxes(fr(B0(a,c),bk),1,2);R2=fr(t-k,p1)@np.swapaxes(fr(B0(c,e),bk),1,2);setb(a,R1,h);setb(c,R2,k);return R1,R2
    def uptw(s_,R1,h):
        # the shoulder end of the upper arm swings, the elbow end also turns
        x=R.from_matrix(R1);C_=R.from_matrix(M[:,I('thoracic'),:3,:3]);L_=C_.inv()*x;a0=nz(b[I(s_+'radius')]-b[I(s_+'humerus')]);q=L_.as_quat();tw=2*np.arctan2(q[:,:3]@a0,q[:,3]);tw=np.unwrap((tw+np.pi)%(2*np.pi)-np.pi);tw-=2*np.pi*np.round(np.median(tw)/(2*np.pi));M[:,I(s_+'humerusX')]=M[:,I(s_+'humerus')];setb(s_+'humerus',(x*R.from_rotvec(a0*(-tw*.65)[:,None])).as_matrix(),h)
    # the elbow points back in the bind pose, so its pole is the side the elbow is on
    R1,R2=limb('rhumerus','rradius','rhand',sh,e_,t_,e_-(sh+t_)/2,1);uptw('r',R1,sh)
    def twist(s,R2,k,t):
        ax=nz(b[I(s+'hand')]-b[I(s+'radius')]);D=(R.from_matrix(R2).inv()*R.from_matrix(M[:,I(s+'hand'),:3,:3])).as_quat();an_=2*np.arctan2(D[:,:3]@ax,D[:,3]);an_=np.unwrap((an_+np.pi)%(2*np.pi)-np.pi);an_-=2*np.pi*np.round(np.median(an_)/(2*np.pi));an_=np.clip(an_,-2.4,2.4)
        for nm,f_ in((s+'radiusX',.5),(s+'radius',.12)):
            Rm=R2@R.from_rotvec(ax*(an_*f_)[:,None]).as_matrix();j=k if nm==s+'radius' else k+(t-k)*.5
            M[:,I(nm)]=Tm(Rm,j-np.einsum('nij,j->ni',Rm,b[I(s+'radius')]+(b[I(s+'hand')]-b[I(s+'radius')])*(0 if nm==s+'radius' else .5)))
    twist('r',R2,e_,t_)
    # left arm: on the hilt, or free
    sl=at('lhumerus','thoracic');lh0=ap(sk.ref[I('lhand')],b[I('lhand')]);sl_=-6.9-sk.lal;lh0=lh0+u0*sl_;
    lr0=sk.ref[I('lhand')][:3,:3];le0=ap(sk.ref[I('lradius')],b[I('lradius')]) ;le0=lh0+(b[I('lradius')]-b[I('lhand')]);ll2=(leg('lhumerus','lradius'),leg('lradius','lhand'));QL=None;fr_=sl+(J[:,4]-J[:,0])*ar
    if two.max()>.05:
        sl0=sl
        for it in range(2):
            XL,PL,wl,tl,el_,mL,RL,angL,cl0,cl=AD.solve('l',sl,g_,u,Rc.as_matrix(),b[I('lhand')],b[I('lradius')],ll2[0],ll2[1],lr0,lh0,g0,u0,le0,w=two,palm=sk.lal+sl_,fps=fps)
            if it==0:
                am=gf(np.clip(np.linalg.norm(wl-sl0,axis=1)-sum(ll2)*.975,0,3.2)*(two>.03),4*fps/60)*np.clip(two*3,0,1)
                if am.max()<.05:break
                sl=clav('l',sl0,wl,am)
        from scipy.ndimage import maximum_filter1d as mf_
        sho=np.linalg.norm(wl-sl,axis=1)-sum(ll2)*.993;bad=np.maximum(AD.LIM['l'][0][2]-12-angL[0],angL[0]-AD.LIM['l'][0][3]-12)>0;rel_=gf(mf_((((sho>1.)|bad)&(two>.05)).astype(float),int(13*fps/60)|1),4*fps/60);two=two*(1-np.clip(rel_*1.4,0,1));fr_=sl+(J[:,4]-J[:,0])*ar;on=wl
        sk.two=two;sk.angL=angL;print('   left hand: lets go %.2f of the time, holds with two %.2f'%((rel_>.5).mean(),(two>.5).mean()))
        k2=(two*two*(3-2*two))[:,None];tg=on*k2+fr_*(1-k2);pl=(el_-sl)*k2+(J[:,2]-J[:,0])*(1-k2)
    else:tg=fr_;pl=J[:,2]-J[:,0];PL=None
    k,t,mil=ik(sl,tg,ll2[0],ll2[1],pl);R1,R2=limb('lhumerus','lradius','lhand',sl,k,t,k-(sl+t)/2,1);uptw('l',R1,sl)
    Hon=(PL@lr0 if PL is not None else R2);fh=sk.fre[I('lradius')][:3,:3].T@sk.fre[I('lhand')][:3,:3];Hf=R2@(R.from_rotvec(R.from_matrix(fh).as_rotvec()*.5).as_matrix());qc=lambda A_:(lambda q:q*np.cumprod(np.r_[1,np.where((q[1:]*q[:-1]).sum(1)<0,-1,1)])[:,None])(R.from_matrix(A_).as_quat());qa,qb=qc(Hf),qc(Hon);dt_=(qa*qb).sum(1);on_=two>.004;k0=0
    # taking and leaving the hilt: the hand turns one way and never flips
    while k0<n:
        if on_[k0]:
            k1=k0
            while k1+1<n and on_[k1+1]:k1+=1
            w_=two[k0:k1+1]*(1-two[k0:k1+1])+1e-6
            if (w_*dt_[k0:k1+1]).sum()<0:qb[k0:k1+1]*=-1
            k0=k1+1
        else:k0+=1
    ks_=(two*two*(3-2*two))[:,None];qm=qa*(1-ks_)+qb*ks_;nq=np.linalg.norm(qm,axis=1,keepdims=True);qm=np.where(nq>.15,qm/np.maximum(nq,1e-9),qb);H=R.from_quat(qm).as_matrix();setb('lhand',H,t)
    lo=lambda S,x:np.linalg.inv(S[I('lhand')])@S[x]
    for h in sk.HL:
        if h==I('lhand'):continue
        A,B_=lo(sk.ref,h),lo(sk.fre,h);dr=(R.from_matrix(B_[:3,:3]).inv()*R.from_matrix(A[:3,:3])).as_rotvec();Rm=(R.from_matrix(np.tile(B_[:3,:3],(n,1,1)))*R.from_rotvec(dr*two[:,None])).as_matrix();c=ap(A,b[h])*two[:,None]+ap(B_,b[h])*(1-two)[:,None];M[:,h]=M[:,I('lhand')]@Tm(Rm,c-np.einsum('nij,j->ni',Rm,b[h]))
    twist('l',R2,k,t)
    # legs
    for k_,s in((0,'l'),(1,'r')):
        h=at(s+'femurYZ','pelvis');kn=J[:,8+k_]-J[:,6+k_];pf=-Rp.as_matrix()[:,:,1]*.25;k,t,_=ik(h,an[k_],leg(s+'femurYZ',s+'tibia'),leg(s+'tibia',s+'talus'),kn+pf*KW*.1);limb(s+'femurYZ',s+'tibia',s+'talus',h,k,t,k-(h+t)/2,0)
        for x in(s+'femurX',s+'tail'):M[:,I(x)]=M[:,I(s+'femurYZ')]
        to=J[:,12+k_]-J[:,10+k_];yw=gf(np.unwrap(np.arctan2(to[:,1],to[:,0])),1.5);lf=np.clip((an[k_][:,2]-4.5)/5,0,1);pi=np.arctan2(-to[:,2],np.linalg.norm(to[:,:2],axis=1))-.42;pi=np.clip(pi,-.5,.9)*gf(lf,2)
        # toes of the bind pose point a little outwards
        fo=(R.from_euler('z',(yw+np.pi/2)[:,None])*R.from_euler('x',pi[:,None])).as_matrix();setb(s+'talus',fo,t)
    M[:,I('Motion')]=M[:,I('pelvis')];M[:,0]=np.eye(4)
    print('   arm short cm (max, share of frames >3): right %.1f %.2f left(two) %.1f %.2f'%(np.maximum(mi,0).max()/.365,(mi>1.1).mean(),(np.maximum(mil,0)*(two>.8)).max()/.365,(np.maximum(mil,0)*(two>.8)>1.1).mean()));sk.mi=mi;sk.mil=mil*(two>.8);return M,g_,u
