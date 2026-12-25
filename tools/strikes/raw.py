import numpy as np,sys,json
for n in sys.argv[1:]:
    z=np.load(f'/tmp/vp/{n}_fit.npz');T=len(z['g']);a=np.concatenate([z['J'].reshape(T,2,-1),z['g'],z['u'],z['sm'],z['Rc'][...,2],-z['Rc'][...,1]],2).astype('<f4');a.tofile(f'raw/{n}.raw')
    m=json.load(open(f'/tmp/vp/{n}.json'));open(f'raw/{n}.txt','w').write(''.join('%s %s %d %d %d\n'%(b['kind'],b['line'] or '-',b['att'],b['t0'],b['t1']) for b in m['beats']))
