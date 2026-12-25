from jk import *;import tag as T_,re
G=GLA('../g/pal_f9.gla');A=cfg('../g/animation.cfg');NB=53
U='/mnt/user-data/uploads/GameData/MD/'
_s=pk(U+'Update9.pk3','models/weapons2/saber_yoda/saber_w.glm');BT,_=T_.tag(_s,'*blade1');_d=pk(U+'MD_Models_Legends.pk3','models/players/macewindu_cw/model.glm');HT,HB=T_.tag(_d,'*r_hand')
XB=HT@BT                      # blade frame in rhang_tag_bone skin space
BP=XB[:3,3];BD=-XB[:3,0]
HB=G.low['rhang_tag_bone']
I=lambda n:G.low[n.lower()]
def bpt(M):return np.einsum('...ij,j->...i',M[...,HB,:3,:3],BP)+M[...,HB,:3,3]
def bdr(M):return np.einsum('...ij,j->...i',M[...,HB,:3,:3],BD)
base=G.base[:NB,:3,3]
def pt(M,b):return np.einsum('...ij,j->...i',M[...,b,:3,:3],base[b])+M[...,b,:3,3]
if __name__=='__main__':
    fr=[]
    for n,(f,k,l,s) in A.items():
        if re.match(r'^BOTH_(A[1-5]_|T[1-5]_|S[1-5]_S1_|R[1-5]_|B[1-5]_|D[1-5]_|K[1-5]_|H[1-5]_|V[1-5]_|P1_|S1_S[1-5]|STAND2$|SABERFAST_STANCE|SABERSLOW_STANCE|STAND2|LK_S_S|BF1LOCK|BF2LOCK|CWCIRCLELOCK|CCWCIRCLELOCK|A2_STABBACK|LUNGE|JUMPATTACK|SPINATTACK|FJSS|A1_SPECIAL|A2_SPECIAL|A3_SPECIAL|ROLL_STAB|FORCELEAP|BUTTERFLY|ATTACK_BACK)',n) and 'DUAL' not in n and 'STAFF' not in n and f+k<195000:fr+=list(range(f,f+k))
    fr=np.array(sorted(set(fr)));print(len(fr))
    L=np.array([G.loc(f)[:NB] for f in fr]);M=G.glob(L);C=M[:,I('thoracic')];Ci=np.linalg.inv(C)
    inC=lambda p:np.einsum('nij,nj->ni',Ci[:,:3,:3],p)+Ci[:,:3,3]
    g=inC(bpt(M));u=np.einsum('nij,nj->ni',Ci[:,:3,:3],bdr(M));lh=inC(pt(M,I('lhand')));rh=inC(pt(M,I('rhand')))
    # left hand relative to blade line
    d=lh-g;al=(d*u).sum(1);off=np.linalg.norm(d-al[:,None]*u,axis=1);two=(off<4.2)&(al<0)&(al>-9);print('two handed',two.sum(),np.percentile(off,[5,25,50]),np.percentile(al[two],[5,50,95]))
    np.savez('lib.npz',fr=fr,g=g,u=u,lh=lh,rh=rh,two=two,L=L.astype('f4'));print(g.min(0),g.max(0),base[I('thoracic')])
    # hinge check
    rel=np.linalg.inv(M[:,I('rhand')])@M[:,HB];print('tag rel to hand std',rel[:,:3].std(0).max())
