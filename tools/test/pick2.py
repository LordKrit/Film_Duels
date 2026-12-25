import glob,rs
out=[];seen=set()
for p in sorted(glob.glob('log2_2??.txt')):
    cur=None
    for e in rs.ev(p):
        if e[1]=='S':cur=dict(t=e[0],s=[])
        if cur is None:continue
        if e[1]=='A':
            r=e[3]
            if r and r[4]:cur['s'].append(('MP'[e[2]]+r[1]) if r[0]=='strike' else {'land':'!','out':'.','dodge':'<dodge>','lock':'<LOCK>','circle':'o','exit':'~exit'}.get(r[0]) or '<BREAK %s>'%('PM'[e[2]] if r[3] else 'MP'[e[2]]))
        elif e[1] in 'DKX':cur['s'].append({'D':'*%d'%int(e[2][0]),'K':'DEAD','X':'DISARMED'}[e[1]])
        if e[1]=='E':
            s=cur['s'];x=' '.join(s);n=sum(a[0] in'MP' for a in s);sec=(e[0]-cur['t'])/1000;st=[a for a in s if a[0] in'MP'];sw=sum(a[0]!=b[0] for a,b in zip(st,st[1:]))
            sc=(8 if '<LOCK>' in x else 0)+5*min(2,x.count('<dodge>'))+(6 if '<BREAK' in x else 0)+(6 if '~exit' in x else 0)+(3 if ' o ' in x else 0)+n*.3+sw*.3-abs(sec-22)*.7-abs(x.count('*')-2)*2-(6 if 'DEAD' in x or 'DISARMED' in x else 0)
            if x not in seen:seen.add(x);out.append((round(sc,1),p,cur['t'],sec,n,x))
            cur=None
out.sort(reverse=True)
for o in out[:9]:print(*o)
