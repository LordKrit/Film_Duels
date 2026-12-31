# sfilm.py NAME out.mp4 [sheet step]: film left, our models right, same frame, same view
import sys;from mfilm import *;from shotkeys import S as SH
import shotframes as SF
def go(N,out,sheet=0,free=None,half=0):
    q=SH[N];z=dict(np.load(f'/tmp/vp/s_{N}_fit.npz'));ma,mb='vader_kenobi',q['who'];np.savez('/tmp/vp/tmp_fit.npz',**{k:z[k] for k in('J','g','u','sm','Rp','Rc','two')})
    zz,X,_=bake('tmp',ma,mb);qs=float(z['qs']);z2={k:z[k].copy() for k in('J','g','u','sm','Rp','Rc','two')}
    rz=float(z['raise_'])
    for k in('J','g','sm'):z2[k]=(z2[k]-[0,0,rz]+[0,0,.035-.02])/qs-[0,0,.035-.02]
    Y=retarget(model(mb)[0],z2,1);DN=np.diag([qs,qs,qs,1.]);DN[2,3]=.02*KW*(1-qs)+rz*KW;Y=(np.einsum('ij,nbjk->nbik',DN,Y[0]),Y[1]*qs+[0,0,DN[2,3]],Y[2]);x0,y0,x1,y1=q['crop'];W=960;H=int(round(W*(y1-y0)/(x1-x0)/2)*2);t=z['t'];cam=np.zeros((len(t),7));c=z['cam']*KW;c[:,2]+=.035*KW;cam[:,:3]=c;cam[:,3:6]=c;cam[:,4]=0;cam[:,6]=float(z['fov'])
    if free is not None:
        J_=z['J'];hh=J_[:,:,6:8].mean(2);md=gf(hh.mean(1),20,axis=0,mode='nearest');ax=hh[:,1]-hh[:,0];an=np.arctan2(ax[:,1].mean(),ax[:,0].mean())+np.radians(free);dd=1.9+.75*float(np.linalg.norm(ax[:,:2],axis=1).max());cam[:,0]=(md[:,0]+np.cos(an)*dd)*KW;cam[:,1]=(md[:,1]+np.sin(an)*dd)*KW;cam[:,2]=1.45*KW;cam[:,3]=md[:,0]*KW;cam[:,4]=md[:,1]*KW;cam[:,5]=1.08*KW;cam[:,6]=52.
    fr=range(q['a'],q['b']+1);idx=np.array([int(np.argmin(abs(t-f))) for f in fr]);p='/tmp/fg/m/s.bin'
    if free is not None:W,H=960,540
    if half:W,H=1280,720;fr=list(np.arange(q['a'],q['b']+.01,.5));idx=np.array([int(np.argmin(abs(t-f))) for f in fr])
    if sheet:sel=list(range(0,len(idx),sheet));idx=idx[sel];fr=[fr[i] for i in sel]
    oc='blue';scene(p,ma,mb,cam[idx],bl(X,'red')[idx],bl(Y,oc)[idx],X[0][idx],Y[0][idx]);raw=subprocess.run(['/tmp/fg/mesh_s',p,str(W),str(H)],stdout=subprocess.PIPE).stdout;R=np.frombuffer(raw,np.uint8).reshape(len(idx),H,W,3)[...,::-1];O=[]
    for i,f in enumerate(fr):
        a=SF.crop(q['clip'],f,q['crop'],W,H) if free is None else None
        O.append(np.hstack([a,R[i]]) if free is None else R[i])
    return O
if __name__=='__main__':
    N,out=sys.argv[1:3];O=go(N,out,int(sys.argv[3]) if len(sys.argv)>3 else 0)
    if len(sys.argv)>3:
        for i,o in enumerate(O):cv2.putText(o,str(SH[N]['a']+i*int(sys.argv[3])),(10,40),0,1.1,(0,255,255),2)
        O=[cv2.resize(o,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA) for o in O]
        while len(O)%2:O.append(O[-1]*0)
        cv2.imwrite(out,np.vstack([np.hstack(O[i:i+2]) for i in range(0,len(O),2)]),[1,85])
    else:
        h,w=O[0].shape[:2];pp=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
        for o in O:pp.stdin.write(o.tobytes())
        pp.stdin.close();pp.wait()
