import sys,rs,collections,numpy as np
for md in sys.argv[1:]:
    c=collections.Counter();iv=[];n=[];T=0;first=[];hot=[]
    import glob
    for p in glob.glob(f'log{md}_2??.txt'):
        last=None;st=0;t0=0
        for e in rs.ev(p):
            if e[1]=='S':t0=e[0];c['duel']+=1;last=None;st=0
            elif e[1]=='E':n.append(st);T+=e[0]-t0
            elif e[1]=='A':
                r=e[3]
                if r and r[4]:
                    c[r[0]]+=1
                    if r[0]=='strike':
                        if r[2]!='G' and last:iv.append(e[0]-last);(first if st<4 else hot).append(e[0]-last)
                        last=e[0];st+=1
                    else:last=None
            else:c[e[1]]+=1
    print(md,dict(c),'strikes per duel',round(np.mean(n),1),'duel s',round(T/1000/max(1,c['duel']),1),'ms between touches in a burst p10/50/90',np.percentile(iv,[10,50,90]).round(),'first strikes',round(np.median(first)),'later',round(np.median(hot)))
