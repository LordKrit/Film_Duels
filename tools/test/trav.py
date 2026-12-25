import sys,glob,rs,numpy as np,collections
for md in sys.argv[1:]:
    D=[];S=[];mx=[];c=collections.Counter();iv=[];sec=[]
    for p in glob.glob(f'log{md}_3??.txt'):
        cur=None;on=0;last=None
        for l in open(p):
            w=l.split()
            if w[0]=='S':cur=[];t0=int(w[1])
            elif w[0]=='P' and cur is not None:cur.append((float(w[3])+float(w[9]),float(w[4])+float(w[10])))
            elif w[0]=='E' and cur:
                a=np.array(cur)/2;D.append(np.linalg.norm(a[-1]-a[0])/36.5);mx.append(np.linalg.norm(a-a[0],axis=1).max()/36.5);sec.append((int(w[1])-t0)/1000);cur=None
        lt=None
        for e in rs.ev(p):
            if e[1]=='A' and e[3] and e[3][4]:
                r=e[3];k=r[7][0]
                c[k if k!='evade' else 'duck lean slip leap spin'.split()[r[3]]]+=1
                if k in('strike','press') and lt:iv.append(e[0]-lt)
                lt=e[0] if r[0]=='strike' else None
            elif e[1] in 'SKX':c[e[1]]+=1
    print(md,'duels',len(D),'sec %.1f'%np.mean(sec),'moved m: mean %.1f, p90 %.1f, max %.1f'%(np.mean(mx),np.percentile(mx,90),max(mx)),'touch every',np.percentile(iv,[10,50,90]).round(),dict(c))
