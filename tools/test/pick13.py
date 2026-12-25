import sys;src=open('/tmp/simt/pick12.py').read()
exec(src.split('L=int')[0]);L=14000
for f in sys.argv[1:]:
    ev=[];F=[];B=999999;E=[]
    for l in open('/tmp/simt/%s.log'%f,errors='replace'):
        w=l.split()
        if not w:continue
        if w[0]=='A':
            fr=float(w[3]);b=[s for s in st if s<=fr<s+N]
            for a,z,n in H:
                if b and a-1<=fr-b[0]<z and (not ev or ev[-1][1]!=n or int(w[2])-ev[-1][0]>1500):ev.append((int(w[2]),n))
        elif w[0]=='B':B=min(B,int(w[1]))
        elif w[0]=='F':F.append(int(w[1]))
        elif w[0] in'SE' and len(w[0])==1:E.append(int(w[1]))
    r=[]
    for t in range(2000,int(min(B,150000))-L+4500,250):
        if any(t<e<t+L for e in E):continue
        k=[n for q,n in ev if t+300<q<t+L-1500];r.append((2*len(set(k))+(4 if 'lm' in k else 0)+.1*sum(t<q<t+L for q in F),t,k))
    r.sort(reverse=True);print(f,'B',B,r[:2])
