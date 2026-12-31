import sys;from setshow import *
T=[l.split() for l in __import__('base').table()];BAD={}
kind={}
for a in T:
    if len(a)>=8 and a[0] not in('p','contact','event','twin','duel','//'):
        kind.setdefault(int(a[6]),a[0]+a[1])
con={int(a[1]):np.array([float(x) for x in a[3:6]]) for a in T if a[0]=='contact'}
def seg(p,u,q,v,L=(2,38)):
    s=np.linspace(*L,73);A=p+u*s[:,None];B_=q+v*s[:,None];return np.linalg.norm(A[:,None]-B_[None],axis=2).min()
for m in('vader_kenobi','agen_kolar'):
    for w in(0,1):
        a=V(w,m);r={}
        for form in('SORESU','DJEMSO'):
            b=O(1-w,form);d=np.array([seg(a[1][f],a[2][f],b[1][f],b[2][f]) for f in sorted(con)]);fr=np.array(sorted(con));print(m,'role',w,'vs',form,'blade gap at touch, units 50/90/95/99/max',np.percentile(d,[50,90,95,99,100]).round(2),'wide:',[(int(f),kind.get(int(f),'?')) for f in fr[d>4]][:14])
print('---')
for f,w in((8052,0),(8199,0),(5190,1),(5890,1),(10773,1)):
    v=np.load(f'/tmp/vs/v{w}.npz');a=V(w);b=O(1-w);print(f,w,'gap',seg(a[1][f],a[2][f],b[1][f],b[2][f]).round(1),'contact to vader blade',seg(con[f]*[DS,DS,1]+[0,0,27.53],a[2][f]*0+[0,0,1e-6],a[1][f],a[2][f],(0,.1)) .round(1),'to other',seg(con[f]*[DS,DS,1]+[0,0,27.53],np.array([0,0,1e-6]),b[1][f],b[2][f],(0,.1)).round(1),'neighbours',[seg(a[1][q],a[2][q],b[1][q],b[2][q]).round(1) for q in range(f-3,f+4)])
