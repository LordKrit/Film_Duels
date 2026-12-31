import os,sys;os.chdir('/tmp/fg');sys.path.insert(0,'/tmp/fg')
from setshow import *
import vset as VS
pre=sys.argv[1] if len(sys.argv)>1 else '/tmp/vs'
T=[l.split() for l in __import__('base').table()];hold=np.zeros(16435,bool)
for a in T:
    if a[0] in('hold','stance'):hold[int(a[5])+4:int(a[7])]=1
sk=model('vader_kenobi')[0];I=sk.i
for w in(0,1):
    M=np.load(f'{pre}/M_vader_kenobi_{w}.npz')['M'];v=np.load(f'{pre}/v{w}.npz');J=lambda n:ap(M[:,I(n)],np.broadcast_to(sk.b[I(n)],(len(M),3)));st=v['sty']>.9;cut=v['cut'];kb=[]
    for s in'lr':
        h,k,a=J(s+'femurYZ'),J(s+'tibia'),J(s+'talus');kb.append(np.degrees(np.arccos(np.clip((nz(k-h)*nz(a-k)).sum(1),-1,1))))
    kb=np.stack(kb,1);an=np.stack([J('ltalus'),J('rtalus')],1);pl=an[:,:,2]-an[:,:,2].min()<1.2*0+np.percentile(an[:,:,2],2)-an[:,:,2].min()+.9
    sl=np.linalg.norm(np.diff(an[:,:,:2],axis=0),axis=2)*30/36.5;ok=~cut[1:]&st[1:];both=pl.all(1)
    print(w,'knee bend hold L/R',np.median(kb[hold&st],0).round(),'all 50/90',np.percentile(kb[st],[50,90]).round(),'standing leg 50/90',np.percentile(kb[st].min(1),[50,90]).round(),'both feet down',both[st].mean().round(2),'slide of a planted foot m/s 50/95',np.percentile(sl[(pl[1:]&pl[:-1])&ok[:,None]],[50,95]).round(2),'head top z',np.median((J('cranium')[:,2])[st]).round(1),'hip',np.median(J('pelvis')[st][:,2]).round(1),'hold hip',np.median(J('pelvis')[hold&st][:,2]).round(1))
    H=v['g']-v['sm'];d=np.linalg.norm(np.diff(H,axis=0),axis=1)*30*1.13;print('   hand against chest m/s mean',d[ok].mean().round(2),'nearly still',(d[ok]<.28).mean().round(2),'| hold still',(d[hold[1:]&ok]<.28).mean().round(2))
