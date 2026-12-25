from build import *
import build as B
def smoothed_OFF():
    for i in CF:pass
res=[]
# Force push of Sidious: the free left arm from the game's own push, palm forward (frames 1040-1066)
fp=A['BOTH_FORCEPUSH'];PM_=GL.pose(fp[0]+int(fp[1]*.35))[:NB]
LAb=[b for b in LA]
RP=np.array([np.linalg.inv(PM_[th])@PM_[b] for b in LAb])
def push(M,when):
    if when!='post':return
    k=np.interp(F,[1036,1044,1062,1072],[0,1,1,0]);k=k*k*(3-2*k)
    for i in np.where(k>0)[0]:
        for j,b in enumerate(LAb):
            pass
    # blend local rotations
    old={b:(np.linalg.inv(M[:,PAR[b]])@M[:,b]) for b in LAb};pl={}
    for j,b in enumerate(LAb):
        p=PAR[b];pl[b]=RP[j] if p==th else np.linalg.inv(RP[LAb.index(p)])@RP[j]
    m=np.where(k>0)[0]
    for b in [x for x in GL.ord if x in LAb]:
        L0=old[b][m];q0=R.from_matrix(L0[:,:3,:3]);d=(q0.inv()*R.from_matrix(pl[b][:3,:3])).as_rotvec();q=(q0*R.from_rotvec(d*k[m][:,None])).as_matrix();jp0=np.einsum('nij,j->ni',L0[:,:3,:3],base[b])+L0[:,:3,3];jp1=pl[b][:3,:3]@base[b]+pl[b][:3,3];M[m,b]=M[m,PAR[b]]@about(q,jp0+(jp1-jp0)*k[m][:,None],base[b])
LEFT=[None,push]
idx=[pick(w) for w in(0,1)]
g=np.exp(-.5*((np.arange(N)[:,None]-CF[None])/2.2)**2)
def torso_gap(res):
    """distance of each blade to the other man's spine and head"""
    o=np.full((2,N),99.);side=np.zeros((2,N,3))
    for w in(0,1):
        a=res[w];b=res[1-w];p=bpt(a);u=bdr(a);s0=pt(b,I('pelvis'));s1=pt(b,I('cranium'))+np.array([0,0,6]);t=np.linspace(0,1,24)[None,:,None];S=s0[:,None]+(s1-s0)[:,None]*t;v=S-p[:,None];k=np.clip((v*u[:,None]).sum(-1),2,37);d=v-u[:,None]*k[...,None];l=np.linalg.norm(d,axis=-1);j=l.argmin(1);o[w]=l[np.arange(N),j]
    return o
near=np.exp(-.5*((np.arange(N)[:,None]-CF[None])/2.5)**2).max(1);xtra=np.zeros(N)
for big in range(5):
    B.OFF[:]=0
    for rnd in range(3):
        res=[]
        for w in(0,1):
            M,rep,shr,SCw,Rp,pel,yp=body(w,idx[w],LEFT[w]);res.append(M)
            if rnd==0:print('MS'[w],'hand turn deg',np.percentile(rep,[50,90,99]).round(0),'reach short',np.percentile(shr,[90,99]).round(1))
        e=[]
        for i in CF:
            p=[bpt(res[w][i]) for w in(0,1)];u=[bdr(res[w][i]) for w in(0,1)];s_,t_=segc(p[0],u[0],p[1],u[1]);e.append(p[0]+u[0]*s_-p[1]-u[1]*t_)
        e=np.array(e);print('blade gap at contact',np.percentile(np.linalg.norm(e,axis=1),[50,75,90,100]).round(1),[int(F[i]) for i,k in zip(CF,np.linalg.norm(e,axis=1)) if k>4])
        k=np.where(np.linalg.norm(e,axis=1)[:,None]<14,e,0);W_=g/np.maximum(g.sum(1,keepdims=True),1);B.OFF[0]-=W_@k*.5;B.OFF[1]+=W_@k*.5
    tg=torso_gap(res);need=np.maximum(0,8.-tg.min(0));print('blade in body, frames',int((need>1).sum()),'worst',need.max().round(1),[int(f) for f in F[need>3]][::4])
    if big==4:break
    add=need*1.2*(1-near);from scipy.ndimage import maximum_filter1d
    add=np.maximum(add,.0);add=gf(maximum_filter1d(add,7),2.5);xtra+=add
    d=(B.CP[1]-B.CP[0])[:,:2];l=np.linalg.norm(d,axis=1,keepdims=True);m=np.minimum(add[:,None],np.maximum(0,82-l));B.CP[1][:,:2]+=d/l*m/2;B.CP[0][:,:2]-=d/l*m/2
print('extra distance',np.percentile(xtra,[50,90,99]).round(1))
out=[]
for w in(0,1):
    M,rep,shr,SCw,Rp,pel,yp=body(w,idx[w],LEFT[w]);Pq,Yq=feet(M,pel,yp,cr[w]);sink,D=legs(M,Pq,Yq,pel);sk=gf(np.maximum(sink,0),1.2);print('sink',np.percentile(sk,[50,90,99]).round(1))
    T=np.tile(np.eye(4),(N,1,1));T[:,2,3]=-sk;M=np.einsum('nij,nbjk->nbik',T,M);setlegs(M,D,Yq,Pq[...,2]);M[:,I('Motion')]=M[:,I('pelvis')]
    for n in('face','ceyebrow','jaw','lblip2','leye','rblip2','ltlip2','rtlip2','reye'):M[:,I(n)]=M[:,I('cranium')]
    M[:,0]=np.eye(4);out.append(M)
    st=np.linalg.norm(np.diff(pt(M,I('ltalus')),axis=0),axis=1);print('steps',int(((Pq[0][1:,2]>0)&(Pq[0][:-1,2]==0)).sum()+((Pq[1][1:,2]>0)&(Pq[1][:-1,2]==0)).sum()))
np.savez_compressed('pose1.npz',M=np.array(out).astype('f4'),CF=CF,F=F)
np.savez_compressed('root.npz',CP=np.array(B.CP),ax=np.arctan2(*(B.CP[1]-B.CP[0])[:,1::-1].T))
