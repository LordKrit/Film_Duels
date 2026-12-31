# capview.py OUT name step ...: film left, captured phrase on the model right
import sys;from mfilm import *;import pickle,caplib as CL_
L=pickle.load(open('/tmp/vs/caplib.pkl','rb'))
def z_of(q,sd):
    n=len(q['g']);ex=np.array([sd,0,0.]);ey=np.array([0,sd,0.]);ez=np.array([0,0,1.]);E=np.stack([ex,ey,ez]);y=np.radians(q['yaw']);ln=np.radians(q['lean']);W=lambda v:v@E
    P=np.tile([0,0,.955],(n,1));up=W(np.c_[np.sin(ln),0*ln,np.cos(ln)])
    def fr(y,up):f=W(np.c_[np.cos(y),np.sin(y),0*y]);l=np.cross(np.tile(ez,(n,1)),f);l=nz(l-(l*up).sum(1,keepdims=True)*up);return np.stack([l,np.cross(up,l),up],-1)
    Rc=fr(y,up);Rp=fr(y*.55,nz(up+ez));sm=P+(Rp[:,:,2]*.42+Rc[:,:,2]*.58)*.518;g=sm+W(q['g']);u=W(q['u']);J=np.zeros((n,2,14,3));J[:,0,0]=sm+Rc[:,:,0]*.16;J[:,0,1]=sm-Rc[:,:,0]*.16;J[:,0,5]=g-u*.075;J[:,0,6]=P+Rp[:,:,0]*.0985;J[:,0,7]=P-Rp[:,:,0]*.0985;f=-Rc[:,:,1];l=Rc[:,:,0]
    J[:,0,4]=J[:,0,0]-ez*.46+l*.12+f*.06 if q['two']<.5 else g-u*.17;J[:,0,3]=(J[:,0,1]+J[:,0,5])/2-[0,0,.1];J[:,0,2]=(J[:,0,0]+J[:,0,4])/2-[0,0,.1]
    for k,(a,b_) in enumerate(((-.15,.115),(.17,-.095))):
        t=W(np.array([a,b_,0.]))+[0,0,.1737];J[:,0,10+k]=t;J[:,0,8+k]=(P+t)/2+W(np.array([.1,0,0]));J[:,0,12+k]=t+W(np.array([.15,.05 if k==0 else -.02,-.06]))
    J[:,1]=J[:,0]+[sd*60,0,0];d2=lambda x:np.stack([x,x],1);return dict(J=J,g=d2(g),u=d2(u),sm=d2(sm),Rp=d2(Rp),Rc=d2(Rc),two=np.full((n,2),float(q['two'])))
def rows(name,st,tw=440,fps=30.):
    q=L[name];d=CL_.N.get(name);
    if d is None:from shotkeys import S;d=dict(clip=S[name]['clip'],side=S[name]['side'])
    z=z_of(q,d['side']);X=retarget(model('vader_kenobi')[0],z,0,chin=.10,fps=fps);n=len(q['g']);idx=list(range(0,n,st));KW=36.5;c=np.array([d['side']*.25*KW,-3.1*KW,1.38*KW,d['side']*.25*KW,0,1.30*KW,40.]);cs=np.tile(c,(len(idx),1));scene('/tmp/fg/m/cv.bin','vader_kenobi','vader_kenobi',cs,bl(X,'red')[idx],bl(X,'red')[idx]*0+[999,999,0,0,0,1,0,0,0],X[0][idx],X[0][idx]+np.array([[0,0,0,9e3]]+[[0]*4]*3))
    r=subprocess.run(['/tmp/fg/mesh_s','/tmp/fg/m/cv.bin','440','400'],stdout=subprocess.PIPE).stdout;I=np.frombuffer(r,'u1').reshape(len(idx),400,440,3)[...,::-1];cap=cv2.VideoCapture(f'/home/claude/v/c/{d["clip"]}.mp4');O=[]
    for j,i in enumerate(idx):
        f=int(round(q['t'][i]));cap.set(1,f);im=cap.read()[1]
        if 'T' in d:s,x0,y0=d['T'];m=np.array(d['M'][min(d['M'],key=lambda k:abs(k-f))]);tr=d['tr'] if not isinstance(d['tr'],dict) else np.mean(list(d['tr'].values()));w=tr*4.0;cx,cy=x0+(m[0]+d['side']*tr*.5)*s,y0+(m[1]+tr*.45)*s;hw,hh=w*s/2,w*s/2*400/440;M_=np.float32([[440/(2*hw),0,220-cx*440/(2*hw)],[0,440/(2*hw),200-cy*440/(2*hw)]]);a=cv2.warpAffine(im,M_,(440,400),flags=cv2.INTER_AREA)
        else:a=np.zeros((400,440,3),'u1')
        a=cv2.convertScaleAbs(a,alpha=1.3,beta=10);t=np.vstack([a,I[j]]);cv2.putText(t,f'{name} {f}',(6,20),0,.55,(0,255,255),1,cv2.LINE_AA);O.append(t)
    return O
if __name__=='__main__':
    a=sys.argv[2:];R=[]
    for n,s in zip(a[::2],a[1::2]):
        o=rows(n,int(s))[:10]
        while len(o)<10:o.append(o[0]*0)
        R.append(np.hstack(o))
    cv2.imwrite(sys.argv[1],cv2.resize(np.vstack(R),None,fx=.55,fy=.55,interpolation=cv2.INTER_AREA),[1,88])
