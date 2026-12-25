from contact import *;import lib as LBR;from lib import BD as BD_;from lib import G as GL,I,NB,base,bpt,bdr,pt,HB,A
from scipy.interpolate import PchipInterpolator as PI
W0=[I(n) for n in('pelvis','lower_lumbar','upper_lumbar','thoracic','cervical','cranium')]
PAR=np.array(GL.par[:NB]);GROUND=3.0
def H(Rm,t):
    M=np.zeros(Rm.shape[:-2]+(4,4));M[...,:3,:3]=Rm;M[...,:3,3]=t;M[...,3,3]=1;return M
def about(Rm,c,b):  # skin matrix: bind joint b goes to c with rotation Rm
    return H(Rm,c-np.einsum('...ij,j->...i',Rm,b))
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def aim(a,b):
    a=nz(a);b=nz(b);c=np.cross(a,b);sn=np.linalg.norm(c,axis=-1);an=np.arctan2(sn,(a*b).sum(-1));return R.from_rotvec(c/np.maximum(sn,1e-9)[...,None]*an[...,None]).as_matrix()
def frame(d,p):  # columns: along d, towards the pole p
    d=nz(d);p=nz(p-(p*d).sum(-1,keepdims=True)*d);return np.stack([d,p,np.cross(d,p)],-1)
def qsm(Rm,s):
    q=R.from_matrix(Rm).as_quat();
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0:q[i]*=-1
    q=gf(q,s,axis=0);return R.from_quat(q).as_matrix()
kids={b:[x for x in range(NB)] for b in range(NB)}
def sub(b):
    o=[b]
    for x in GL.ord:
        if x<NB and PAR[x] in o:o.append(x)
    return o
OFF=np.zeros((2,N,3))       # small corrections of the grip, world units
cr=np.where(cr<10,cr*.6,cr-4.0*np.clip((14-cr)/4,0,1))
for w in(0,1):cr[w]=gf(cr[w],2)
# ---------- where they stand ----------
def spread(v,lim=38):  # no turn faster than a real cut: iterate a light filter where it is
    v=v.copy()
    for _ in range(12):
        a=np.degrees(np.arccos(np.clip((v[1:]*v[:-1]).sum(1),-1,1)));k=np.zeros(N);k[1:]=np.maximum(k[1:],a);k[:-1]=np.maximum(k[:-1],a);m=np.clip((k-lim)/20,0,1)
        if m.max()==0:break
        m=gf(m,1.)[:,None];w=gf(v,1.1,axis=0);w/=np.maximum(np.linalg.norm(w,axis=1,keepdims=True),1e-6);v=v*(1-m)+w*m;v/=np.linalg.norm(v,axis=1,keepdims=True)
    return v
P=[gf(z3['p%d'%w],1.1,axis=0) for w in(0,1)];Uv=[spread(slerpsm(z3['u%d'%w],.8)) for w in(0,1)]
def chest(w):
    # pelvis height and lean give the shoulder centre
    h=35.6-GROUND-cr[w];sp=RC[w].apply(np.tile([0,.6,18.9],(N,1)));return h,sp
hh=[chest(w) for w in(0,1)]
CP=[np.c_[pos[w],hh[w][0]+hh[w][1][:,2]] for w in(0,1)]
mid=(CP[0]+CP[1])/2;mid[:,2]=0
CP=[c-mid for c in CP]
from axis import axis
_an=np.radians(gf(axis(N),2.5));_D=np.load('s1.npz')['D'];_hv=_D[:,None]/2*np.stack([np.cos(_an),np.sin(_an)],-1)
CP[0][:,:2]=-_hv;CP[1][:,:2]=_hv
CF=[]
for c in CT:
    b=(1e9,)
    for f_ in range(c-3,c+4):
        i=f_-F[0];L=[]
        for w in(0,1):L.append((im(w,i,P[w][i]),im(w,i,P[w][i]+Uv[w][i]*LJ)))
        (a0,a1),(b0,b1)=L;t=np.linspace(0,1,60)[:,None];D=np.linalg.norm((a0+(a1-a0)*t)[:,None]-(b0+(b1-b0)*t)[None],axis=-1)
        if D.min()+3*abs(f_-c)<b[0]:b=(D.min()+3*abs(f_-c),i)
    CF.append(b[1])
CF=np.array(sorted(set(CF)))
GW=[view[w].apply(P[w]) for w in(0,1)];UW=[view[w].apply(Uv[w]) for w in(0,1)]
# the camera cannot see depth: blades tilt towards each other (their picture stays), bodies hardly move
DBG=__name__=='__main__'
sh=np.zeros((N,3));UW0=[u.copy() for u in UW];tip=np.zeros((2,N));gd=np.zeros((2,N));GW0=[g.copy() for g in GW];XK=np.r_[F[0]-20,F[CF],F[-1]+20]
import os
LIM=float(os.environ.get('LIM','24'))
LX,LY,TM,SM=[float(x) for x in os.environ.get('TUNE','14,4,30,1.6').split(',')]
hold=lambda k:gf(PI(XK,np.concatenate([k[:1],k,k[-1:]]))(F),SM,axis=0)
for it in range(14):
    e=[];S=[]
    for i in CF:
        p=[CP[w][i]+(sh[i]*(.5 if w else -.5)) +GW[w][i] for w in(0,1)];s_,t_=segc(p[0],UW[0][i],p[1],UW[1][i]);e.append(p[0]+UW[0][i]*s_-p[1]-UW[1][i]*t_);S.append((s_,t_))
    e=np.array(e);S=np.maximum(np.array(S),9.)
    print('it',it,e[:6,1].round(1),tip[0][CF][:6].round(1),S[:6,0].round(0)) if DBG else None
    if it==13:break
    for w in(0,1):   # first the hands (up to 7), then the tilt, by the lever where they cross
        g_=e[:,1]*(.5 if w else -.5);want=gd[w][CF]+.5*g_;new=np.clip(want,-7,7);dy=(g_-(new-gd[w][CF]))*LJ/S[:,w]*.7
        gd[w]=hold(new);tip[w]=np.clip(hold(tip[w][CF]+dy),-TM,TM);GW[w]=GW0[w].copy();GW[w][:,1]+=gd[w]
        v=UW0[w].copy();v[:,1]+=tip[w]/LJ;v=nz(v);UW[w]=v
    k=sh[CF]+e*np.array([.7,.2,0]);k[:,1]=np.clip(k[:,1],-LY,LY);k[:,0]=np.clip(k[:,0],-LX,LX)
    for j,i in enumerate(CF):   # keep a believable distance
        d=(CP[1][i]-CP[0][i]+k[j])[:2];l=np.linalg.norm(d);c=np.clip(l,24 if 1258<F[i]<1292 else 35,64);k[j,:2]+=d*(c/l-1)
    sh=hold(k)
UW=[spread(u,LIM) for u in UW]
print('tip depth',np.percentile(np.abs(tip[:,CF]),[50,75,90,100]).round(0))
CP=[CP[w]+sh*(.5 if w else -.5) for w in(0,1)]
d=CP[1]-CP[0];dist=np.linalg.norm(d[:,:2],axis=1);print('gap at contacts, horizontal/vertical',np.abs(np.hypot(e[:,0],e[:,1])).round(1)[:60],'\nvertical',e[:,2].round(1));print('distance',np.percentile(dist,[1,10,50,90,99]).round(0),'shift',np.linalg.norm(sh[CF],axis=1).round(0))
# keep the distance believable everywhere, contacts untouched
def clampd(CP):
    d=(CP[1]-CP[0])[:,:2];l=np.linalg.norm(d,axis=1);lo=gf(np.where((F>1262)&(F<1290),22.,33.),3);t=np.clip(l,lo,72);t=gf(t,1.5);k=(t/l-1)[:,None]*d;CP[1][:,:2]+=k/2;CP[0][:,:2]-=k/2;return CP
CP=clampd(CP);_a2=np.degrees(np.arctan2(*(CP[1]-CP[0])[:,1::-1].T));_da=np.abs((_a2-axis(N)+180)%360-180);print('angle off the film',np.percentile(_da,[50,75,90,100]).round(0));axisv=nz((CP[1]-CP[0])[:,:2]);AX=np.unwrap(np.arctan2(axisv[:,1],axisv[:,0]))
if __name__=='__main__':
    v=[np.linalg.norm(np.gradient(gf(c[:,:2],2,axis=0),axis=0),axis=1)*30 for c in CP];print('speed units/s',[np.percentile(x,[50,90,99]).round(0) for x in v]);print('fast',[(int(F[i]),int(v[0][i]),int(v[1][i])) for i in range(0,N,3) if max(v[0][i],v[1][i])>170])
# ---------- arms: nearest real pose ----------
L_=lib['L'].astype(float);LM_=GL.glob(L_);th=I('thoracic');ci=np.linalg.inv(LM_[:,th]);
def desc(b):return sub(b)
RA=desc(I('rclavical'))+desc(I('rhumerus'));LA=desc(I('lclavical'))+desc(I('lhumerus'));AB=RA+LA
REL=np.einsum('nij,nbjk->nbik',ci,LM_[:,AB])      # arm bones seen from the chest
key=[AB.index(I(n)) for n in('rhumerus','rradius','rhand','lhumerus','lradius','lhand')]
KQ=R.from_matrix(REL[:,key,:3,:3].reshape(-1,3,3)).as_quat().reshape(-1,len(key),4)
def pick(w,lt=None):
    gc=RC[w].inv().apply(GW[w])+SC0;uc=RC[w].inv().apply(UW[w]);K_=28;cand=np.zeros((N,K_),int);cost=np.zeros((N,K_))
    for t in(0,1):
        m=ONE[w]==(t==0);tr,ok=trees[t];q=fe(gc[m],uc[m]);d,i=tr.query(q,k=K_*6);
        # spread over different clips
        i=i[:,::6];d=d[:,::6];cand[m]=ok[i];cost[m]=(d/4)**2
    c=cost[0];bk=np.zeros((N,K_),int)
    for i in range(1,N):
        dq=np.abs(np.einsum('aki,bki->abk',KQ[cand[i]],KQ[cand[i-1]]));an=2*np.arccos(np.clip(dq,0,1));T=(np.minimum(an,1.6)**2).sum(-1)*9;t=c[None]+T;bk[i]=t.argmin(1);c=t.min(1)+cost[i]
    p=[int(c.argmin())]
    for i in range(N-1,0,-1):p.append(int(bk[i][p[-1]]))
    return cand[np.arange(N),p[::-1]]
def ik2arm(M,side,tgt):
    r=I(side+'radius');h=I(side+'hand');M[:,h]=M[:,r]@OLDH[side] if 0 else M[:,h];ik2(M,I(side+'humerus'),r,h,tgt,None)
def ik2(M,up,mi,en,tgt,moves):
    """move joint 'en' of the chain to tgt; M edited in place. moves: bones that hang on the end"""
    h=pt(M,up);k=pt(M,mi);e=pt(M,en);a=np.linalg.norm(k-h,axis=1);b=np.linalg.norm(e-k,axis=1);v=tgt-h;l=np.linalg.norm(v,axis=1);lc=np.minimum(l,(a+b)*.992);tgt=h+v*(lc/np.maximum(l,1e-6))[:,None];d=np.maximum(lc,np.abs(a-b)+1)
    d0=np.linalg.norm(e-h,axis=1);f_=lambda d:np.arccos(np.clip((a*a+b*b-d*d)/(2*a*b),-1,1));ax=np.cross(h-k,e-k);n=np.linalg.norm(ax,axis=1);ax=ax/np.maximum(n,1e-6)[:,None]
    Rm=R.from_rotvec(ax*(f_(d)-f_(d0))[:,None]).as_matrix();T=H(Rm,k-np.einsum('nij,nj->ni',Rm,k))
    for b_ in sub(mi):M[:,b_]=T@M[:,b_]
    e=pt(M,en);Rm=aim(e-h,tgt-h);T=H(Rm,h-np.einsum('nij,nj->ni',Rm,h))
    for b_ in sub(up):M[:,b_]=T@M[:,b_]
    return tgt,l-lc
def rot_at(M,bones,Rm,c):
    T=H(Rm,c-np.einsum('nij,nj->ni',Rm,c))
    for b in bones:M[:,b]=T@M[:,b]
HANDR=[I('rhand')]+[b for b in RA if GL.name[b].startswith('r_d')]+[HB];HANDL=[I('lhand')]+[b for b in LA if GL.name[b].startswith('l_d')]+[I('lhang_tag_bone')]
fin=[GL.name[b] for b in HANDR]
Zr=lambda a:R.from_euler('z',np.asarray(a)[:,None])
wrap=lambda a:(a+np.pi)%(2*np.pi)-np.pi
yaww=[np.radians(gf(yw[w],.8)) for w in(0,1)]     # chest heading in the world
def loc3(M,b):
    p=PAR[b];return np.linalg.inv(M[:,p])@M[:,b]
def body(w,armidx,left=None):
    o=1-w;M=np.tile(np.eye(4),(N,NB,1,1));Rc=RC[w];b=beta[w]
    y=yaw[w];yp=.8*np.interp(X_+2,X_,y)+.2*gf(y,8);t=np.radians(lean[w])*.35
    Rp=R.from_euler('z',-np.radians(b)[:,None])*R.from_rotvec(np.stack([-t[:,1],t[:,0],0*b],-1))*Zr(np.radians(yp+90))
    dR=(Rp.inv()*Rc).as_rotvec();mixR=lambda k:Rp*R.from_rotvec(dR*k)
    rot={I('pelvis'):Rp,I('lower_lumbar'):mixR(.22),I('upper_lumbar'):mixR(.58),I('thoracic'):Rc}
    # joint positions up the spine
    cen=np.array([0,.6,54.5]);z=35.6-GROUND-cr[w];pj={I('pelvis'):np.zeros((N,3))};pr=I('pelvis')
    for n in('lower_lumbar','upper_lumbar','thoracic'):
        c=I(n);pj[c]=pj[pr]+rot[pr].apply(base[c]-base[pr]);pr=c
    sc_=pj[pr]+rot[pr].apply(cen-base[pr]);org=np.c_[CP[w][:,:2]-gf(sc_[:,:2],1,axis=0),z];
    for c in pj:pj[c]=pj[c]+org;M[:,c]=about(rot[c].as_matrix(),pj[c],base[c])
    SCw=sc_+org
    # head: on the other man, as far as the neck goes
    tgt=CP[o]+np.array([0,0,4]);eye=pj[I('thoracic')]+Rc.apply(base[I('cranium')]-base[I('thoracic')]);d=tgt-eye;hy=np.arctan2(d[:,1],d[:,0]);rel=wrap(hy-yaww[w]);lim=np.radians(68)
    far=np.abs(rel)>np.radians(125);rel=np.where(far,0,np.clip(rel,-lim,lim));rel=gf(rel,2.2);pt_=np.clip(np.arctan2(d[:,2],np.linalg.norm(d[:,:2],axis=1)),-.6,.5);pt_=gf(pt_,2.5)
    face=yaww[w]+rel;Rh=Zr(face+np.pi/2)*R.from_euler('x',(pt_*.8+.03)[:,None]*-1)*R.from_euler('y',0)
    dH=(Rc.inv()*Rh).as_rotvec();n=np.linalg.norm(dH,axis=1,keepdims=True);dH*=np.minimum(1,np.radians(80)/np.maximum(n,1e-6))
    for nme,k in(('cervical',.45),('cranium',1.)):
        c=I(nme);p=PAR[c];q=Rc*R.from_rotvec(dH*k);j=pt_bone(M,p,base[c]);M[:,c]=about(q.as_matrix(),j,base[c])
    # arms from the matched poses, smoothed in time
    A=REL[armidx];q=np.tile(np.eye(4),(N,NB,1,1));q[:,AB]=A;Lq=np.zeros((N,len(AB),4,4))
    for j,bn in enumerate(AB):
        p=PAR[bn];Lq[:,j]=q[:,bn] if p==th else np.linalg.inv(q[:,p])@q[:,bn]
    for j,bn in enumerate(AB):
        u_,_,v_=np.linalg.svd(Lq[:,j,:3,:3]);Rm=qsm(u_@v_,3.2);jp=np.einsum('nij,j->ni',Lq[:,j,:3,:3],base[bn])+Lq[:,j,:3,3];Lq[:,j]=about(Rm,gf(jp,3,axis=0),base[bn])
    for bn in [x for x in GL.ord if x in AB]:
        j=AB.index(bn);p=PAR[bn];M[:,bn]=M[:,p]@Lq[:,j]
    # right hand onto the filmed blade
    if left is not None:left(M,'pre')
    G_=SCw+GW[w]+OFF[w];uw=UW[w]
    lrel=np.linalg.inv(M[:,HB])@M[:,HANDL[0]]     # left hand seen from the hilt
    rep=np.degrees(R.from_matrix(aim(bdr(M),uw)).magnitude());sh_=0
    def grip(n):
        for _ in range(n):
            rot_at(M,HANDR,aim(bdr(M),uw),pt(M,I('rhand')));wr=pt(M,I('rhand'));q=ik2(M,I('rhumerus'),I('rradius'),I('rhand'),wr+G_-bpt(M),HANDR)
        rot_at(M,HANDR,aim(bdr(M),uw),pt(M,I('rhand')));return q[1]
    sh_=grip(3)
    # the hand may roll round the hilt only slowly
    v=np.einsum('nij,j->ni',M[:,HB,:3,:3],HX);d=rolldelta(uw,v,3.);rot_at(M,HANDR,R.from_rotvec(uw*d[:,None]).as_matrix(),bpt(M));wr=pt(M,I('rhand'))
    # wrist stays under the hand: bring the arm to it
    fix_arm(M,'r',pt_after=wr,hand=HANDR);swivel(M,'r',HANDR,2.6);grip(2);calmarms(M,RA);grip(2)
    two=gf((~ONE[w]).astype(float),1.8)
    qa=qsm(lrel[:,:3,:3],3.);lp=gf(np.einsum('nij,j->ni',lrel[:,:3,:3],base[I('lhand')])+lrel[:,:3,3],3,axis=0);lrel=about(qa,lp,base[I('lhand')])
    for rnd in range(2):
        want=M[:,HB]@lrel;tl=np.einsum('nij,j->ni',want[:,:3,:3],base[I('lhand')])+want[:,:3,3];cur=pt(M,I('lhand'));ik2(M,I('lhumerus'),I('lradius'),I('lhand'),cur+(tl-cur)*two[:,None],HANDL)
        if rnd==0:swivel(M,'l',HANDL,2.6)
        dl=R.from_matrix(want[:,:3,:3]@np.swapaxes(M[:,I('lhand'),:3,:3],1,2)).as_rotvec()*two[:,None];rot_at(M,HANDL,R.from_rotvec(dl).as_matrix(),pt(M,I('lhand')))
        if rnd==0:
            if left is not None:left(M,'post')
            calmarms(M,LA)
    return M,rep,sh_,SCw,Rp,pj[I('pelvis')],yp-b
X_=np.arange(N,dtype=float)
HX=np.array([1.,0,0]);HX=HX-BD_*(HX@BD_);HX/=np.linalg.norm(HX)
def rolldelta(ax,v,s):
    """how far to turn v about ax so that its angle changes smoothly in time"""
    ax=nz(ax);e=np.zeros((N,3));e[0]=nz(np.cross(ax[0],[.3,.5,.81]))
    T=aim(ax[:-1],ax[1:])
    for i in range(1,N):e[i]=T[i-1]@e[i-1];e[i]-=ax[i]*(e[i]@ax[i]);e[i]/=np.linalg.norm(e[i])
    f=np.cross(ax,e);ph=np.unwrap(np.arctan2((v*f).sum(1),(v*e).sum(1)));return gf(ph,s)-ph
def swivel(M,side,hand,s):
    u_,m_,e_=I(side+'humerus'),I(side+'radius'),I(side+'hand');h=pt(M,u_);k=pt(M,m_);e=pt(M,e_);a=nz(e-h);v=k-h;v=v-a*(v*a).sum(1,keepdims=True);d=rolldelta(a,v,s)
    keep=M[:,hand].copy();rot_at(M,sub(u_),R.from_rotvec(a*d[:,None]).as_matrix(),h);M[:,hand]=keep
def fix_arm(M,side,pt_after,hand):
    keep=M[:,hand].copy();B_=M.copy();ik2arm(M,side,pt_after)   # hand is moved as well, so put it back
    M[:,hand]=keep
def calmarms(M,AB):
    Lo={}
    for bn in AB:Lo[bn]=np.linalg.inv(M[:,PAR[bn]])@M[:,bn]
    for bn in [x for x in GL.ord if x in AB]:
        Q=Lo[bn];jp=np.einsum('nij,j->ni',Q[:,:3,:3],base[bn])+Q[:,:3,3];a=qsm(Q[:,:3,:3],1.0);M[:,bn]=M[:,PAR[bn]]@about(a,gf(jp,1.0,axis=0),base[bn])
def pt_bone(M,b,p):return np.einsum('nij,j->ni',M[:,b,:3,:3],p)+M[:,b,:3,3]
def feet(Mw,pel,yp,crw,step=9.):
    """planted feet that step when the body has moved on"""
    ya=np.radians(yp);pv=np.gradient(gf(pel[:,:2],2,axis=0),axis=0);out=[]
    side=np.stack([-np.sin(ya),np.cos(ya)],-1);fwd=np.stack([np.cos(ya),np.sin(ya)],-1)
    foot=[];want=[pel[:,:2]+side*(7.4 if k==0 else -7.4)+fwd*((6+.7*crw) if k==0 else -(6+1.1*crw))[:,None] for k in(0,1)]   # left foot leads
    wy=[ya+np.radians(12 if k==0 else -28) for k in(0,1)]
    pos_=[want[k][0].copy() for k in(0,1)];yf=[wy[k][0] for k in(0,1)];sw=[None,None];Pq=np.zeros((2,N,3));Yq=np.zeros((2,N));last=[-9,-9]
    for i in range(N):
        for k in(0,1):
            if sw[k] is not None:
                a,l,p0,y0,p1,y1=sw[k];t=(i-a)/l
                if t>=1:pos_[k]=p1;yf[k]=y1;sw[k]=None;last[k]=i
        if sw[0] is None and sw[1] is None:
            er=[]
            for k in(0,1):
                e=np.linalg.norm(want[k][i]-pos_[k])/step;dy=abs(yf[k]-wy[k][i])/np.radians(52);er.append(max(e,dy)-(.35 if i-last[k]<5 else 0))
            k=int(np.argmax(er))
            if er[k]>1:
                sp=np.linalg.norm(pv[i])*30+abs(np.gradient(ya)[i])*30*8;l=int(np.clip(9-sp/45,5,9));j=min(N-1,i+l+3);sw[k]=(i,l,pos_[k].copy(),yf[k],want[k][j].copy(),wy[k][j])
        for k in(0,1):
            if sw[k] is not None:
                a,l,p0,y0,p1,y1=sw[k];t=(i-a+0.)/l;s_=t*t*(3-2*t);Pq[k,i]=np.r_[p0+(p1-p0)*s_,np.sin(np.pi*t)**1.2*(2.2+.12*np.linalg.norm(p1-p0))];Yq[k,i]=y0+(y1-y0)*s_
            else:Pq[k,i]=np.r_[pos_[k],0];Yq[k,i]=yf[k]
    return Pq,Yq
def legs(M,Pq,Yq,pel,kneel=None):
    """returns how far the pelvis must sink so that both legs reach"""
    names=(('lfemurYZ','ltibia','ltalus'),('rfemurYZ','rtibia','rtalus'));sink=np.zeros(N);D=[]
    for k in(0,1):
        a,b_,c=[I(n) for n in names[k]];hip=pt_bone(M,I('pelvis'),base[a]);an=np.c_[Pq[k][:,:2],Pq[k][:,2]+base[c][2]-GROUND];mx=(np.linalg.norm(base[b_]-base[a])+np.linalg.norm(base[c]-base[b_]))*.985
        h=np.linalg.norm((an-hip)[:,:2],axis=1);need=(hip[:,2]-an[:,2])-np.sqrt(np.maximum(mx*mx-h*h,25));sink=np.maximum(sink,need);D.append((a,b_,c,an))
    return sink,D
def setlegs(M,D,Yq,lift):
    for k,(a,b_,c,an) in enumerate(D):
        hip=pt_bone(M,I('pelvis'),base[a]);l1=np.linalg.norm(base[b_]-base[a]);l2=np.linalg.norm(base[c]-base[b_]);v=an-hip;l=np.clip(np.linalg.norm(v,axis=1),6,(l1+l2)*.995);v=nz(v)
        fw=np.stack([np.cos(Yq[k]),np.sin(Yq[k]),0*Yq[k]+.12],-1);pole=nz(fw-(fw*v).sum(1,keepdims=True)*v);x=(l1*l1-l2*l2+l*l)/(2*l);h=np.sqrt(np.maximum(l1*l1-x*x,.01));kn=hip+v*x[:,None]+pole*h[:,None];an2=hip+v*l[:,None]
        fb=np.tile([0,-1.,0],(N,1));F0=frame(np.tile(base[b_]-base[a],(N,1)),fb);R1=frame(kn-hip,pole)@np.swapaxes(F0,1,2);F1=frame(np.tile(base[c]-base[b_],(N,1)),fb);R2=frame(an2-kn,pole)@np.swapaxes(F1,1,2)
        M[:,a]=about(R1,hip,base[a]);M[:,b_]=about(R2,kn,base[b_]);
        for n in(('lfemurX','ltail'),('rfemurX','rtail'))[k]:M[:,I(n)]=M[:,a]
        pitch=np.clip(lift[k]*.09,0,.6);M[:,c]=about((Zr(Yq[k]+np.pi/2)*R.from_euler('x',pitch[:,None])).as_matrix(),an2,base[c])
