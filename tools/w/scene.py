# scene.py NAME OUT.mp4 [from to] : /tmp/hx9/NAME.pkl as a film with plain figures (no game models), camera round the fight
import os,sys,pickle,subprocess;from build import *;from scipy.ndimage import gaussian_filter1d as gf
sc=pickle.load(open('/tmp/hx9/%s.pkl'%sys.argv[1],'rb'));CL=dict(maul=((1,.12,.08),4),mauls=((1,.12,.08),4),quigon=((.15,1,.2),5),obi1=((.12,.35,1),2),obiwan=((.12,.35,1),2),anakin=((.12,.35,1),3),dooku=((1,.10,.12),0),mace=((.62,.15,1),1),sidious=((1,.10,.12),0))
names=dict(maul='Darth Maul',mauls='Darth Maul',quigon='Qui-Gon',obi1='Obi-Wan',obiwan='Obi-Wan',anakin='Anakin',dooku='Dooku',mace='Mace Windu',sidious='Sidious')
JN=['lhumerus','rhumerus','lradius','rradius','lhand','rhand','lfemurYZ','rfemurYZ','ltibia','rtibia','ltalus','rtalus'];ff=None
def side(o,T): # where to stand: the fighting pair seen across, nobody behind anybody; the camera walks slowly
    A=np.arange(0,360,4);S=np.c_[-np.sin(np.radians(A)),np.cos(np.radians(A))];o=gf(o,8,axis=0,mode='nearest');d=o[:,1:]-o[:,:1];l=np.linalg.norm(d,axis=2);near=l.argmin(1);C=np.zeros((T,len(A)))
    for k in range(d.shape[1]):C+=np.where(near==k,2.,.8)[:,None]*np.maximum(0,.75-np.abs(d[:,k]@S.T)/l[:,k:k+1])**2
    v=d[:,1]-d[:,0];C+=.5*np.maximum(0,.5-np.abs(v@S.T)/np.linalg.norm(v,axis=1)[:,None])**2
    C=C[::6];n=len(C);dA=np.abs((A[:,None]-A[None]+180)%360-180);G=np.where(dA>12,1e6,(dA/4)**2*.03);c=C[0].copy();B=[]
    for t in range(1,n):q=c[None]+G;B.append(q.argmin(1));c=q.min(1)+C[t]
    i=c.argmin();p=[i]
    for b in B[::-1]:i=b[i];p.append(i)
    p=np.unwrap(np.radians(A[p[::-1]]));return gf(np.interp(np.arange(T),np.arange(n)*6,p),14,mode='nearest')
for q,s in enumerate(sc):
    if os.environ.get('ONLY') and str(q) not in os.environ['ONLY']:continue
    n=s['n'];T=len(s['P']);c=np.radians(s['y']+90);Rm=np.zeros((T,n,3,3));Rm[...,0,0]=np.cos(c);Rm[...,0,1]=-np.sin(c);Rm[...,1,0]=np.sin(c);Rm[...,1,1]=np.cos(c);Rm[...,2,2]=1;off=np.concatenate([s['o'],np.full((T,n,1),24.)],2)
    W=lambda p:(np.einsum('tnij,tnj->tni',Rm,p)+off)/36.5;D=lambda d:np.einsum('tnij,tnj->tni',Rm,d);X=s['P'];jn=lambda b:np.einsum('tnij,j->tni',X[:,:,I(b),:3,:3],base[I(b)])+X[:,:,I(b),:3,3];J=[W(jn(b)) for b in JN]
    for k in(10,11):J.append(J[k]+D(np.einsum('tnij,j->tni',X[:,:,I(JN[k]),:3,:3],np.array([0,-6.4,-2.6])))/36.5)
    g=W(bpt(X));u=D(bdr(X));th_=X[:,:,I('thoracic'),:3,:3];up=D(th_[...,:,2]);fw=-D(th_[...,:,1]);sm=(J[0]+J[1])/2
    col=np.array([CL[w][0] for w in s['who']]);pid=np.array([CL[w][1] for w in s['who']],float)
    man=np.concatenate([np.stack(J,2).reshape(T,n,42),g,u,sm,up,fw,s['nb'][:,:,None].astype(float),np.tile(col,(T,1,1)),np.tile(pid[None,:,None],(T,1,1))],2)
    mid=gf((s['o'].min(1)+s['o'].max(1))/2,16,axis=0,mode='nearest')/36.5;r=gf(np.linalg.norm(s['o']-s['o'].mean(1,keepdims=True),axis=2).max(1),16,mode='nearest')/36.5
    ax=s['o'][:,1]-s['o'][:,0];an=np.unwrap(np.arctan2(ax[:,1],ax[:,0]));a=side(s['o'],T) if n>2 else an[0]+(gf(an,40,mode='nearest')-an[0])*.25+np.radians(-90)+np.linspace(0,.8,T);dist=(2.05 if n>2 else 2.45)+1.55*r;hz=1.55+.35*np.sin(np.linspace(0,3.1,T))
    e=np.c_[mid[:,0]+np.cos(a)*dist,mid[:,1]+np.sin(a)*dist,hz];to=np.c_[mid,np.full(T,.98)];a_=np.concatenate([e,to,np.full((T,1),52.),man.reshape(T,-1)],1).astype('<f4');lo,hi=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else(0,T);a_=a_[lo:hi]
    open('/tmp/fg/scene_%s.bin'%sys.argv[1],'wb').write(np.array([len(a_),n],'<i4').tobytes()+a_.tobytes())
    lab=' and '.join(dict.fromkeys(names[w] for w in s['who'][1:]));lab=names[s['who'][0]]+' against '+lab if s['who'][0] in('maul','dooku','mauls') else ' - '.join(names[w] for w in s['who'])
    p=subprocess.Popen(['/tmp/fg/fvn','/tmp/fg/scene_%s.bin'%sys.argv[1],'1280','720'],stdout=subprocess.PIPE);f_=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','30','-i','-','-vf',"drawtext=text='%s':x=36:y=h-58:fontsize=26:fontcolor=white@0.85:enable='lt(t,4)'"%lab+''.join(",drawtext=text='%s':x=w-tw-36:y=h-58:fontsize=26:fontcolor=white@0.8:enable='between(t,%.2f,%.2f)'"%(c_[2].replace(',','\\,'),c_[0],c_[1]) for c_ in s.get('cap',[])),'-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','/tmp/hx9/%s_%d.mp4'%(sys.argv[1],q)]
    subprocess.run(f_,stdin=p.stdout,check=True)
open('/tmp/hx9/l_%s.txt'%sys.argv[1],'w').write(''.join("file %s_%d.mp4\n"%(sys.argv[1],q) for q in range(len(sc))))
subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-f','concat','-i','/tmp/hx9/l_%s.txt'%sys.argv[1],'-c','copy','-movflags','+faststart',sys.argv[2]],check=True)
