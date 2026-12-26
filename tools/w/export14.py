from jk import GLA;import build as B;from build import *;import struct as st,json,re,sys
SET='q10';SET2='r10';SET3='h10';SET4='a10'
sys.path.insert(0,'/tmp/fg');import aggr
from pathlib import Path
z=np.load('pose1.npz');MM=z['M'].astype(float);rt=np.load('root.npz');CPx=rt['CP'];ax=np.unwrap(rt['ax'])
DZ=-27.53
MO=GL.loc(A['BOTH_STAND2'][0])[I('Motion')]
def Rz(a):
    c,s=np.cos(a),np.sin(a);o=np.zeros((len(a),4,4));o[:,0,0]=c;o[:,0,1]=-s;o[:,1,0]=s;o[:,1,1]=c;o[:,2,2]=o[:,3,3]=1;return o
def tolocal(M,org,yaw):
    """world poses -> the entity's own space (origin on the floor path, facing yaw)"""
    T=np.tile(np.eye(4),(len(M),1,1));T[:,:2,3]=-org;T[:,2,3]=DZ;X=Rz(-(yaw+np.pi/2))@T;return np.einsum('nij,nbjk->nbik',X,M)
def locals_(M):
    L=np.zeros_like(M)
    for b in range(NB):L[:,b]=M[:,b] if PAR[b]<0 else np.linalg.inv(M[:,PAR[b]])@M[:,b]
    L[:,0]=np.eye(4);L[:,1]=M[:,1];L[:,I('Motion')]=MO;return L
def packraw(L):
    m=L.reshape(-1,4,4);u,_,v=np.linalg.svd(m[:,:3,:3]);q=R.from_matrix(u@v).as_quat()[:,[3,0,1,2]];vals=np.rint(np.c_[(q+2)*16383,(m[:,:3,3]+512)*64]);assert vals.min()>=0 and vals.max()<65536;return vals.astype('<u2').view('V14').reshape(-1,NB)
org=[gf(pt(MM[w],I('pelvis'))[:,:2],6,axis=0) for w in(0,1)];yawE=[gf(ax,5),gf(ax,5)+np.pi]
duel=[tolocal(MM[w],org[w],yawE[w]) for w in(0,1)]
# single strikes: from the first solve, there every direction was checked
_M=np.load('/tmp/duel/w_v1/pose1.npz')['M'].astype(float);_x=np.unwrap(np.load('/tmp/duel/w_v1/root.npz')['ax']);_y=[gf(_x,5),gf(_x,5)+np.pi];duelS=[tolocal(_M[w],gf(pt(_M[w],I('pelvis'))[:,:2],6,axis=0),_y[w]) for w in(0,1)]
# ---- single strikes ----
STR={'M':dict(T__B_=1352,TL_BR=1264,_L__R=1388,BL_TR=1362,_R__L=983,BR_TL=1007,TR_BL=945),'S':dict(T__B_=584,TL_BR=788,_L__R=662,BL_TR=530,_R__L=545,BR_TL=706,TR_BL=521)}
RD=dict(T__B_=('T_','B_'),TL_BR=('TL','BR'),_L__R=('_L','_R'),BL_TR=('BL','TR'),_R__L=('_R','_L'),BR_TL=('BR','TL'),TR_BL=('TR','BL'))
def ready(w):  # the guard he comes from and returns to: the game's medium stance
    return GL.loc(A['BOTH_STAND2'][0])[:NB]
def mixL(a,b,k):
    q0=R.from_matrix(a[:,:3,:3]);d=(q0.inv()*R.from_matrix(b[:,:3,:3])).as_rotvec();o=np.tile(np.eye(4),(NB,1,1));j0=np.einsum('bij,bj->bi',a[:,:3,:3],base)+a[:,:3,3];j1=np.einsum('bij,bj->bi',b[:,:3,:3],base)+b[:,:3,3];m=(q0*R.from_rotvec(d*k)).as_matrix();o[:,:3,:3]=m;o[:,:3,3]=j0+(j1-j0)*k-np.einsum('bij,bj->bi',m,base);return o
clips=[]
def strikes(w,suf):
    M0=duelS[w]
    for d,c in STR['MS'[w]].items():
        i=c-F[0];a,b=max(0,i-13),i+12;M=M0[a:b+1].copy();n=len(M);k=i-a
        # hips: part of the turn goes to the spine, so that the cut still points forward over running legs
        P=M[:,I('pelvis')];h=np.unwrap(np.arctan2(P[:,1,0],P[:,0,0]));h-=2*np.pi*np.round(h[k]/(2*np.pi));back=-np.clip(h,-3,3)*.62;c0=pt(M,I('pelvis'));Rm=Zr(back).as_matrix()
        new={}
        for nme,f_ in(('pelvis',1.),('lower_lumbar',.72),('upper_lumbar',.36)):
            q=Zr(back*f_).as_matrix();jb=I(nme);T=H(q,c0-np.einsum('nij,nj->ni',q,c0));new[jb]=T@M[:,jb]
        feet_=[(M[:,I(s+'talus')].copy()) for s in 'lr']
        # spine joints must stay connected
        S=M.copy()
        for jb,X in new.items():S[:,jb]=X
        pr=I('pelvis')
        for nme in('lower_lumbar','upper_lumbar','thoracic'):
            jb=I(nme);j=pt_bone(S,pr,base[jb]);cur=S[:,jb,:3,:3];S[:,jb]=about(cur,j,base[jb]);pr=jb
        D=S[:,th]@np.linalg.inv(M[:,th])
        for bn in sub(th)[1:]:S[:,bn]=D@M[:,bn]
        T=H(Rm,c0-np.einsum('nij,nj->ni',Rm,c0))
        # legs: hips turned, feet where they were in the film
        L_an=[];Yq=np.zeros((2,n));Pq=np.zeros((2,n,3))
        for q,s in enumerate('lr'):
            t=I(s+'talus');an=np.einsum('nij,j->ni',feet_[q][:,:3,:3],base[t])+feet_[q][:,:3,3];L_an.append((I(s+'femurYZ'),I(s+'tibia'),t,an));Yq[q]=np.arctan2(feet_[q][:,1,0],feet_[q][:,0,0])-np.pi/2
        global N_
        B.N=n;setlegs(S,L_an,Yq,[np.zeros(n)]*2);B.N=N_
        S[:,I('ltail')]=S[:,I('lfemurYZ')];S[:,I('rtail')]=S[:,I('rfemurYZ')]
        L=locals_(S);rd=ready(w);s0,s1=k-6,k+(1 if (w,d) in((1,'TL_BR'),(1,'T__B_')) else 4)
        st_=np.array([mixL(rd,L[t],min(1,((t-(s0-7)+1)/6.))**1.3) for t in range(s0-7,s0+1)])
        at=L[s0:s1+1];re=np.array([mixL(L[t],rd,(lambda x:x*x*(3-2*x))((t-s1)/8.)) for t in range(s1,s1+9)])
        x,y=RD[d]
        clips.append(('BOTH_S2_S1_%s_%s'%(x,suf),st_,30));clips.append(('BOTH_A2_%s_%s'%(d,suf),at,34 if w==0 else 38));clips.append(('BOTH_R2_%s_S1_%s'%(y,suf),re,30))
N_=N
strikes(0,'MACE');strikes(1,'PAL')
clips=[('BOTH_FILMDUEL1_MACE',locals_(duel[0]),30),('BOTH_FILMDUEL1_PAL',locals_(duel[1]),30)]+clips
B.N=N_
# ---- the strike set (designed, /tmp/fg/forge.py): 60 samples a second -> 30 frames
def dk1(SET):
    X=(lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4))(SET).astype(float)[:,::2];m=json.load(open('/tmp/vp/%s.json'%SET));B.N=X.shape[1]
    o=[gf(pt(X[w],I('pelvis'))[:,:2],3,axis=0) for w in(0,1)];dv=o[1]-o[0];a=np.unwrap(np.arctan2(dv[:,1],dv[:,0]));y=[gf(a,4),gf(a,4)+np.pi];lo=[tolocal(X[w],o[w],y[w]) for w in(0,1)]
    return X,m['beats'],o,y,lo
def dk_():
    Z=[dk1(SET),dk1(SET2),dk1(SET3),dk1(SET4)];n=0
    for j,z in enumerate(Z):
        for b in z[1]:b['t0']+=2*n;b['t1']+=2*n;b['set%d'%(j+1)]=1
        n+=z[0].shape[1]
    J=lambda k,w:np.concatenate([z[k][w] for z in Z]);return np.concatenate([z[0] for z in Z],1),Z[0][1]+Z[1][1]+Z[2][1]+Z[3][1],[J(2,w) for w in(0,1)],[J(3,w) for w in(0,1)],[J(4,w) for w in(0,1)]
SX=dk_();clips+=[('BOTH_STRIKES_ONE',locals_(SX[4][0]),30),('BOTH_STRIKES_TWO',locals_(SX[4][1]),30)]
# the forms: the same time line, the same path over the floor, another body
FORMS=[('mk','MAKASHI'),('dj','DJEMSO'),('so','SORESU'),('st','MAULSTAFF'),('m1','MAULBROKEN')]
import os;FORMS=[f for f in FORMS if all(os.path.exists('/tmp/fg/c/%s%s.out'%(q_,f[0])) for q_ in 'qrha')]
for f_,nm_ in FORMS:
    Y=np.concatenate([np.fromfile('/tmp/fg/c/%s%s.out'%(q_,f_),'<f4').reshape(2,-1,53,4,4)[:,::2] for q_ in 'qrha'],1).astype(float);assert Y.shape[1]==SX[0].shape[1];B.N=Y.shape[1]
    for w_,n_ in((0,'ONE'),(1,'TWO')):clips.append(('BOTH_%s_%s'%(nm_,n_),locals_(tolocal(Y[w_],SX[2][w_],SX[3][w_])).astype('f4'),30))
    del Y
B.N=N_
np.savez_compressed('film_clips.npz',**{c[0]:c[1].astype('f4') for c in clips})
if __name__=='__main__':
    print(len(clips),'clips',sum(len(c[1]) for c in clips),'frames')
    raw=np.concatenate([packraw(c[1]) for c in clips]);general=sum(len(c[1]) for c in clips if not any(c[0].startswith('BOTH_'+x) for x in('MAKASHI','DJEMSO','SORESU','MAULSTAFF','MAULBROKEN')));RAW=raw;src=Path('/tmp/duel/g');dst=Path('/tmp/duel/out/models/players/_humanoid');dst.mkdir(parents=True,exist_ok=True)
    for path in sorted(src.glob('*.gla')):
        raw=RAW if path.name=='_humanoid.gla' else RAW[:general];d0=path.read_bytes();g=GLA(d0);nb=g.nb;f=g.n;a=np.empty((len(raw),nb),'V14');a[:,:NB]=raw
        for j in range(NB,nb):a[:,j]=raw[:,28] if nb==65 and j==64 else g.raw(21315)[j]
        pool,idx=np.unique(a,return_inverse=True);old=(g.oe-g.op)//14;assert len(d0)==g.oe and old+len(pool)<2**24
        d=bytearray(d0[:g.of+f*nb*3]);d+=(idx.reshape(-1)+old).astype('<u4').view('u1').reshape(-1,4)[:,:3].tobytes();d+=bytes(-len(d)%4);st.pack_into('<i',d,88,len(d));d+=d0[g.op:]+pool.tobytes();st.pack_into('<i',d,76,f+len(raw));st.pack_into('<i',d,96,len(d));(dst/path.name).write_bytes(d)
        c=GLA(bytes(d));assert c.n==f+len(raw) and all((c.raw(x)==g.raw(x)).all() for x in(0,21315,59674,195100,203420,222351,f-1)) and (c.raw(f+len(raw)-1)[:NB]==raw[-1]).all();print(path.name,nb,f,'->',c.n,len(d))
    cf=open(src/'animation.cfg',encoding='latin1',newline='').read();nl='\r\n' if '\r\n' in cf else '\n';have=set(re.findall(r'^\s*(\w+)\s+-?\d+',cf,re.M));names=[c[0] for c in clips];print('already there',[n for n in names if n in have]);
    for n in names:cf=re.sub(r'(?m)^\s*%s\s+-?\d+.*(\r?\n|$)'%n,'',cf)
    k=f;rows=[]
    for n,L,fps in clips:rows.append('%s\t%d\t%d\t-1\t%d'%(n,k,len(L),fps));k+=len(L)
    (dst/'animation.cfg').write_text(cf.rstrip()+nl+nl+'// Film duels'+nl+nl.join(rows)+nl,encoding='latin1',newline='');print(rows[:5])
    # choreography
    CT_=np.load('contacts.npy',allow_pickle=True);tip=[bpt(MM[w])+bdr(MM[w])*36 for w in(0,1)];sp=[np.r_[0,np.linalg.norm(np.diff(t,axis=0),axis=1)]*30/36 for t in tip]
    PH=[(403,478),(478,563),(563,606),(606,676),(676,730),(730,768),(768,812),(812,872),(872,922),(922,960),(960,1003),(1003,1044),(1044,1084),(1084,1122),(1238,1292),(1292,1334),(1334,1357),(1357,1384),(1384,1416),(1416,1452),(1452,1490),(1490,1533)]
    AG="S S M M S M S S M M M M S S M M M M M M S S".split()
    o=['// Film duel: office of the Chancellor, Revenge of the Sith (choreography captured from the blue screen footage)','// path: frame, Mace x y yaw blade speed, Sidious x y yaw blade speed (30 frames a second, game units)','duel rots_office %d BOTH_FILMDUEL1_MACE BOTH_FILMDUEL1_PAL'%N]
    for (a,b),g in zip(PH,AG):o.append('phrase %d %d %d'%(a-F[0],b-F[0],'MS'.index(g)))
    for r in CT_:
        if r[2]>5.5:continue
        o.append('contact %d %d %.1f %.1f %.1f %d'%(r[0]-F[0],'MS'.index(r[1]),r[8][0],r[8][1],r[8][2]+DZ,min(20,round(r[3]))))
    o.append('push %d 1'%(1044-F[0]))
    for i in range(N):o.append('p %d '%i+' '.join('%.1f %.1f %.1f %.0f'%(org[w][i][0],org[w][i][1],np.degrees(yawE[w][i])%360,sp[w][i]) for w in(0,1)))
    q=Path('/tmp/duel/out/ext_data/filmduel');q.mkdir(parents=True,exist_ok=True);(q/'rots_office.fdl').write_text('\n'.join(o)+'\n');print('contacts',sum(l.startswith('contact') for l in o),len('\n'.join(o)))

    # the table of strikes. key: 0 forward, 1 forward left, 2 left, 3 back left, 4 back, 5 back right, 6 right, 7 forward right
    # as always in Jedi Knight the blade travels towards the key you hold: right = from his left to the right
    KEYS_=list(range(8));KEY={'8':0,'4':1,'5':2,'7':3,'3':4,'6':5,'2':6,'1':7}
    X_s,bt,o_s,y_s,lo_=SX;m_=X_s.shape[1];tp=[np.r_[0,np.linalg.norm(np.diff(bpt(X_s[w])+bdr(X_s[w])*36,axis=0),axis=1)]*30/36 for w in(0,1)]
    o=['// The strikes: eight lines, every line into every other one, by either man','// strike/land/out: line, line it comes from (-1 guard), 1 if the man who parried strikes now, who strikes (0/1), first frame, touch, last. land: second number is the frame of the parry it replaces','duel strikes %d BOTH_STRIKES_ONE BOTH_STRIKES_TWO'%m_]
    OFF3=next(b['t0'] for b in bt if b.get('set3'))//2;seen=set();LAND=json.load(open('/tmp/vp/land.json'));h2=lambda t:t//2;xs=[b for b in bt if b['kind']=='X'];cs=[b for b in bt if b['kind']=='C'];lk=[b for b in bt if b['kind']=='L']
    def touch(c,w,st):
        u_=[bdr(X_s[q][c]) for q in(0,1)];p_=[bpt(X_s[q][c]) for q in(0,1)];s_,t_=segc(p_[0],u_[0],p_[1],u_[1]);x_=(p_[0]+u_[0]*s_+p_[1]+u_[1]*t_)/2;o.append('contact %d %d %.1f %.1f %.1f %d'%(c,w,x_[0],x_[1],x_[2]+DZ,st))
    for i,b in enumerate(bt):
        if b['kind'] not in 'shd':continue
        pv=bt[i-1];nx=bt[i+1];l=KEY[b['line']];f,c=h2(b['t0']),h2(b['t1']);w=b['att']
        if b['kind']=='s':
            if b.get('set2'):
                if b.get('side'):
                    d_,m2=b['side'];fr=KEY[pv['line']] if pv['kind']=='s' else -1;o.append('%s%s %d %d %d %d %d %d %d'%('step' if m2==0 else 'side','l' if d_>0 else 'r',l,fr,b['swap'] if fr>=0 else 0,w,f,c,min(c+4,m_-1)));touch(c,w,12)
                continue
            fr=KEY[pv['line']] if pv['kind']=='s' else -1;k=(l,fr,b['swap'] if fr>=0 else 0)
            if k not in seen and not b.get('press') and pv['kind'][0] not in 'VZ':seen.add(k);o.append('strike %d %d %d %d %d %d %d'%(l,fr,k[2],w,f,c,min(c+4,m_-1)));touch(c,w,int(np.clip(tp[w][max(0,c-3):c+1].max()*.6,6,16)))
            if fr<0 and pv['kind']=='G' and nx['kind']=='G' and ('o',l) not in seen:seen.add(('o',l));o.append('out %d %d 0 %d %d %d %d'%(l,l,w,c,c,min(h2(nx['t1']),m_-1)))
            if nx['kind'] in('b0','b1'):o.append('break %d %d %d %d %d %d %d'%(l,l,int(nx['kind'][1]),w,c,h2(bt[i+2]['t1']),h2(bt[i+3]['t1'])))
        elif b['kind']=='h':
            if not b.get('set3'):continue
            assert nx['kind']=='R' and bt[i+2]['kind']=='G';o.append('land %d %d 0 %d %d %d %d'%(l,c,w,f,LAND[b['line']]+OFF3,h2(bt[i+2]['t1'])))
        else:
            assert nx['kind']=='D' and bt[i+2]['kind']=='G';o.append('dodge %d %d 0 %d %d %d %d'%(l,c,w,f,c,h2(bt[i+2]['t1'])))
    # ---- evasions and what comes out of them, driving back, knee, retreats, waiting, push / kick / hilt
    KD='ulijwbct';part=lambda b,role:b['att'] if role==0 else 1-b['att'];sn=set()
    for i,b in enumerate(bt):
        k=b['kind'];nx=bt[i+1] if i+1<len(bt) else None;w=b['att'];f,c=h2(b['t0']),h2(b['t1'])
        if k in tuple(KD):
            l=KEY[b['line']];q3=bt[i+2]
            if q3['kind']=='G':o.append('evade %d %d %d %d %d %d %d'%(l,c,KD.index(k),w,f,c,h2(q3['t1'])))
            else:
                t_=h2(q3['t1']);o.append('riposte %d %d %d %d %d %d %d'%(KEY[q3['line']],l,KD.index(k),q3['att'],h2(q3['t0']),t_,min(t_+4,m_-1)));touch(t_,q3['att'],12)
        if k in('p','q'):
            l=KEY[b['line']];q3=bt[i+2]
            if q3['kind']=='G':o.append('parry %d %d %d %d %d %d %d'%(l,c,'pq'.index(k),w,f,c,h2(q3['t1'])));touch(c,w,13)
            else:t_=h2(q3['t1']);o.append('answer %d %d %d %d %d %d %d'%(KEY[q3['line']],l,'pq'.index(k),q3['att'],h2(q3['t0']),t_,min(t_+4,m_-1)));touch(t_,q3['att'],13)
        if k=='A':
            again=bt[i-1]['kind']=='A';again2=again and bt[i-2]['kind']=='A'
            if not again2:o.append('strafe %d %d %d %d %d %d %d'%(0 if b['side'][0]>0 else 1,int(again),part(b,b['side'][1]),w,f,f+6,c))
        if b.get('press'):
            pv=bt[i-1];o.append('press %d %d 0 %d %d %d %d'%(KEY[b['line']],KEY[pv['line']],w,f,c,min(c+4,m_-1)));touch(c,w,14)
        if k=='Y' and b['mv'][1]==0:
            nm=b['mv'][0];S_=aggr.S[nm];phs=[bt[i+j] for j in range(len(S_['ph']))];assert all(x['mv']==[nm,j] for j,x in enumerate(phs));gd=bt[i+len(phs)];assert gd['kind']=='G';wn=part(b,b['how']);ev=[(h2(phs[j]['t1'])-d,ty,wn if by==0 else 1-wn) for j,d,ty,by in aggr.EV_[nm]]
            FX=nm in aggr.FILM
            if FX:
                ev=[]
                for q_,j in enumerate(S_['con']):
                    c_=h2(phs[j]['t1']);v_=[tp[z_][max(0,c_-4):c_+1].mean() for z_ in(0,1)];ev.append((c_,aggr.TOUCH,int(v_[1]>v_[0]),KEYS_[S_['lines'][q_]]))
            o.append('hard %d %d %d %d %d %d %d'%(aggr.IDS.index(nm),h2(phs[S_['up']]['t0']),wn,w,f,ev[0][0],h2(gd['t1'])))
            for e_ in ev:
                o.append('event '+' '.join('%d'%q_ for q_ in e_))
                if e_[1]==aggr.TOUCH:touch(e_[0],e_[2],18 if not FX else 14)
        if k=='E1' and bt[i-1]['kind']=='X':o.append('stance %d %d 0 0 %d %d %d'%(sum(x.startswith('stance') for x in o),0 if bt[i-1]['how'][0][0]=='M' else 1,f,c,h2(bt[i+2]['t1'])))
        if k=='k':o.append('knee 0 %d 0 %d %d %d %d'%(c,w,f,c,h2(bt[i+2]['t1'])));touch(c,w,16)
        if k in('K1','N1'):
            e_=h2(bt[i+(4 if k=='K1' else 2)]['t1']);o.append('retreat %d -1 %d 0 %d %d %d'%(k=='N1',part(b,b['how']),f,f+(15 if k=='K1' else 14),e_))
        if k=='H1':o.append('hold %d %d 0 0 %d %d %d'%(b['how'][0],part(b,1-b['how'][1]),f,f+10,h2(bt[i+2]['t1'])))
        if k in('F1','Q1','P1'):
            n_=1 if k=='F1' else 2;T_=bt[i+n_];vp=part(b,b['how']);o.append('shove %d -1 %d 0 %d %d %d'%('FQP'.index(k[0]),vp,f,h2(T_['t0']),h2(T_['t1'])));a_=bt[i+n_+1]
            if a_['kind']=='G':o.append('recover 0 -1 %d 0 %d %d %d'%(vp,h2(a_['t0']),h2(a_['t0'])+19,h2(a_['t1'])))
            else:mr=0 if a_['how'][0][0]=='M' else 1;o.append('tumble 0 %d %d 0 %d %d %d'%(part(b,mr),vp,h2(a_['t0']),h2(a_['t1']),h2(a_['t1'])))
    cs=[b for b in cs];xs=[b for i,b in enumerate(bt) if b['kind']=='X' and bt[i-1]['kind']!='T'];lk=lk[-3:] if False else [x for x in lk][:3]
    o.append('lock 0 %d 0 %d %d %d %d'%(h2(lk[1]['t1']),lk[0]['att'],h2(lk[0]['t0']),h2(lk[0]['t1']),h2(lk[2]['t1'])))
    for c in range(h2(lk[0]['t1']),h2(lk[2]['t1'])+1,2):touch(c,0,6)
    for i,b in enumerate(cs):o.append('circle %d -1 0 0 %d %d %d'%(i,h2(b['t0']),h2(b['t0'])+7,h2(b['t1'])))
    for i,b in enumerate(xs):o.append('exit %d %d 0 0 %d %d %d'%(i,0 if b['how'][0][0]=='M' else 1,h2(b['t0']),h2(b['t1']),h2(b['t1'])))
    for i in range(m_):o.append('p %d '%i+' '.join('%.1f %.1f %.1f %.0f'%(o_s[w][i][0],o_s[w][i][1],np.degrees(y_s[w][i])%360,tp[w][i]) for w in(0,1)))
    (q/'strikes.fdl').write_text('\n'.join(o)+'\n')
    import collections;print(m_,collections.Counter(x.split()[0] for x in o[3:]))
