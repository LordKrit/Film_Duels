# bout.py LOG FOE FOEMODEL t0 t1 OUT : a bout of the real duel code (its log), played by the clips as they go into the game
import sys,zlib,struct,bisect;from setshow import *;from scipy.spatial.transform import Rotation as R;from jk import GLA as JG,unc
P_='/mnt/user-data/uploads/players/'
def vader():
    d=zlib.decompress(open(__import__('os').environ.get('CLP','clips')+'/95.vfc','rb').read());_,nb,n,k,_=struct.unpack_from('<4s4i',d);o=20+116*nb;pool=np.frombuffer(d,'V14',k,o);idx=np.frombuffer(d,'<u4',n*nb,o+14*k).reshape(n,nb);G=JG(open(P_+'_humanoid_vader_kenobi/_humanoid.gla','rb').read());return G,lambda f:unc(pool[idx[min(int(f)-539826,32869)]])
_g=None
def stock():
    global _g
    if _g is None:_g=JG(zipfile.ZipFile(Z).read('models/players/_humanoid/_humanoid.gla'))
    return _g,_g.loc
def slerp(A,B,k):
    q=R.from_matrix(A[:,:3,:3]);d=(q.inv()*R.from_matrix(B[:,:3,:3])).as_rotvec();o=A.copy();o[:,:3,:3]=(q*R.from_rotvec(d*k)).as_matrix();return o,k
def mix(A,B,k,base,G):
    if k<=0:return A
    if k>=1:return B
    o,_=slerp(A,B,k);b=base[:,:3,3];ja=np.einsum('bij,bj->bi',A[:,:3,:3],b)+A[:,:3,3];jb=np.einsum('bij,bj->bi',B[:,:3,:3],b)+B[:,:3,3];o[:,:3,3]=ja+(jb-ja)*k-np.einsum('bij,bj->bi',o[:,:3,:3],b);return o
class Man:
    def __init__(s,G,loc,ev):s.G,s.loc,s.ev,s.tm=G,loc,ev,[e[0] for e in ev];s.cur=None;s.k=-1;s.src=None
    def pose(s,t):
        i=bisect.bisect_right(s.tm,t)-1
        if i<0:i=0
        t0,at,sp,bl=s.ev[i];f=at+(t-t0)/50*sp;f0=int(np.floor(f));lo=(f0-539826)//16435 if f0>=539826 else f0;L=mix(s.loc(f0),s.loc(min(f0+1,(539826+32869) if f0>=539826 else f0+1)),f-f0,s.G.base,s.G)
        if i!=s.k:
            # a jump in the clip, not a mere change of speed: blend from what was shown
            p=s.ev[i-1] if i else None;cont=p and abs((p[1]+(t0-p[0])/50*p[2])-at)<1.2
            if not cont:s.src=s.cur;s.b0=t0;s.bl=bl
            s.k=i
        if s.src is not None and s.bl>0:
            k=(t-s.b0)/s.bl
            if k<1:L=mix(s.src,L,max(k,0),s.G.base,s.G)
            else:s.src=None
        s.cur=L;return s.G.glob(L)
def run(log,foe,fm,t0,t1,out,title,W=1280,H=720,still_=None,fps=30):
    ev=[[],[]];P=[];vi=0;hits=[]
    for l in open(log):
        a=l.split()
        if not a:continue
        if a[0]=='W' and a[3]=='vader':vi=int(a[1])
        if a[0]=='A':ev[int(a[1])].append((int(a[2]),float(a[3]),float(a[4]),float(a[5])))
        if a[0]=='P':P.append((int(a[1]),int(a[2]),[float(x) for x in a[4:8]],[float(x) for x in a[11:15]]))
    tm=np.array([p[0] for p in P]);pos=np.array([[p[2],p[3]] for p in P]);pos[...,3]=np.degrees(np.unwrap(np.radians(pos[...,3]),axis=0))
    ts=np.arange(t0,t1,1000/fps);Q=np.stack([np.stack([np.interp(ts,tm,pos[:,i,k]) for k in range(4)],-1) for i in(0,1)],1)
    men=[None,None];men[vi]=Man(*vader(),ev[vi]);G,lc=stock();men[1-vi]=Man(G,lc,ev[1-vi]);out_=[[],[]]
    for j,t in enumerate(ts):
        for i in(0,1):
            M=men[i].pose(t);x,y,z,yw=Q[j,i];T=np.eye(4);T[:3,:3]=R.from_euler('z',yw+90,degrees=True).as_matrix();T[:3,3]=(x,y,27.53);q_=SC if i==vi else dict(obiwan=1.01,luke=.95).get(foe,1.);T=np.diag([1,1,1,1.])@T@np.diag([q_,q_,q_,1.]);T[2,3]=27.53+24*(q_-1);out_[i].append((T@M).astype('f4'))
    X=np.array(out_[vi]);Y=np.array(out_[1-vi]);A_=np.array([-20.079641,-3.504111,37.484693]);B_=np.array([-20.143368,-4.489259,37.644138])
    def bd(M,G,m,own):
        h=M[:,G.low['rhang_tag_bone']].astype(float)
        if own:sk=model(m)[0];return np.einsum('nij,j->ni',h[:,:3,:3],sk.bp)+h[:,:3,3],nz(np.einsum('nij,j->ni',h[:,:3,:3],sk.bd))
        return h[:,:3,:3]@A_+h[:,:3,3],nz(h[:,:3,:3]@(B_-A_))
    va,vb=bd(X,men[vi].G,'vader_kenobi',1),bd(Y,G,fm,0);c=lambda q,k:np.c_[q[0],q[1],np.tile(CL[k],(len(ts),1))]
    mid=Q[...,:2].mean(1);ax=Q[:,1-vi,:2]-Q[:,vi,:2];an=np.unwrap(np.arctan2(ax[:,1],ax[:,0]));s_=fps*.9;an=an[0]+(gf(an,s_,mode='nearest')-an[0]);th=an-np.radians(68)+np.radians(16)*np.sin(np.arange(len(ts))/fps*.35);mid=gf(mid,fps*.35,axis=0,mode='nearest');sep=gf(np.linalg.norm(ax,axis=1),fps*.6,mode='nearest');far=128+np.maximum(sep-55,0)*.95
    cam_=np.c_[mid[:,0]+np.cos(th)*far,mid[:,1]+np.sin(th)*far,np.full(len(ts),56.),mid,np.full(len(ts),37.),np.full(len(ts),44.)]
    cam_[:,2]+=3;cam_[:,5]+=2;sel=range(len(ts)) if still_ is None else still_;sel=list(sel);foe_=fm;scene('/tmp/fg/m/bout.bin','vader_kenobi',foe_,cam_[sel],c(va,'red')[sel],c(vb,'blue' if foe=='obiwan' else 'green')[sel],X[sel],Y[sel])
    if still_ is not None:
        r=subprocess.run(['/tmp/fg/mesh','/tmp/fg/m/bout.bin','400','300'],stdout=subprocess.PIPE).stdout;I=np.frombuffer(r,'u1').reshape(len(sel),300,400,3)[...,::-1];I=list(I)+[I[0]*0]*(-len(I)%6);cv2.imwrite(out,np.vstack([np.hstack(I[k:k+6]) for k in range(0,len(I),6)]));return
    F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';p=subprocess.Popen(['/tmp/fg/mesh','/tmp/fg/m/bout.bin',str(W),str(H)],stdout=subprocess.PIPE);subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-vf',f"drawtext=fontfile={F}:text='{title}':x=36:y=h-54:fontsize=24:fontcolor=white@0.85",'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=p.stdout,check=True);p.wait()
if __name__=='__main__':
    a=sys.argv;run(a[1],a[2],a[3],float(a[4]),float(a[5]),a[6],a[7],still_=None if len(a)<9 else range(0,int((float(a[5])-float(a[4]))*.03),int(a[8])))
