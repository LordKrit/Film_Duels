import sys;from drawp import *
import json
n,s=sys.argv[1],int(sys.argv[2]);z=np.load(f'/tmp/vp/{n}_fit.npz');a,b=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>4 else (0,len(z['J']));i=np.arange(a,b,s);m=json.load(open(f'/tmp/vp/{n}.json'));lab=[]
for k in i:
    x=[b_ for b_ in m['beats'] if b_['t0']<k<=b_['t1']] or m['beats'][:1];x=x[0];lab.append(f"{k} {x['kind']}{x['line'] or ''} {'M' if x['att']==0 else 'S'} {k-x['t1']}")
draw({k:z['p_'+k][i] for k in KEYS},lab,sys.argv[3],8,232)
