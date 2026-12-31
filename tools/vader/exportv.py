# exportv.py: the two clips, packed as a skeleton file stores them -> clips/<nb>.vfc (pool + frames + the skeleton they fit)
import sys,struct,zlib,numpy as np;sys.path.insert(0,'/home/claude/v/fd/tools/w')
from jk import GLA,unc,cfg;from base import path;from scipy.spatial.transform import Rotation as R
P='/mnt/user-data/uploads/players/';PT=path();N=16435;from world4 import SC,DS
def rz(a):
    c,s=np.cos(a),np.sin(a);o=np.zeros((len(a),4,4));o[:,0,0]=c;o[:,0,1]=-s;o[:,1,0]=s;o[:,1,1]=c;o[:,2,2]=o[:,3,3]=1;return o
for m,sk in(('vader_kenobi','_humanoid_vader_kenobi'),('agen_kolar','_humanoid')):
    G=GLA(open(P+sk+'/_humanoid.gla','rb').read());nb=G.nb;c=cfg(P+sk+'/animation.cfg');MO=G.loc(c['BOTH_STAND2'][0])[G.low['motion']];out=[]
    for w in(0,1):
        M=np.load(f'/tmp/vs/M_{m}_{w}.npz')['M'].astype(float);assert np.isfinite(M).all();T=np.tile(np.eye(4),(N,1,1));T[:,0,3]=-PT[:,w*4]*DS/SC;T[:,1,3]=-PT[:,w*4+1]*DS/SC;T[:,2,3]=-27.53;X=rz(-(np.radians(PT[:,w*4+2])+np.pi/2))@T;M=np.einsum('nij,nbjk->nbik',X,M);M[:,0]=np.eye(4);M[:,G.low['motion']]=MO
        L=np.stack([M[:,b] if G.par[b]<0 else np.linalg.inv(M[:,G.par[b]])@M[:,b] for b in range(nb)],1);L[:,G.low['motion']]=MO
        bd=abs(L[:,:,:3,3]).max((0,2));print([(G.name[i],G.name[G.par[i]],bd[i].round()) for i in range(nb) if bd[i]>400])
        x=L.reshape(-1,4,4);ort=abs(np.einsum('nji,njk->nik',x[:,:3,:3],x[:,:3,:3])-np.eye(3)).max();u,_,v=np.linalg.svd(x[:,:3,:3]);q=R.from_matrix(u@v).as_quat()[:,[3,0,1,2]];V=np.rint(np.c_[(q+2)*16383,(x[:,:3,3]+512)*64]);assert V.min()>=0 and V.max()<65536;r=V.astype('<u2').view('V14').reshape(-1,nb);out.append(r)
        # back again: error, and feet against the clips that are there now
        B=G.glob(unc(r.reshape(-1)).reshape(N,nb,4,4));e=[]
        for n in('rhang_tag_bone','ltalus','cranium','rhand'):b=G.low[n];p=G.base[b][:3,3];e.append(np.linalg.norm((B[:,b,:3,:3]@p+B[:,b,:3,3])-(M[:,b,:3,:3]@p+M[:,b,:3,3]),axis=1).max())
        t=G.low['ltalus'];pz=(B[:,t,:3,:3]@G.base[t][:3,3]+B[:,t,:3,3]);pv=G.low['pelvis'];h=(B[:,pv,:3,:3]@G.base[pv][:3,3]+B[:,pv,:3,3]);print(m,w,'ortho',ort.round(5),'packing error units',np.round(e,3),'ankle z median',np.median(pz[:,2]).round(2),'pelvis median',np.median(h,0).round(2),'root sizes',abs(L[:,0]-np.eye(4)).max().round(4))
    a=np.concatenate(out);pool,idx=np.unique(a,return_inverse=True);b=struct.pack('<4s4i',b'VFC1',nb,len(a),len(pool),0)
    for i in range(nb):b+=G.name[i].encode().ljust(64,b'\0')+struct.pack('<i',G.par[i])+G.base[i][:3].astype('<f4').tobytes()
    b+=pool.tobytes()+idx.reshape(-1).astype('<u4').tobytes();import os;os.makedirs('clips',exist_ok=True);z=zlib.compress(b,9);open(f'clips/{nb}.vfc','wb').write(z);print(nb,'frames',len(a),'pool',len(pool),len(z)/1e6,'MB')
