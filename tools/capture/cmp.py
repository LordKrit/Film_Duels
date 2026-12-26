# cmp.py OUT who0 who1 out.mp4|out.jpg [ext bin|out] : the film on the left, our skeleton from the same camera on the right, picture by picture
import sys,cv2,numpy as np,json,subprocess;sys.path.insert(0,'/tmp/duel/w');A_=sys.argv[:];sys.argv=sys.argv[:1];from build import *
OUT,w0,w1,of=A_[1:5];ext=A_[5] if len(A_)>5 else 'out';m=json.load(open(f'/tmp/vp/{OUT}.json'));z=np.load(f'/tmp/yp/{OUT}_cam.npz');q=np.load(f'/tmp/vp/{OUT}_fit.npz');J_=q['J'].astype(float);c0=J_[:,:,6:8].mean((1,2))[:,:2].mean(0);f=open(f'/tmp/fg/c/{OUT}.{ext}','rb')
if ext=='bin':N,NB_=np.frombuffer(f.read(8),'<i4');f.read(NB_*(32+4+12))
X=np.frombuffer(f.read(),'<f4').reshape(2,len(J_),53,4,4).astype(float).transpose(1,0,2,3,4);T=len(X);GR=-27.53 if 0 else None
CL=dict(maul=((1,.12,.08),4,2),quigon=((.15,1,.2),5,1),obiwan=((.12,.35,1),2,1),anakin=((.12,.35,1),3,1),dooku=((1,.10,.12),0,1));JN=['lhumerus','rhumerus','lradius','rradius','lhand','rhand','lfemurYZ','rfemurYZ','ltibia','rtibia','ltalus','rtalus']
zl=min(pt_z for pt_z in [np.percentile(np.einsum('tnij,j->tni',X[:,:,I(b),:3,:3],base[I(b)])[...,2]+X[:,:,I(b),2,3],2) for b in('ltalus','rtalus')])-36.5*np.percentile(J_[:,:,10:12,2],2)
W=lambda p:(p-np.array([0,0,zl]))/36.5+np.r_[c0,0];jn=lambda b:np.einsum('tnij,j->tni',X[:,:,I(b),:3,:3],base[I(b)])+X[:,:,I(b),:3,3];J=[W(jn(b)) for b in JN]
for k in(10,11):J.append(J[k]+np.einsum('tnij,j->tni',X[:,:,I(JN[k]),:3,:3],np.array([0,-6.4,-2.6]))/36.5)
g=W(bpt(X));u=bdr(X);th_=X[:,:,I('thoracic'),:3,:3];who=[w0,w1];man=np.concatenate([np.stack(J,2).reshape(T,2,42),g,u,(J[0]+J[1])/2,th_[...,:,2],-th_[...,:,1],np.tile(np.array([CL[w][2] for w in who],float)[None,:,None],(T,1,1)),np.tile(np.array([CL[w][0] for w in who]),(T,1,1)),np.tile(np.array([CL[w][1] for w in who],float)[None,:,None],(T,1,1))],2)
ti=np.minimum(np.round(z['ti']).astype(int),T-1);c=z['cam'];y,x=c[:,0],c[:,1];fwd=np.stack([-np.sin(y)*np.cos(x),np.cos(y)*np.cos(x),np.sin(x)],1);e=np.c_[z['cpos'],np.full(len(c),float(z['ch']))];fv=np.degrees(2*np.arctan(960/(float(z['F0'])*np.exp(c[:,3]))));a_=np.concatenate([e,e+fwd*3,fv[:,None],man[ti].reshape(len(ti),-1)],1).astype('<f4');b=f'/tmp/yp/cmp_{OUT}.bin';open(b,'wb').write(np.array([len(a_),2],'<i4').tobytes()+a_.tobytes())
p=subprocess.Popen(['/tmp/fg/fvn',b,'960','540'],stdout=subprocess.PIPE);cap=cv2.VideoCapture(f"/tmp/moc/src/{m['take']}.mp4");cap.set(1,m['a0']);LUT=(255*(np.arange(256)/255.)**.62).astype('u1');F=[]
for i in range(len(ti)):
    ok,im=cap.read();im=cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA);im=cv2.LUT(im,LUT) if m['take'][0]=='f' else im;r=np.frombuffer(p.stdout.read(960*540*3),'u1').reshape(540,960,3)[...,::-1];k=np.hstack([im,r]);cv2.putText(k,str(m['a0']+i),(972,30),0,.8,(200,200,200),1,cv2.LINE_AA);F.append(k)
if of.endswith('jpg'):
    n=24;s=[F[int(i)] for i in np.linspace(0,len(F)-1,n)];s=[cv2.resize(x,(960,270),interpolation=cv2.INTER_AREA) for x in s];cv2.imwrite(of,np.vstack([np.hstack(s[k:k+3]) for k in range(0,n,3)]),[1,86])
else:
    v=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x540','-r',str(m['fps']),'-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',of],stdin=subprocess.PIPE);[v.stdin.write(x.tobytes()) for x in F];v.stdin.close();v.wait()
