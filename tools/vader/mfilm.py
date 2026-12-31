# mfilm.py SET OUT 'A name' 'B name' modelA modelB colA colB camdeg [slow t0 t1 ...] | --still t cam ...
import sys,json,subprocess,os,cv2,struct,numpy as np;from rtm import *
CL=dict(red=(1,.07,.06),blue=(.10,.32,1),green=(.12,1,.16))
SK={'vader_kenobi':'_humanoid_vader_kenobi','vader_bf2':'_humanoid_vader_bf2'}
SKIN={'agen_kolar':'model_default.skin'}
_c={}
def model(m):
    if m in _c:return _c[m]
    g=P+SK.get(m,'_humanoid');cfgp=(P+'_humanoid_vader_kenobi' if m=='vader_bf2' else g)+'/animation.cfg';sk=Skel(g+'/_humanoid.gla',cfgp,P+m+'/model.glm');d=sk.d;G=GLM(d);sh={}
    for l in open(P+m+'/'+SKIN.get(m,'model_default.skin'),encoding='latin1'):
        t=l.strip().split(',')
        if len(t)==2:sh[t[0].lower()]=t[1].strip()
    tex=[];keep=[];cache={}
    for i,(nm,_) in enumerate(G.surf):
        q=sh.get(nm,'*off')
        if q=='*off' or 'caps' in q:continue
        b=q.rsplit('/',1)[-1].rsplit('.',1)[0];im=None;fo=q.split('/')[-2]
        for ex in('.png','.jpg','.tga','.PNG'):
            f=P+fo+'/'+b+ex
            if os.path.exists(f):im=cv2.imread(f,cv2.IMREAD_UNCHANGED);break
        if b=='helmet' and im is None:im=cv2.imread(P+'vader_bf2/helmet.jpg') if os.path.exists(P+'vader_bf2/helmet.jpg') else None
        if im is None:print('no texture',m,nm,q);im=np.full((4,4,3),60,np.uint8)
        if im.ndim==2:im=cv2.cvtColor(im,cv2.COLOR_GRAY2BGR)
        a=im.shape[2]==4 and (im[...,3]<110).mean()>.01 and ('hair' in b or 'cape' in b or 'robe' in b)
        if max(im.shape[:2])>1024:k=1024/max(im.shape[:2]);im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
        im=im[...,:3] if im.shape[2]==4 and not a else im;im=cv2.cvtColor(im,cv2.COLOR_BGR2RGBA if im.shape[2]==3 else cv2.COLOR_BGRA2RGBA)
        gl=.55 if 'helmet' in b else .30 if 'vader' in m and 'cape' not in b else .16 if 'glove' in b or 'boot' in b else .05;keep.append((i,len(tex)));tex.append((im,4 if a else 3,gl,0.))
    # normals
    ns=struct.unpack_from('<i',d,152)[0];ol=struct.unpack_from('<i',d,148)[0];N=np.zeros((len(G.V),3))
    t=np.cross(G.V[G.T[:,1],:3]-G.V[G.T[:,0],:3],G.V[G.T[:,2],:3]-G.V[G.T[:,0],:3])
    key={};ix=np.zeros(len(G.V),int)
    for j,p in enumerate(map(tuple,np.round(G.V[:,:3],2))):ix[j]=key.setdefault(p,len(key))
    A=np.zeros((len(key),3))
    for k in range(3):np.add.at(A,ix[G.T[:,k]],t)
    N=nz(A[ix]);mp=dict(keep);T=[];S=[]
    for i,k in keep:q=G.T[G.C==i];T.append(q);S.append(np.full(len(q),k))
    T=np.concatenate(T);S=np.concatenate(S);us,inv=np.unique(T,return_inverse=True);T=inv.reshape(-1,3)
    b=struct.pack('<4i',len(us),len(T),sk.nb,len(tex))+G.V[us,:3].astype('<f4').tobytes()+N[us].astype('<f4').tobytes()+G.UV[us].astype('<f4').tobytes()+G.W[us].astype('<f4').tobytes()+G.B[us].astype('<i4').tobytes()+T.astype('<i4').tobytes()+S.astype('<i4').tobytes()
    for im,ch,gl,em in tex:b+=struct.pack('<3i2f',im.shape[1],im.shape[0],ch,gl,em)+im.tobytes()
    _c[m]=(sk,b);return _c[m]
def scene(path,ma,mb,cams,Ba,Bb,Ma,Mb):
    with open(path,'wb') as f:
        f.write(struct.pack('<2i',len(cams),2)+model(ma)[1]+model(mb)[1])
        for i in range(len(cams)):f.write(cams[i].astype('<f4').tobytes()+Ba[i].astype('<f4').tobytes()+Bb[i].astype('<f4').tobytes());f.write(Ma[i].astype('<f4').tobytes());f.write(Mb[i].astype('<f4').tobytes())
def bake(S,ma,mb):
    z=np.load(f'/tmp/vp/{S}_fit.npz');A=retarget(model(ma)[0],z,0,chin=.14);B=retarget(model(mb)[0],z,1);return z,A,B
def bl(A,c):return np.concatenate([A[1],A[2],np.tile(np.array(CL[c],float),(len(A[1]),1))],1)
if __name__=='__main__':
    S,OUT,A,B,ma,mb,ca,cb=sys.argv[1:9];cd=float(sys.argv[9]);z,X,Y=bake(S,ma,mb);J=z['J']+[0,0,.035];T=len(J)
    # camera: both bodies from boots to helmet and most of the blades stay in the picture
    g=(z['g']+[0,0,.035]).astype(float);tip=g+z['u']*.92;hip=J[:,:,6:8].mean(2);ax=hip[:,1]-hip[:,0];an=np.unwrap(np.arctan2(ax[:,1],ax[:,0]));a=an[0]+(gf(an,45,mode='nearest')-an[0])*.55+np.radians(cd)+np.linspace(0,.35,T)
    dv=np.c_[np.cos(a),np.sin(a)];rt=np.c_[-np.sin(a),np.cos(a)];Pj=np.concatenate([J.reshape(T,-1,3),(J[:,:,:2].mean(2)+[0,0,.42]),hip+(J[:,:,:2].mean(2)-hip)*1.0],1);Pt=np.concatenate([Pj,g+(tip-g)*.8],1);x=np.einsum('tpk,tk->tp',Pt[...,:2],rt)
    from scipy.ndimage import maximum_filter1d as mx1,minimum_filter1d as mn1
    lo=gf(mn1(x.min(1),45),22,mode='nearest');hi=gf(mx1(x.max(1),45),22,mode='nearest');xc=(lo+hi)/2;hw=(hi-lo)/2+.18;mid2=np.einsum('tpk,tk->tp',hip[...,:2],dv).mean(1);mid2=gf(mid2,30,mode='nearest');mid=rt*xc[:,None]+dv*mid2[:,None];d=np.maximum(hw/np.tan(np.radians(23.)),3.05);d=gf(d+.25,18,mode='nearest')
    cam=np.c_[np.c_[mid+dv*d[:,None],np.full(T,1.35)]*KW,np.c_[mid,np.full(T,1.04)]*KW,np.full(T,46.)]
    beats=json.load(open(f'/tmp/vp/{S}.json'))['beats'];hd={b['t1']//2:(2 if b['press'] else 1) for b in beats if b['kind'] in 'sk'};idx=np.arange(0,T,2);main=np.concatenate([[i*2]*(1+hd.get(i,0)) for i in range(len(idx))]);sg=[float(q) for q in sys.argv[10:]];ex=[np.arange(int(p*60),int(q*60)) for p,q in zip(sg[::2],sg[1::2])];fr_=np.concatenate([main]+ex)
    p_=f'/tmp/fg/m/{S}.bin';scene(p_,ma,mb,cam[fr_],bl(X,ca)[fr_],bl(Y,cb)[fr_],X[0][fr_],Y[0][fr_]);F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';vf=f"drawtext=text='{A}  |  {B}':x=36:y=h-54:fontsize=26:fontcolor=white@0.85"
    if ex:vf+=f",drawtext=text='half speed':x=w-tw-36:y=h-54:fontsize=26:fontcolor=white@0.85:enable='gte(t,{len(main)/30:.2f})'"
    p=subprocess.Popen(['/tmp/fg/mesh',p_,'1280','720'],stdout=subprocess.PIPE);subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','30','-i','-','-vf',vf,'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',OUT],stdin=p.stdout,check=True);os.remove(p_);print(OUT,len(fr_)/30,'s')
