import sys;sys.path.insert(0,'/tmp/fg')
from filmmove import *;from setshow import PT,SC,DS,ZF,A4,JG,unc,NF;import struct,zlib
def old(w,m='vader_kenobi'):
    d=zlib.decompress(open('/tmp/fg5/clips_p4/95.vfc','rb').read());_,nb,n,k,_=struct.unpack_from('<4s4i',d);o=20+116*nb;pool=np.frombuffer(d,'V14',k,o);idx=np.frombuffer(d,'<u4',n*nb,o+14*k).reshape(n,nb)[w*NF:(w+1)*NF]
    G=JG(open('/mnt/user-data/uploads/players/_humanoid_vader_kenobi/_humanoid.gla','rb').read());P_=unc(pool);L_=P_[idx].astype('f4');M=np.zeros_like(L_)
    for j in G.ord:M[:,j]=L_[:,j] if G.par[j]<0 else M[:,G.par[j]]@L_[:,j]
    a=np.radians(PT[:,w*4+2])+np.pi/2;c,s=np.cos(a),np.sin(a);T=np.zeros((NF,4,4));T[:,0,0]=c;T[:,0,1]=-s;T[:,1,0]=s;T[:,1,1]=c;T[:,2,2]=T[:,3,3]=1;T[:,0,3]=PT[:,w*4]*DS/SC;T[:,1,3]=PT[:,w*4+1]*DS/SC;T[:,2,3]=27.53
    M=np.einsum('nij,nbjk->nbik',T,M);sk=model(m)[0];g=np.einsum('nij,j->ni',M[:,sk.tb,:3,:3],sk.bp)+M[:,sk.tb,:3,3];u=nz(np.einsum('nij,j->ni',M[:,sk.tb,:3,:3],sk.bd));return np.einsum('ij,nbjk->nbik',A4,M).astype('f4'),g*SC+[0,0,ZF*(1-SC)],u
OLD=[old(0),old(1)]
v=np.load('/tmp/fg5/v0_p4.npz');k=v['sty']>.9;print('rebuilt pass 4 hilt against its solution, units',np.percentile(np.linalg.norm(OLD[0][1]-(v['g']*36.5*SC+[0,0,ZF*(1-SC)]),axis=1)[k],[50,90]).round(2))
def pic(X,Y,w,g,t,deg,W=960,H=720):
    k=np.floor(g).astype(int);k2=np.minimum(k+1,t);b=(g-k)[:,None];at=lambda Z:(Z[0][k]*(1-b[...,None,None])+Z[0][k2]*b[...,None,None],Z[1][k]*(1-b)+Z[1][k2]*b,nz(Z[2][k]*(1-b)+Z[2][k2]*b));A,B=at(X),at(Y);cs=np.array([cam(int(x),deg,0,125) for x in g]);cs=gf(cs,3,axis=0,mode='nearest');c=lambda Z,o:np.concatenate([Z[1],Z[2],np.tile(np.array(CL[o],float),(len(g),1))],1);scene('/tmp/fg/m/bn.bin','vader_kenobi','Obiwan_Exile',cs,c(A,'red'),c(B,'blue'),A[0].astype('f4'),B[0].astype('f4'));r=subprocess.run(['/tmp/fg/mesh_s','/tmp/fg/m/bn.bin',str(W),str(H)],stdout=subprocess.PIPE).stdout;return np.frombuffer(r,'u1').reshape(len(g),H,W,3)[...,::-1]
MV=[('Overhead',0,212,227,243,90),('High from his right',0,90,103,119,90),('From his right',0,182,195,211,60),('From his left, low',0,150,164,180,90),('From his left',0,30,42,58,90),('High from his left',0,0,12,28,90),('Two blows in a row',1,4846,4857,4866,-90),('Side step and cut',1,9682,9702,9712,-90)]
pp=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','60','-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','bnow.mp4'],stdin=subprocess.PIPE);S=[]
for nm,w,a,t,e,deg in MV:
    g=np.r_[np.full(6,a),np.arange(a,e+.01,.5),np.full(8,e)];a_=pic(OLD[w],O(1-w),w,g,e,deg);b_=pic(V(w),O(1-w),w,g,e,deg);P=[]
    for x,y in zip(a_,b_):c_=np.full((1080,1920,3),(20,18,17),'u1');c_[150:870]=np.hstack([x,y]);P.append(lab(c_,[(40,60,nm,30),(40,890,'Pass 4',24),(1000,890,"Now, with the film's motion",24)]))
    for k in(1,2,1):
        for p in P:
            for _ in range(k):pp.stdin.write(p.tobytes())
    S.append(np.hstack([cv2.resize(P[int(6+2*(f-a))][150:870],(480,180)) for f in np.linspace(a+2,t,4)]))
pp.stdin.close();pp.wait();cv2.imwrite('/tmp/look/bn.jpg',np.vstack(S))
