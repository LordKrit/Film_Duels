import pickle,numpy as np,cv2
C={}
for f in (373,953):C.update(pickle.load(open(f'cand_{f}.pkl','rb')))
F=sorted(C);S=[]
def feats(c):
    s,r,v,p=c;t=p[[11,12,23,24],:2];return dict(s=s,c=t.mean(0),sz=r[1],R=v[2],B=v[0],lum=v.mean(),p=p,r=r,wb=(v[2]-v[0])/(v.sum()+1))
A={f:[feats(c) for c in C[f]] for f in F}
def un(a,who):
    if a is None:return 3.0
    # mace: bright cream; sidious: darker grey
    d=(a['R']-150)/45; d=np.tanh(d);k=.4 if a['B']>185 else 1.6;return -1.2-1.5*a['s']-(k*d if who==0 else -k*d)
def pw(a,b):
    if a is None or b is None:return 1.1
    k=(a['sz']+b['sz'])/2;return min(9,(np.hypot(*(a['c']-b['c']))/k*16)**1.5)+min(3,abs(np.log(a['sz']/b['sz']))*4)
prev=None;bk=[]
def side(f):
    if f<798:return 1
    if 818<=f<1141:return -1
    if 1158<=f<1280:return 1
    if f>=1290:return -1
    return 0
def order(f,a,b):
    if a is None or b is None or not side(f):return 0
    return 6. if (b['c'][0]-a['c'][0])*side(f)<0 else 0.
for f in F:
    L=A[f]+[None];st=[(i,j) for i in range(len(L)) for j in range(len(L)) if L[i] is None or L[j] is None or np.hypot(*(L[i]['p'][11:13,:2].mean(0)-L[j]['p'][11:13,:2].mean(0)))>.06*min(L[i]['sz'],L[j]['sz'])]
    u=np.array([un(L[i],0)+un(L[j],1)+order(f,L[i],L[j]) for i,j in st])
    if prev is None:c=u;b=None
    else:
        pc,ps,PL=prev
        P=np.array([[pw(x,y) for y in L] for x in PL]);T=np.array([[pc[k]+P[ps[k][0],i]+P[ps[k][1],j] for k in range(len(ps))] for i,j in st]);b=T.argmin(1);c=u+T.min(1)
    bk.append((st,b));prev=(c,st,L)
k=int(prev[0].argmin());sel={}
for f,(st,b) in zip(F[::-1],bk[::-1]):
    i,j=st[k];L=A[f]+[None];sel[f]=(L[i],L[j])
    if b is not None:k=b[k]
pickle.dump(sel,open('sel.pkl','wb'))
E_=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28),(0,11),(0,12),(27,31),(28,32)]
def draw(f,sel,w=480):
    im=cv2.imread(f'f/{f:04d}.jpg');im=cv2.resize(im,(w,w*9//16));k=w/1920
    for a,col in zip(sel,((80,255,80),(60,160,255))):
        if a is None:continue
        p=a['p']
        for i,j in E_:
            if p[i,3]>.3 and p[j,3]>.3:
                cv2.line(im,tuple(int(x) for x in p[i,:2]*k),tuple(int(x) for x in p[j,:2]*k),col if i%2 or i==0 else tuple(int(c*.6) for c in col),2,cv2.LINE_AA)
    cv2.putText(im,str(f),(4,16),0,.5,(0,255,255),1);return im
if __name__=='__main__':
    print('missing mace',sum(sel[f][0] is None for f in F),'sid',sum(sel[f][1] is None for f in F))
    fs=list(range(376,1534,33))[:35];R=[draw(f,sel[f],380) for f in fs]
    while len(R)%5:R.append(R[-1]*0)
    cv2.imwrite('id.jpg',np.vstack([np.hstack(R[i:i+5]) for i in range(0,len(R),5)]),[1,85])
