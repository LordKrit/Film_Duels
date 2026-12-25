from jk import *
def tag(d,name,M=None):
    """bolt matrix of a tag surface (as the game does it)"""
    ai,nb,nl,ol,ns,oh,oe=struct.unpack_from('<iiiiiii',d,136)
    for i in range(ns):
        o=164+struct.unpack_from('<i',d,164+4*i)[0]
        if d[o:o+64].split(b'\0')[0].decode().lower()==name:
            p=ol+4+struct.unpack_from('<i',d,ol+4+4*i)[0];_,ix,_,n,ov,nt,ot,nr,orf,_=struct.unpack_from('<10i',d,p);rf=np.frombuffer(d,'<i4',nr,p+orf);P=[]
            for k in range(3):
                v=struct.unpack_from('<6fI4B',d,p+ov+32*k);c=(v[6]>>30)+1;q=np.zeros(3);tot=0
                for j in range(c):
                    b=rf[(v[6]>>(5*j))&31];w=(v[7+j]|(((v[6]>>(20+2*j))&3)<<8))/1023 if j<c-1 else 1-tot;tot+=w
                    X=np.eye(4) if M is None else M[b];q+=w*(X@np.r_[v[3:6],1])[:3]
                    if k==0:bone=b
                P.append(q)
            s=[P[(j+1)%3]-P[j] for j in range(3)];nz=lambda v:v/np.linalg.norm(v)
            L,S=LONG,SHORT
            a0=nz(s[L]);a1=nz(s[S]);a0=nz(a0-a0@a1*a1);a2=nz(np.cross(s[L],s[S]));R=np.eye(4);R[:3,0]=a1;R[:3,1]=a0;R[:3,2]=-a2;R[:3,3]=P[ORG];return R,bone
LONG,SHORT,ORG=0,2,2
if __name__=='__main__':
    G=GLA('../g/_humanoid.gla');A=cfg('../g/animation.cfg');U='/mnt/user-data/uploads/GameData/MD/'
    s=pk(U+'Update9.pk3','models/weapons2/saber_yoda/saber_w.glm');T,_=tag(s,'*blade1');print('blade tag',T.round(2))
    for pk3,m in((U+'MD_Models_Legends.pk3','macewindu_cw'),(U+'zzzzz_palpatine_face9.pk3','PL_PalpatineSidious'),(U+'zzzzz_palpatine_face9.pk3','PL_PalpatineChancellor')):
        d=pk(pk3,'models/players/%s/model.glm'%m);g=GLM(d);print(m,g.anim,len(g.V),g.surf)
        H,b=tag(d,'*r_hand');print('bone',G.name[b] if b<53 else b)
        for an in('BOTH_STAND2','BOTH_A2_T__B_','BOTH_STAND1'):
            f=A[an][0];M=G.pose(f);H,_=tag(d,'*r_hand',np.concatenate([M,np.tile(np.eye(4),(20,1,1))]));B=H@T
            RB=np.linalg.inv(M[29])@B;print(an,'pos',B[:3,3].round(1),'-x',(-B[:3,0]).round(2),'-y',(-B[:3,1]).round(2),'| in rhand space -x',(-RB[:3,0]).round(3),'-y',(-RB[:3,1]).round(3),RB[:3,3].round(2))
