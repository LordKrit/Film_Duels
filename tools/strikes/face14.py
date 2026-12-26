# face14.py : the form clips for the face skeleton (pal_f9), on the same frame numbers as in _humanoid
import sys,os;os.chdir('/tmp/duel/w');sys.path.insert(0,'/tmp/duel/w')
import numpy as np,struct as st,zipfile,re
from scipy.spatial.transform import Rotation as R
from jk import GLA
O='/tmp/duel/out/models/players/_humanoid/'
cfg=open(O+'animation.cfg',encoding='latin1').read();at=lambda n:tuple(map(int,re.search(r'(?m)^\s*%s\s+(\d+)\s+(\d+)'%n,cfg).groups()))
d0=open(O+'pal_f9.gla','rb').read();g=GLA(d0);f=g.n;nb=g.nb;H=GLA(open(O+'_humanoid.gla','rb').read());NB=H.nb;L=at('BOTH_STRIKES_ONE')[1];assert at('BOTH_MAKASHI_ONE')[0]==f,(f,at('BOTH_MAKASHI_ONE'))
print('bones',NB,nb,'frames',f,'clip',L,'master',H.n)
# raw pool access: index table (3 bytes a bone) and pool of 14 byte entries
def table(d,g):return np.frombuffer(d,'u1',g.n*g.nb*3,g.of).reshape(g.n,g.nb,3)
def full(t):return t[...,0].astype('u4')|t[...,1].astype('u4')<<8|t[...,2].astype('u4')<<16
hd=open(O+'_humanoid.gla','rb').read();ht=table(hd,H);hp=np.frombuffer(hd,'V14',(H.oe-H.op)//14,H.op)
REAL={'MAKASHI','MAULSTAFF','MAULBROKEN'};old=(g.oe-g.op)//14
gt=table(d0,g);rows=[];used=[];order=[]
for nm in('MAKASHI','DJEMSO','SORESU','MAULSTAFF','MAULBROKEN'):
    for p in('ONE','TWO'):
        a,n=at('BOTH_%s_%s'%(nm,p));assert n==L and a==f+len(order)*L;order.append(a)
        if nm in REAL:rows.append(('real',full(ht[a:a+L])))
        else:b=at('BOTH_STRIKES_'+p)[0];rows.append(('same',full(gt[b:b+L])))      # those two forms fall back to the first set
u=np.unique(np.concatenate([r[1].ravel() for r in rows if r[0]=='real']));new=hp[u];assert old+len(u)<2**24
still=full(gt[21315:21316])[0]                                                       # the face bones at rest
out=np.empty((len(rows)*L,nb),'<u4')
for k,(t,r) in enumerate(rows):
    if t=='same':out[k*L:(k+1)*L]=r
    else:out[k*L:(k+1)*L,:NB]=np.searchsorted(u,r)+old;out[k*L:(k+1)*L,NB:]=still[NB:]
d=bytearray(d0[:g.of+f*nb*3]);d+=out.reshape(-1).view('u1').reshape(-1,4)[:,:3].tobytes();d+=bytes(-len(d)%4)
st.pack_into('<i',d,88,len(d));d+=d0[g.op:]+new.tobytes();st.pack_into('<i',d,76,f+len(out));st.pack_into('<i',d,96,len(d))
c=GLA(bytes(d));assert c.n==H.n==f+len(out)
for x in(0,21315,195100,f-1):assert (c.raw(x)==g.raw(x)).all()
rng=np.random.default_rng(1)
for x in rng.integers(0,L,60):
    for k in(0,1,6,7,8,9):assert (c.raw(order[k]+x)[:NB]==H.raw(order[k]+x)).all()
    for k in(2,5):assert (c.raw(order[k]+x)==g.raw(at('BOTH_STRIKES_'+('ONE','TWO')[k%2])[0]+x)).all()
p='/mnt/user-data/outputs/fd/zzz_zz_zz_zz_zz_film_duels_face.pk3'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:z.writestr(zipfile.ZipInfo('models/players/_humanoid/pal_f9.gla',(2026,12,25,20,0,0)),bytes(d),zipfile.ZIP_DEFLATED,6)
print('gla',len(d),'pack',os.path.getsize(p),zipfile.ZipFile(p).testzip())
open('/tmp/fg/pal_f9_forms.gla','wb').write(d)
