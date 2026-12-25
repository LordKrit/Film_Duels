import re
cf=open('/tmp/duel/out/models/players/_humanoid/animation.cfg',encoding='latin1').read();O=[int(re.search(r'BOTH_STRIKES_%s\s+(\d+)'%r,cf).group(1)) for r in('ONE','TWO')]
NF=int(re.search(r'BOTH_STRIKES_ONE\s+\d+\s+(\d+)',cf).group(1));CAN='84573621'  # key index -> line
b=[]
for l in open('/tmp/duel/out/ext_data/filmduel/strikes.fdl'):
    w=l.split()
    if w[0] in('strike','land','out','dodge','break','lock','circle','exit','evade','riposte','press','knee','retreat','hold','shove','recover','tumble','parry','answer','stepl','stepr','sidel','sider','strafe'):b.append((w[0],)+tuple(map(int,w[1:])))
def what(fr):
    for q in(0,1):
        f=fr-O[q]
        if 0<=f<NF:
            for k,l,a,s,p,t0,t1,t2 in b:
                if k in('riposte','press','answer') or k[:4] in('step','side'):
                    if t0<=f<t1:return 'strike',CAN[l],CAN[a] if (k=='press' or k[:4] in('step','side')) and a>=0 else 'G',s,q==p,f-t0,q,(k,t1-t0)
                    continue
                if k=='break' and not(t0<=f<t2):continue
                if k=='strike' and t0<=f<t1 or k=='out' and t0<=f<t2 or k not in('strike','out') and t0<=f<t2:return k,CAN[l],CAN[a] if k=='strike' and a>=0 else 'G',s,q==p,f-t0,q,(k,t1-t0)
    return None
def ev(p):
    o=[];lk={}
    for l in open(p):
        w=l.split()
        if w[0] in'P#C':continue
        if w[0]=='A':
            r=what(float(w[3]))
            if r and r[0]=='lock' and lk.get(w[1])==1:continue
            lk[w[1]]=1 if r and r[0]=='lock' else 0
            o.append((int(w[2]),'A',int(w[1]),r,float(w[4])))
        else:o.append((int(w[1]),w[0],w[2:]))
    return o
if __name__=='__main__':
    import sys,collections
    for p in sys.argv[1:]:
        s='';n=[];c=0;st=collections.Counter();tm=[]
        for e in ev(p):
            if e[1]=='A':
                r=e[3]
                if r and r[4]:
                    if r[0]=='strike':s+=' %s%s%s'%('MP'[e[2]],r[1],{'press':'>','riposte':'^','answer':'^','stepl':'L','stepr':'R','sidel':'(l)','sider':'(r)'}.get(r[7][0],''));c+=1;st[r[1]]+=1;tm.append(e[0])
                    elif r[0]=='land':s+='!'
                    elif r[0]!='out':s+=(' <%s>'%('duck lean slip leap spin'.split()[r[3]]) if r[0]=='evade' else ' <%s>'%('PUSH KICK HILT'.split()[int('8457'.index(r[1]))]) if r[0]=='shove' else dict(dodge=' <back>',lock=' <LOCK>',circle=' o',exit=' ~exit',knee=' <KNEE>',retreat=' <<<',hold=' wait',recover=' up',tumble=' ~twirl',strafe=' <-' if r[1]=='8' else ' ->',parry=' (hang)' if r[3]==0 else ' (back)').get(r[0])) if r[0]!='break' else ' <BREAK %s>'%('PM'[e[2]] if r[3] else 'MP'[e[2]])
                    else:s+=' .';n.append(c);c=0
            elif e[1]=='S':s+='\n[';
            elif e[1]=='E':s+=']'
            elif e[1]=='D':s+='*'
            elif e[1]=='X':s+=' DISARMED'
            elif e[1]=='K':s+=' DEAD'
        print(p,dict(st),'\n',s)
