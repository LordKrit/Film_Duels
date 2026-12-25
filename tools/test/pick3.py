import glob,rs,numpy as np
out=[];seen=set()
for p in sorted(glob.glob('log2_3??.txt')):
    P={int(l.split()[1]):l.split() for l in open(p) if l[0]=='P'};ts=np.array(sorted(P));xy=np.array([[(float(P[t][3])+float(P[t][9]))/2,(float(P[t][4])+float(P[t][10]))/2] for t in ts]);cur=None
    for e in rs.ev(p):
        if e[1]=='S':cur=dict(t=e[0],s=[])
        if cur is None:continue
        if e[1]=='A':
            r=e[3]
            if r and r[4]:cur['s'].append(('MP'[e[2]]+r[1]+{'press':'>','riposte':'^'}.get(r[7][0],'')) if r[0]=='strike' else {'land':'!','out':'.','dodge':'<back>','lock':'<LOCK>','circle':'o','exit':'~exit','knee':'<KNEE>','retreat':'<<<','hold':'wait','recover':'up','tumble':'~twirl'}.get(r[0]) or ('<%s>'%'duck lean slip leap spin'.split()[r[3]] if r[0]=='evade' else '<%s %s>'%('PUSH KICK HILT'.split()['8457'.index(r[1])],'MP'[r[3]] ) if r[0]=='shove' else '<BREAK>'))
        elif e[1] in 'DKX':cur['s'].append({'D':'*%s'%'MP'[int(e[2][0])],'K':'DEAD','X':'DISARMED'}[e[1]])
        if e[1]=='E':
            s=cur['s'];x=' '.join(s);n=sum(a[0] in'MP' for a in s);sec=(e[0]-cur['t'])/1000;m=(ts>=cur['t'])&(ts<=e[0]);q=xy[m];tr=np.linalg.norm(q-q[0],axis=1).max()/36.5
            sc=sum(5 for k in('<duck>','<lean>','<spin>','<slip>','<leap>') if k in x)+7*('<LOCK>' in x)+9*('<KICK' in x and '~twirl' in x)+5*('<KNEE>' in x)+4*('<<<' in x)+3*('wait' in x)+4*x.count('^')+n*.3+min(tr,5)*2-abs(sec-19)*1.0-(8 if 'DEAD' in x or 'DISARMED' in x else 0)-2*abs(x.count('*')-3)
            if x not in seen:seen.add(x);out.append((round(sc,1),p,cur['t'],sec,n,round(tr,1),x))
            cur=None
out.sort(reverse=True)
for o in out[:10]:print(*o)
