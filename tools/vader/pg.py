import os,sys;os.chdir('/tmp/fg');sys.path.insert(0,'/tmp/fg')
src=open('bout.py').read().split("if __name__=='__main__'")[0]
if len(sys.argv)>1:src=src.replace("open('clips/95.vfc'","open('%s/95.vfc'"%sys.argv[1])
exec(src);import bridge
from scipy.spatial.transform import Rotation as R
sk=model('vader_kenobi')[0]
def seg(p,u,q,v,L=(2,38)):
    s=np.linspace(*L,60);A=p+u*s[:,None];B_=q+v*s[:,None];return np.linalg.norm(A[:,None]-B_[None],axis=2).min()
T=[l.split() for l in __import__('base').table()];con=np.array(sorted({int(a[1]) for a in T if a[0]=='contact'}))
def go(log,foe):
    ev=[[],[]];P=[];vi=0
    for l in open(log):
        a=l.split()
        if not a:continue
        if a[0]=='W' and a[3]=='vader':vi=int(a[1])
        if a[0]=='A':ev[int(a[1])].append((int(a[2]),float(a[3]),float(a[4]),float(a[5])))
        if a[0]=='P':P.append((int(a[1]),[float(x) for x in a[4:8]],[float(x) for x in a[11:15]]))
    tm=np.array([p[0] for p in P]);pos=np.array([[p[1],p[2]] for p in P]);pos[...,3]=np.degrees(np.unwrap(np.radians(pos[...,3]),axis=0));men=[None,None];men[vi]=Man(*vader(),ev[vi]);G,lc=stock();men[1-vi]=Man(G,lc,ev[1-vi]);D=[];hh=[]
    A_=np.array([-20.079641,-3.504111,37.484693]);B_=np.array([-20.143368,-4.489259,37.644138])
    # touches: the clip runs over a contact frame, undisturbed by a blend
    for i,(t0,at,sp,bl) in enumerate(ev[vi]):
        t1=ev[vi][i+1][0] if i+1<len(ev[vi]) else t0;x0=(at-539826)%16435;x1=x0+(t1-t0)/50*sp
        for c in con[(con>=x0)&(con<x1+.02)]:
            t=t0+(c-x0)/sp*50
            if t-t0<bl or t>40000:continue
            out=[]
            for k in(0,1):
                M=men[k].pose(t);x,y,z,yw=[np.interp(t,tm,pos[:,k,j]) for j in range(4)];q_=1.13 if k==vi else dict(obiwan=1.01,luke=.95)[foe];X=np.eye(4);X[:3,:3]=R.from_euler('z',yw+90,degrees=True).as_matrix()*q_;X[:3,3]=(x,y,27.53+24*(q_-1));H=X@M[men[k].G.low['rhang_tag_bone']]
                if k==vi:out.append((H[:3,:3]@sk.bp+H[:3,3],nz(H[:3,:3]@sk.bd)))
                else:a=H[:3,:3]@A_+H[:3,3];out.append((a,nz(H[:3,:3]@(B_-A_))))
            D.append(seg(*out[0],*out[1]))
    return np.array(D)
for foe in('obiwan','luke'):
    D=np.concatenate([go(f'/tmp/simt/v4/b_{foe}_{k}.log',foe) for k in(1,2)]);print(foe,'touches',len(D),'gap between the blades, cm: 50/90/95',(np.percentile(D,[50,90,95])*2.54/1.0*.72).round(1),'units',np.percentile(D,[50,90,95]).round(2))
