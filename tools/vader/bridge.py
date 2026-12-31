# bridge.py: last safety net. where an arm still jumps or twists too far, its joints go smoothly from the last good frame to the next good one
from rtm import *
from scipy.spatial.transform import Slerp
def flags(M,sk,s,cut,tl=(124,94,82,92)):
    I=sk.i;n=len(M);fa,h=I(s+'radius'),I(s+'hand');ax=nz(sk.b[h]-sk.b[fa]);rel=R.from_matrix(np.swapaxes(M[:,fa,:3,:3],1,2)@M[:,h,:3,:3]);Q=rel.as_quat();tw=np.degrees(2*np.arctan2(Q[:,:3]@ax,Q[:,3]));tw=abs((tw+180)%360-180);be=np.degrees(np.arccos(np.clip(rel.apply(np.tile(ax,(n,1)))@ax,-1,1)))
    sp=lambda r:np.r_[0,np.degrees((r[1:]*r[:-1].inv()).magnitude())]
    t=sp(rel);f=sp(R.from_matrix(M[:,I(s+'radiusX'),:3,:3]));u=sp(R.from_matrix(M[:,I(s+'humerus'),:3,:3]));ux=sp(R.from_matrix(M[:,I(s+'humerusX'),:3,:3]));mv=(t>tl[2])|(f>tl[3])|(u>75)|(ux>92);mv[cut]=False;b=(tw>tl[0])|(be>tl[1]);b|=mv;b[:-1]|=mv[1:]&~cut[1:];return b,mv
def fix(M,sk,cut,rounds=14):
    I=sk.i;G=sk.G;n=len(M);tot={}
    for s in 'lr':
        ch=sorted(set(sk.kids[I(s+'clavical')])|set(sk.kids[I(s+'humerus')])|set(sk.HR if s=='r' else sk.HL)|{I(s+'humerusX'),I(s+'radius'),I(s+'radiusX')});ch.sort(key=lambda x:_depth(G,x));grow=0;ever=np.zeros(n,bool)
        if s=='r' and sk.tb not in ch:ch.append(sk.tb)
        for k in range(rounds):
            b,mv=flags(M,sk,s,cut)
            if k>=4:b=mv.copy();b[:-1]|=mv[1:]&~cut[1:]      # what matters most: nothing may snap, even if a wrist is briefly at its limit
            if not b.any():break
            for g in range(min(7,k//2+(k>=6)*(k-5))):b=b|np.r_[b[1:],False]|np.r_[False,b[:-1]]
            ever|=b;i=0;runs=[]
            while i<n:
                if b[i]:
                    j=i
                    while j+1<n and b[j+1] and not cut[j+1]:j+=1
                    runs.append((i,j));i=j+1
                else:i+=1
            for a,e in runs:
                l=a-1 if a>0 and not cut[a] else None;r=e+1 if e+1<n and not cut[e+1] else None
                if l is None and r is None:continue
                l=r if l is None else l;r=l if r is None else r;fr_=np.arange(a,e+1);k_=(fr_-l)/(r-l) if r!=l else np.zeros(len(fr_));k_=k_*k_*(3-2*k_)*.5+k_*.5;new={}
                for x in ch:
                    p=G.par[x];Pl,Pr=M[l,p],M[r,p];Ll,Lr=np.linalg.inv(Pl)@M[l,x],np.linalg.inv(Pr)@M[r,x];q0=R.from_matrix(Ll[:3,:3]);d=(q0.inv()*R.from_matrix(Lr[:3,:3])).as_rotvec();Rm=(q0*R.from_rotvec(d[None]*k_[:,None])).as_matrix();j0,j1=Ll[:3,:3]@sk.b[x]+Ll[:3,3],Lr[:3,:3]@sk.b[x]+Lr[:3,3];J_=j0+(j1-j0)*k_[:,None];L=Tm(Rm,J_-Rm@sk.b[x]);new[x]=(new[p] if p in new else M[fr_,p].astype(float))@L
                for x,v in new.items():M[fr_,x]=v
        tot[s]=(int(ever.sum()),int(flags(M,sk,s,cut)[1].sum()))
    return tot
def _depth(G,x):
    d=0
    while G.par[x]>=0:x=G.par[x];d+=1
    return d
