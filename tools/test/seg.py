import glob
def segs(fn):
    out=[];cur=None;hist=[]
    L=[l.split() for l in open(fn)]
    for w in L:
        if w[0]=='S':cur=dict(t=int(w[1]),ev=[],fn=fn);out.append(cur);cur['ev']+=[('A',)+x for x in hist if x[0]==cur['t']]
        elif w[0]=='A':
            x=(int(w[2]),int(w[1]),float(w[3]),float(w[4]),int(w[5]));hist=[y for y in hist if y[0]==x[0]]+[x]
            if cur and 'e' not in cur:cur['ev'].append(('A',)+x)
        elif cur and 'e' not in cur and w[0] in'DFGK':cur['ev'].append((w[0],int(w[1]),*w[2:]))
        elif w[0]=='E' and cur:cur['e']=int(w[1])
    return [s for s in out if 'e' in s]
if __name__=='__main__':
    n=0;import rd
    for fn in sorted(glob.glob('log[03]_1[1-5].txt')+glob.glob('log1_1[12].txt')):
        for s in segs(fn):
            nm=[]
            for e in s['ev']:
                if e[0]=='A' and e[2]==0:
                    x=rd.name(e[3])
                    if e[4]>.1:nm.append(x.replace('strikes','S').replace('answers','A'))
                if e[0]=='D':nm.append('HIT%s'%e[2])
                if e[0]=='K':nm.append('DEAD')
                if e[0]=='F' and 'block' in e[2]:nm.append('x')
                if e[0]=='G':nm.append('STAG')
            if len(set(nm))>=5 or 'dodged' in str(nm) or 'thrust' in str(nm):n+=1;print(fn[3:-4],s['t'],s['e']-s['t'],' '.join(nm))
