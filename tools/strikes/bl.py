import sys;sys.path.insert(0,'/tmp/duel/w');SETS_=sys.argv[1:];sys.argv=sys.argv[:1]
import numpy as np,json
from build import *
for T in SETS_:
    z=np.load(f'/tmp/vp/{T}_fit.npz');X=np.fromfile(f'/tmp/fg/c/{T}.out','<f4').reshape(2,-1,53,4,4).astype(float)
    for w in(0,1):
        b=bdr(X[w]);b/=np.linalg.norm(b,axis=1,keepdims=True);a=np.degrees(np.arccos(np.clip((b*z['u'][:,w]).sum(1),-1,1)));print('>',T,w,'blade off the solver: median %.1f, 95%% %.1f, over 20 degrees in %d frames'%(np.median(a),np.percentile(a,95),(a>20).sum()))
    g=[]
    for c in json.load(open(f'/tmp/vp/{T}.json'))['contact']:
        t=c[0];p,u=[bpt(X[w][t:t+1])[0] for w in(0,1)],[bdr(X[w][t:t+1])[0] for w in(0,1)];s=np.linspace(0,38,200)[:,None];A=p[0]+s*u[0];C=p[1]+s*u[1];g.append(np.linalg.norm(A[:,None]-C[None],axis=2).min()/.365)
    print('>',T,'blades at the touch: gap median %.1f cm, 95%% %.1f, most %.1f'%(np.median(g),np.percentile(g,95),max(g)))
