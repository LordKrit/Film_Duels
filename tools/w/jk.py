"""GLA / GLM reading, skinning, quick shaded pictures (numpy + a small C rasteriser)"""
import struct,numpy as np,ctypes,subprocess,os,zipfile,cv2
HERE=os.path.dirname(os.path.abspath(__file__))
class GLA:
    def __init__(s,data):
        s.d=d=data if isinstance(data,(bytes,bytearray)) else open(data,'rb').read()
        s.scale,s.n,s.of,s.nb,s.op,s.os,s.oe=struct.unpack_from('<fiiiiii',d,72)
        s.name=[];s.par=[];B=[]
        for i in range(s.nb):
            o=100+struct.unpack_from('<i',d,100+4*i)[0];s.name.append(d[o:o+64].split(b'\0')[0].decode());s.par.append(struct.unpack_from('<i',d,o+68)[0]);B.append(np.frombuffer(d,'<f4',12,o+72).reshape(3,4))
        s.base=np.tile(np.eye(4),(s.nb,1,1));s.base[:,:3]=np.array(B);s.low={n.lower():i for i,n in enumerate(s.name)}
        s.ord=[]
        while len(s.ord)<s.nb:
            for b in range(s.nb):
                if b not in s.ord and (s.par[b]<0 or s.par[b] in s.ord):s.ord.append(b)
        s.pool=np.frombuffer(d,'V14',(s.oe-s.op)//14,s.op)
    def raw(s,f):
        a=np.frombuffer(s.d,'u1',s.nb*3,s.of+f*s.nb*3).reshape(-1,3).astype(int);return s.pool[a[:,0]|a[:,1]<<8|a[:,2]<<16]
    def loc(s,f):return unc(s.raw(f))
    def glob(s,L):
        L=np.asarray(L);M=np.zeros_like(L)
        for b in s.ord:
            if b<L.shape[-3]:M[...,b,:,:]=L[...,b,:,:] if s.par[b]<0 else M[...,s.par[b],:,:]@L[...,b,:,:]
        return M
    def pose(s,f):return s.glob(s.loc(f))
def unc(r):
    v=np.frombuffer(np.ascontiguousarray(r).tobytes(),'<u2').reshape(-1,7).astype(float);q=v[:,:4]/16383-2;t=v[:,4:]/64-512;w,x,y,z=q.T;M=np.zeros((len(v),4,4));M[:,3,3]=1
    M[:,0,0]=1-2*(y*y+z*z);M[:,0,1]=2*(x*y-w*z);M[:,0,2]=2*(x*z+w*y);M[:,1,0]=2*(x*y+w*z);M[:,1,1]=1-2*(x*x+z*z);M[:,1,2]=2*(y*z-w*x);M[:,2,0]=2*(x*z-w*y);M[:,2,1]=2*(y*z+w*x);M[:,2,2]=1-2*(x*x+y*y);M[:,:3,3]=t;return M
def cfg(path):
    r={}
    for l in open(path,encoding='latin1') if not isinstance(path,bytes) else path.decode('latin1').splitlines():
        t=l.split('//')[0].split()
        if len(t)>=5 and t[1].lstrip('-').isdigit():r[t[0]]=(int(t[1]),int(t[2]),int(t[3]),float(t[4]))
    return r
class GLM:
    def __init__(s,d,off=(),lod=0):
        s.anim=d[72:136].split(b'\0')[0].decode();ai,nb,nl,ol,ns,oh,oe=struct.unpack_from('<iiiiiii',d,136);s.S=[]
        H=[];
        for i in range(ns):
            o=164+struct.unpack_from('<i',d,164+4*i)[0];H.append((d[o:o+64].split(b'\0')[0].decode().lower(),struct.unpack_from('<I',d,o+64)[0],d[o+68:o+132].split(b'\0')[0].decode()))
        o=ol
        for _ in range(lod):o+=struct.unpack_from('<i',d,o)[0]
        V=[];T=[];BI=[];W=[];C=[];nv=0;s.uv=[];s.surf=[]
        for i in range(ns):
            p=o+4+struct.unpack_from('<i',d,o+4+4*i)[0];_,ix,_,n,ov,nt,ot,nr,orf,_=struct.unpack_from('<10i',d,p);nm,fl,sh=H[ix]
            if not n or nm.startswith('*') or fl&1 or fl&2 or '_cap_' in nm or any(k in nm for k in off):continue
            a=np.frombuffer(d,np.dtype([('n','<f4',3),('p','<f4',3),('u','<u4'),('w','u1',4)]),n,p+ov);t=np.frombuffer(d,'<i4',nt*3,p+ot).reshape(-1,3);rf=np.frombuffer(d,'<i4',nr,p+orf);uv=np.frombuffer(d,'<f4',n*2,p+ov+32*n).reshape(-1,2)
            k=(a['u']>>30)+1;b=np.stack([rf[np.minimum((a['u']>>(5*j))&31,nr-1)] for j in range(4)],1);w=np.stack([(a['w'][:,j].astype(int)|(((a['u']>>(20+2*j))&3)<<8).astype(int))/1023 for j in range(4)],1)
            for j in range(4):
                w[j>=k,j]=0
            l=k-1;r=np.arange(n);w[r,l]=0;w[r,l]=1-w.sum(1)
            V.append(np.c_[a['p'],np.ones(n)]);BI.append(b);W.append(w);T.append(t+nv);C.append(np.full(nt,len(s.surf)));s.surf.append((nm,sh));s.uv.append(uv);nv+=n
        s.V=np.vstack(V);s.B=np.vstack(BI);s.W=np.vstack(W);s.T=np.vstack(T);s.C=np.concatenate(C);s.UV=np.vstack(s.uv)
    def skin(s,M):return np.einsum('vk,vkij,vj->vi',s.W,M[s.B],s.V)[:,:3]
C_=r'''
#include <math.h>
void ras(const float*p,const int*t,int nt,const float*c,unsigned char*o,float*z,int W,int H){
 for(int i=0;i<nt;i++){const int*q=t+i*3;const float*a=p+q[0]*3,*b=p+q[1]*3,*e=p+q[2]*3;if(a[2]<4||b[2]<4||e[2]<4)continue;float d=(b[0]-a[0])*(e[1]-a[1])-(e[0]-a[0])*(b[1]-a[1]);if(fabsf(d)<1e-6)continue;
 int x0=fmaxf(0,floorf(fminf(a[0],fminf(b[0],e[0])))),x1=fminf(W-1,ceilf(fmaxf(a[0],fmaxf(b[0],e[0])))),y0=fmaxf(0,floorf(fminf(a[1],fminf(b[1],e[1])))),y1=fminf(H-1,ceilf(fmaxf(a[1],fmaxf(b[1],e[1]))));
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float v=((x-a[0])*(e[1]-a[1])-(e[0]-a[0])*(y-a[1]))/d,w=((b[0]-a[0])*(y-a[1])-(x-a[0])*(b[1]-a[1]))/d,u=1-v-w;if(u<0||v<0||w<0)continue;float Z=1/(u/a[2]+v/b[2]+w/e[2]);if(Z>=z[y*W+x])continue;z[y*W+x]=Z;
 for(int k=0;k<3;k++)o[(y*W+x)*3+k]=fminf(255,fmaxf(0,u*c[q[0]*3+k]+v*c[q[1]*3+k]+w*c[q[2]*3+k]));}}}
'''
so=HERE+'/ras.so'
if not os.path.exists(so):
    open(HERE+'/ras.c','w').write(C_);subprocess.check_call(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC',HERE+'/ras.c','-o',so,'-lm'])
_l=ctypes.CDLL(so);_f=np.ctypeslib.ndpointer('f4',flags='C');_i=np.ctypeslib.ndpointer('i4',flags='C');_u=np.ctypeslib.ndpointer('u1',flags='C');_l.ras.argtypes=[_f,_i,ctypes.c_int,_f,_u,_f,ctypes.c_int,ctypes.c_int]
class Cam:
    def __init__(s,eye,at,fov=40,w=640,h=480,up=(0,0,1)):
        f=np.array(at,float)-eye;f/=np.linalg.norm(f);r=np.cross(f,up);r/=np.linalg.norm(r);s.R=np.stack([r,-np.cross(r,f),f]);s.e=np.array(eye,float);s.k=w/2/np.tan(np.radians(fov)/2);s.w,s.h=w,h
    def p(s,P):
        q=(np.asarray(P)-s.e)@s.R.T;z=np.where(np.abs(q[...,2])<1e-3,1e-3,q[...,2]);return np.stack([q[...,0]/z*s.k+s.w/2,q[...,1]/z*s.k+s.h/2,q[...,2]],-1)
    def img(s,bg=(58,52,48)):return np.tile(np.array(bg,'u1'),(s.h,s.w,1)).copy(),np.full((s.h,s.w),1e9,'f4')
    def mesh(s,I,P,T,col):
        im,z=I;n=np.zeros_like(P);t=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])
        for k in range(3):np.add.at(n,T[:,k],t)
        n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);v=s.e-P;v/=np.linalg.norm(v,axis=1,keepdims=True)
        n*=np.where((n*v).sum(1).mean()<0,-1,1);l=np.array([.35,-.5,.8]);l/=np.linalg.norm(l);d=np.abs(np.clip(n@l,-.35,1))*.75+.3+.25*np.clip((n*v).sum(1),0,1)**3
        c=(np.broadcast_to(np.asarray(col,'f4'),P.shape)*d[:,None]).astype('f4');q=s.p(P).astype('f4');_l.ras(np.ascontiguousarray(q),np.ascontiguousarray(T.astype('i4')),len(T),np.ascontiguousarray(c),im,z,s.w,s.h)
    def floor(s,I,z0=0.,step=32,ext=320,c=(0,0)):
        im,_=I
        for k in np.arange(-ext,ext+1,step):
            for a,b in (((c[0]+k,c[1]-ext,z0),(c[0]+k,c[1]+ext,z0)),((c[0]-ext,c[1]+k,z0),(c[0]+ext,c[1]+k,z0))):
                t=np.linspace(0,1,60)[:,None];q=s.p(np.array(a)+(np.array(b)-a)*t);q=q[q[:,2]>8]
                if len(q)>1:cv2.polylines(im,[q[:,:2].astype(np.int32)],False,(84,78,72),1,cv2.LINE_AA)
    def blade(s,I,a,b,rgb,r=1.1,hilt=None):
        im,z=I;t=np.linspace(0,1,40)[:,None];q=s.p(np.asarray(a)+(np.asarray(b)-a)*t);
        for lay,(w,c,al) in enumerate(((3.2,rgb,.35),(1.9,rgb,.6),(1.,(255,255,255),1.))):
            o=im.copy()
            for i in range(39):
                if q[i,2]<6 or q[i+1,2]<6:continue
                x,y=int(q[i,0]),int(q[i,1])
                if 0<=x<s.w and 0<=y<s.h and z[y,x]<q[i,2]-2.5:continue
                cv2.line(o,tuple(int(v) for v in q[i,:2]),tuple(int(v) for v in q[i+1,:2]),tuple(int(v) for v in c[::-1]),max(1,int(2*r*w*s.k/q[i,2])),cv2.LINE_AA)
            im[:]=cv2.addWeighted(o,al,im,1-al,0)
def pk(p,n):
    z=zipfile.ZipFile(p);m={x.lower():x for x in z.namelist()};return z.read(m[n.lower()])
