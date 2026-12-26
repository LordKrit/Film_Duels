import json,subprocess,sys
def run(S,ext,inp):return subprocess.run(['/tmp/fg/c/real',S,ext],input=inp,capture_output=True,text=True,cwd='/tmp/fg/c').stdout.splitlines()
import numpy as np
out={}
for S in('A1','A3'):
    z=np.load(f'/tmp/vp/{S}_fit.npz');tip=z['g']+z['u']*.8;out[S]=run(S,'bin',''.join('%d %d\n'%(c,int(np.linalg.norm(np.diff(tip[c-9:c+1,1],axis=0),axis=1).sum()>np.linalg.norm(np.diff(tip[c-9:c+1,0],axis=0),axis=1).sum())) for c in z['CI']))
for S in sys.argv[1:]:m=json.load(open(f'/tmp/vp/{S}.json'));out[S]=run(S,'out',''.join('%d %d\n'%(b['t1'],b['att']) for b in m['beats'] if b['kind']=='s'))
print(' '*34,' '.join('%-24s'%k for k in out))
for i in range(len(out['A1'])):print(out['A1'][i][:34].ljust(34),' '.join('%-24s'%(out[k][i][34:].strip() if i<len(out[k]) else '') for k in out))
