import re,sys
CF=open('/tmp/duel/out/models/players/_humanoid/animation.cfg',encoding='latin1').read();st=sorted(int(m.group(2)) for m in re.finditer(r'(?m)^(BOTH_(?:STRIKES|MAKASHI|DJEMSO|SORESU|MAULSTAFF|MAULBROKEN)_(?:ONE|TWO))\s+(\d+)',CF));N=15569
ids='lk lp lo ls lb lm lh gk gs gp js jh tnl tnr jtl jtr bol bor fl'.split();H=[];ST=[]
for l in open('/tmp/duel/out/ext_data/filmduel/strikes.fdl'):
    w=l.split()
    if w[0]=='hard':H.append((int(w[5]),int(w[7]),ids[int(w[1])]))
    if w[0]=='stance':ST.append((int(w[5]),int(w[7])))
L=int(sys.argv[1])*1000
for f in sys.argv[2:]:
    ev=[];F=[];E=[]
    for l in open('/tmp/simt/%s.log'%f,errors='replace'):
        w=l.split()
        if not w:continue
        if w[0]=='A':
            fr=float(w[3]);b=[s for s in st if s<=fr<s+N]
            if b:
                x=fr-b[0]
                for a,z,n in H:
                    if a-1<=x<z:ev.append((int(w[2]),n))
                for a,z in ST:
                    if a-1<=x<z:ev.append((int(w[2]),'stance'))
        elif w[0]=='F':F.append(int(w[1]))
        elif w[0] in('S','E','B'):E.append((int(w[1]),w[0]))
    u=[]
    for t,n in ev:
        if not u or (t,n)!=u[-1] and not(u[-1][1]==n and t-u[-1][0]<60):u.append((t,n))
    r=[]
    for t in range(2000,145000-L,250):
        k=[n for q,n in u if t+300<q<t+L-1800];g=[q for q in F if t<q<t+L];gap=max(y-x for x,y in zip([t]+g,g+[t+L]))
        if any(t<q<t+L and c in'SE' for q,c in E):continue
        r.append((len(set(k))*2+len(k)*.5+len(g)*.12-gap/700+3*any(t+2500<q<t+L-2500 and c=='B' for q,c in E)+(2 if 'fl' in k else 0),t,len(g),k))
    r.sort(reverse=True);print(f,[x for x in r[:1]],len([1 for t,n in u if n=='fl']),'floor')
