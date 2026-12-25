import sys,pickle,numpy as np
sys.argv=[sys.argv[0],'0','0']+sys.argv[1:]
exec(open('cap.py').read().split("out={}")[0])
from scipy.ndimage import median_filter,gaussian_filter1d
sel=pickle.load(open('sel.pkl','rb'));F=sorted(sel);A,B=int(sys.argv[3]),int(sys.argv[4]);res={}
R=[]
for w in (0,1):
    r=np.full((len(F),5),np.nan)
    for i,f in enumerate(F):
        a=sel[f][w]
        if a is not None:
            c,S,an=a['r'];r[i]=(*c,np.log(S),np.cos(an),np.sin(an))
    ok=~np.isnan(r[:,0]);x=np.arange(len(F));r=np.stack([np.interp(x,x[ok],r[ok,k]) for k in range(5)],1)
    r=gaussian_filter1d(median_filter(r,size=(5,1)),1.2,axis=0);R.append((r,ok))
for i,f in enumerate(F):
    if not A<=f<B:continue
    img=cv2.imread(f'f/{f:04d}.jpg');o=[]
    for w in (0,1):
        r,ok=R[w];c=r[i,:2];S=np.exp(r[i,2]);a=np.arctan2(r[i,4],r[i,3])*.6;P=[];W=[];Q=[]
        for ks,da,fl in ((.85,0,0),(1.,.15,1),(1.,-.15,0),(1.2,0,1),(.72,0,0),(.95,0,1)):
            p,wl,pr=run(img,c,S*ks,a+da,bool(fl));P.append(p);W.append(wl);Q.append(max(pr,1e-3))
        o.append((np.array(P),np.array(W),np.array(Q),bool(ok[i])))
    res[f]=o
    if f%100==0:print(f,flush=True)
pickle.dump(res,open(f'fine_{A}.pkl','wb'))
