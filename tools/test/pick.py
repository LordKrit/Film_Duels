import glob,rs,collections
out=[]
for p in glob.glob('log2_1??.txt'):
    cur=None;pos={}
    P={int(l.split()[1]):l.split() for l in open(p) if l[0]=='P'}
    for e in rs.ev(p):
        if e[1]=='S':cur=dict(t=e[0],s=[],p=p)
        if cur is None:continue
        if e[1]=='A':
            r=e[3]
            if r and r[4]:cur['s'].append(('MP'[e[2]],r[1]) if r[0]=='strike' else '!' if r[0]=='land' else '.')
        if e[1]=='D':cur['s'].append('*')
        if e[1]=='G':cur['s'].append('~')
        if e[1]=='K':cur['s'].append('K')
        if e[1]=='E':
            s=cur['s'];st=[x for x in s if type(x) is tuple];n=len(st);sec=(e[0]-cur['t'])/1000
            if n>=20 and 13<sec<34:
                sw=sum(a[0]!=b[0] for a,b in zip(st,st[1:]));w=[a for a,b in zip(st,s[1:])];div=len(set(st));last=st[-1][0];hits=s.count('*');q=[tuple(map(float,(w[3],w[4],w[9],w[10]))) for t,w in P.items() if cur['t']<=t<=e[0]];xs=[(a+c)/2 for a,b,c,d in q];ys=[(b+d)/2 for a,b,c,d in q];sp=max(max(xs)-min(xs),max(ys)-min(ys))
                sc=sw+div*.8-abs(sec-23)*.6-abs(hits-3)*1.5+(8 if last=='M' and s[-1] in('*','K') else 0)-s.count('.')*1.2+(3 if 'K' in s else 0)
                out.append((sc,p,cur['t'],sec,n,sw,div,hits,round(sp),' '.join(x if type(x) is str else x[0]+x[1] for x in s)))
            cur=None
out.sort(reverse=True);seen=set()
for o in out:
    if o[-1] in seen:continue
    seen.add(o[-1]);print(*o)
    if len(seen)>12:break
