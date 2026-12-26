import zipfile,pickle,sys,numpy as np,types
class Stub:
    def __init__(s,*a,**k):s._a=a
    def __setstate__(s,st):
        if isinstance(st,dict):s.__dict__.update(st)
        else:s._st=st
    def __call__(s,*a,**k):return s
z=zipfile.ZipFile('/tmp/yp/dl/p6.pt');pre=[n for n in z.namelist() if n.endswith('data.pkl')][0][:-8]
DT={'FloatStorage':'<f4','HalfStorage':'<f2','LongStorage':'<i8','IntStorage':'<i4','DoubleStorage':'<f8'}
class T(np.ndarray):pass
def rebuild(st,off,size,stride,*a):
    d=np.frombuffer(z.read(pre+'data/'+st[2]),DT[st[1]]);size=tuple(size)
    if not size:return d[off:off+1].reshape(()).copy()
    return np.lib.stride_tricks.as_strided(d[off:],size,[s*d.itemsize for s in stride]).copy()
CL={}
class U(pickle.Unpickler):
    def find_class(s,m,n):
        if n=='_rebuild_tensor_v2':return rebuild
        if n=='_rebuild_parameter':return lambda d,*a:d
        if n=='OrderedDict':import collections;return collections.OrderedDict
        if n.endswith('Storage'):return n
        if m in('builtins','__builtin__') and n in('set','slice','dict','list','tuple','int','float','bool','str'):return getattr(__import__('builtins'),n)
        return CL.setdefault(m+'.'+n,type(n,(Stub,),{}))
    def persistent_load(s,p):return ('st',p[1] if isinstance(p[1],str) else p[1].__name__,p[2])
o=U(z.open(pre+'data.pkl')).load()
M=o.get('ema') or o['model'];M=M or o['model']
seq=M._modules['model']._modules
