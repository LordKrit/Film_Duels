import sys;from view import *
import lib as L_
z=np.load('film_clips.npz');G2=GLA('../out/models/players/_humanoid/pal_f9.gla');A2=cfg('../out/models/players/_humanoid/animation.cfg')
g={'M':models()[0],'S':models()[1]};R_=[]
for w,suf in(('M','MACE'),('S','PAL')):
    for d,(x,y) in dict(T__B_=('T_','B_'),TL_BR=('TL','BR'),_L__R=('_L','_R'),BL_TR=('BL','TR'),_R__L=('_R','_L'),BR_TL=('BR','TL'),TR_BL=('TR','BL')).items():
        f=[];
        for n,k in(('BOTH_S2_S1_%s_%s'%(x,suf),(0,4,7)),('BOTH_A2_%s_%s'%(d,suf),(2,4,6,8,10)),('BOTH_R2_%s_S1_%s'%(y,suf),(3,8))):
            a,c,_,_=A2[n];f+=[a+min(q,c-1) for q in k]
        row=[]
        for q in f:
            M=G2.pose(q)[:53];M[:,2,3]+=27.5;c=Cam((55,-125,52),(0,-8,30),36,182,180);I_=c.img((40,36,34));c.floor(I_,z0=3.);c.mesh(I_,g[w].skin(full(M)).astype('f8'),g[w].T,g[w].col);p=L.bpt(M);u=L.bdr(M);c.blade(I_,p,p+u*38,((255,90,170),(40,40,255))[w=='S'],r=.8);im=I_[0][...,::-1].copy();row.append(im)
        cv2.putText(row[0],suf+' '+d,(3,13),0,.42,(0,255,255),1,cv2.LINE_AA);R_.append(np.hstack(row))
cv2.imwrite('v7.jpg',np.vstack(R_),[1,86])
