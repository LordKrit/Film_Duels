import pickle,numpy as np
D={};[D.update(pickle.load(open(f'fine_{f}.pkl','rb'))) for f in(373,953)]
F=np.array(sorted(D));N=len(F)
P=np.zeros((2,N,33,2));Wd=np.zeros((2,N,33,3));C=np.zeros((2,N,33));SP=np.zeros((2,N,33));ok=np.zeros((2,N),bool)
for i,f in enumerate(F):
    for w in(0,1):
        p,wl,q,o=D[f][w];p=p[:,:33];wl=wl[:,:33];k=q[:,None]*(.05+p[...,3])
        m=np.median(p[...,:2],0)
        for _ in range(3):
            d=np.linalg.norm(p[...,:2]-m,axis=-1);h=np.maximum(np.median(d,0),4)*1.5;u=k/(1+(d/h)**2);m=(u[...,None]*p[...,:2]).sum(0)/u.sum(0)[...,None]
        P[w,i]=m;Wd[w,i]=(u[...,None]*wl).sum(0)/u.sum(0)[...,None];C[w,i]=(p[...,3]*q[:,None]).mean(0);SP[w,i]=np.median(d,0);ok[w,i]=o
np.savez('fused.npz',F=F,P=P,W=Wd,C=C,S=SP,ok=ok);print(C.mean((1,2)),ok.sum(1))
