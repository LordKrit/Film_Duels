import sys;sys.path.insert(0,'/tmp/yp')
from ld import *
import onnx;from onnx import helper as H,numpy_helper as NH,TensorProto as TP
N=[];I=[];c=[0]
def nm():c[0]+=1;return 't%d'%c[0]
def op(t,i,**a):o_=nm();N.append(H.make_node(t,i,[o_],**a));return o_
def k(a):n=nm();I.append(NH.from_array(np.ascontiguousarray(a),n));return n
def conv(m,x):  # nn.Conv2d
    p=m._parameters;i=[x,k(p['weight'].astype('f4'))]
    if p.get('bias') is not None:i.append(k(p['bias'].astype('f4')))
    q=m.__dict__;return op('Conv',i,strides=list(q['stride']),pads=list(q['padding'])*2,group=int(q['groups']),dilations=list(q['dilation']))
def bn(m,x):p,b=m._parameters,m._buffers;return op('BatchNormalization',[x]+[k(a.astype('f4')) for a in(p['weight'],p['bias'],b['running_mean'],b['running_var'])],epsilon=float(m.__dict__['eps']))
def Conv(m,x):
    q=m._modules;x=conv(q['conv'],x);x=bn(q['bn'],x) if 'bn' in q else x;return op('Mul',[x,op('Sigmoid',[x])]) if type(q['act']).__name__=='SiLU' else x
def Bott(m,x):y=Conv(m._modules['cv2'],Conv(m._modules['cv1'],x));return op('Add',[x,y]) if m.__dict__['add'] else y
def split(x):a,b=nm(),nm();N.append(H.make_node('Split',[x],[a,b],axis=1,num_outputs=2));return a,b
def run(m,x):
    t=type(m).__name__;q=m._modules
    if t=='Conv':return Conv(m,x)
    if t=='Conv2d':return conv(m,x)
    if t=='Sequential':
        for z_ in q.values():x=run(z_,x)
        return x
    if t=='Bottleneck':return Bott(m,x)
    if t=='C2f':
        y=list(split(Conv(q['cv1'],x)))
        for b in q['m']._modules.values():y.append(Bott(b,y[-1]))
        return Conv(q['cv2'],op('Concat',y,axis=1))
    if t=='C2':a,b=split(Conv(q['cv1'],x));return Conv(q['cv2'],op('Concat',[run(q['m'],a),b],axis=1))
    if t=='SPPF':
        x=Conv(q['cv1'],x);y=[x]
        for _ in range(3):y.append(op('MaxPool',[y[-1]],kernel_shape=[5,5],strides=[1,1],pads=[2,2,2,2]))
        return Conv(q['cv2'],op('Concat',y,axis=1))
    if t=='Upsample':return op('Resize',[x,'',k(np.array([1,1,2,2],'f4'))],mode='nearest',coordinate_transformation_mode='asymmetric',nearest_mode='floor')
    raise SystemExit(t)
Y=[];x='x';outs=[]
for key,m in seq.items():
    f=m.__dict__['f'];t=type(m).__name__
    if t=='Pose':
        for l,s in enumerate(f):
            for h in('cv2','cv3','cv4'):o_=run(m._modules[h]._modules[str(l)],Y[s]);N.append(H.make_node('Identity',[o_],[f'{h}_{l}']));outs.append(f'{h}_{l}')
        break
    x=op('Concat',[x if s==-1 else Y[s] for s in f],axis=1) if t=='Concat' else run(m,x);Y.append(x)
g=H.make_graph(N,'p',[H.make_tensor_value_info('x',TP.FLOAT,[1,3,None,None])],[H.make_tensor_value_info(o_,TP.FLOAT,None) for o_ in outs],I);m=H.make_model(g,opset_imports=[H.make_opsetid('',18)]);m.ir_version=9;onnx.save(m,'/tmp/yp/p6.onnx');print(len(N))
