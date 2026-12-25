import sys,re
b=[]
for dk in('form7_a','form7_b'):
    cf=open('/tmp/duel/out/models/players/_humanoid/animation.cfg',encoding='latin1').read();o={r:int(re.search(r'BOTH_FORM7%s_%s\s+(\d+)'%(dk[-1].upper(),r),cf).group(1)) for r in('ONE','TWO')}
    for l in open(f'/tmp/duel/out/ext_data/filmduel/{dk}.fdl'):
        w=l.split()
        if w and w[0]=='beat':b.append((dk[-1],w[1],int(w[2]),int(w[3]),int(w[4]),w[6],o))
def name(fr):
    for dk,n,at,s,t,k,o in b:
        for r in(0,1):
            f=fr-o[('ONE','TWO')[r]]
            if s<=f<t:return f'{dk}:{n}({"strikes" if r==at else "answers"})+{f-s:.0f}'
    return '?'
if __name__=='__main__':
    n=0
    for l in open(sys.argv[1]):
        w=l.split()
        if w[0]=='P':continue
        t=int(w[2] if w[0]=='A' else w[1]) if w[0]!='#' else 0
        print({'A':lambda:f'{t} man {w[1]} clip {name(float(w[3]))} speed {w[4]} blend {w[5]}','F':lambda:f'{t}    effect {w[2]}','S':lambda:f'{t} --- exchange','E':lambda:f'{t} --- apart','D':lambda:f'{t}    DAMAGE to {w[2]}: {w[3]}','K':lambda:f'{t} *** {w[2]} dead','G':lambda:f'{t} man {w[2]} staggers','#':lambda:l.strip()}[w[0]]());n+=1
        if n>int(sys.argv[2]):break
