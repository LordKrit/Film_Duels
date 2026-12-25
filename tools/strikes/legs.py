# bare legs from the side, fixed ground: legs.py SET a b step out  (blue right, grey left)
import sys,os,cv2;sys.path.insert(0,'/tmp/duel/w');os.chdir('/tmp/duel/w');from build import *;import json
T,a,b,s,o=sys.argv[1],*map(int,sys.argv[2:5]),sys.argv[5];M=(lambda T:np.fromfile('/tmp/fg/c/%s.out'%T,'<f4').reshape(2,-1,53,4,4))(T).astype(float);bt=json.load(open(f'/tmp/vp/{T}.json'))['beats']
P=lambda w,i,n,off=(0,0,0):M[w,i,I(n),:3,:3]@(base[I(n)]+np.array(off))+M[w,i,I(n),:3,3]
R=[];S=5.2;W=430;H_=400
for i in range(a,b+1,s):
    c=(P(0,i,'pelvis')+P(1,i,'pelvis'))/2;v=(P(1,i,'pelvis')-P(0,i,'pelvis'))[:2];v/=np.linalg.norm(v);im=np.full((H_,W,3),255,'u1');f=lambda p:(int(W/2+((p-c)[:2]@v)*S*.62*1.35),int(H_-40-(p[2]-GROUND)*S*.62*1.35))
    cv2.line(im,(0,H_-40),(W,H_-40),(190,190,190),1)
    # marks on the floor, fixed in the world
    q0=(c[:2]@v);
    for k in range(-60,61,10):
        x=k-(q0%10);cv2.line(im,(int(W/2+x*S*.84),H_-40),(int(W/2+x*S*.84),H_-34),(150,150,150),1)
    for w in(0,1):
        for sd,col in(('l',(160,160,165)),('r',(215,120,40))):
            h,k,t=P(w,i,sd+'femurYZ'),P(w,i,sd+'tibia'),P(w,i,sd+'talus');heel=P(w,i,sd+'talus',(0,1.8,-4.5));ball=P(w,i,sd+'talus',(0,-5,-4.5));toe=P(w,i,sd+'talus',(0,-7.5,-4.2))
            for p,q in((h,k),(k,t),(t,heel),(heel,ball),(ball,toe),(t,ball)):cv2.line(im,f(p),f(q),col,5,cv2.LINE_AA)
        th_=P(w,i,'thoracic');cv2.line(im,f(P(w,i,'pelvis')),f(th_),(30,30,30),8,cv2.LINE_AA);cv2.circle(im,f(P(w,i,'cranium',(0,0,3))),16,(30,30,30),3,cv2.LINE_AA);cv2.line(im,f(P(w,i,'rhumerus')),f(P(w,i,'rradius')),(215,120,40),3,cv2.LINE_AA);cv2.line(im,f(P(w,i,'rradius')),f(P(w,i,'rhand')),(215,120,40),3,cv2.LINE_AA)
    x=[z for z in bt if z['t0']<i<=z['t1']] or bt[:1];cv2.putText(im,f"{i} {x[0]['kind']}{x[0]['line'] or ''} {i-x[0]['t1']}",(6,20),0,.55,(0,0,200),1,cv2.LINE_AA);R.append(im)
while len(R)%5:R.append(R[-1]*0+255)
cv2.imwrite(o,cv2.resize(np.vstack([np.hstack(R[i:i+5]) for i in range(0,len(R),5)]),None,fx=.85,fy=.85,interpolation=cv2.INTER_AREA))
