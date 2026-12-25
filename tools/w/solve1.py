import sys,os;os.chdir('/tmp/duel');sys.path[:0]=['/tmp/duel/w','/tmp/duel']
import numpy as np;from scipy.interpolate import PchipInterpolator as PI;from scipy.ndimage import median_filter,gaussian_filter1d as gf
import keys as K;from yaw import BAD
Z=np.load('fused.npz');F=Z['F'];P=Z['P'];C=Z['C'];N=len(F);X=np.arange(N);bl=np.load('blade.npz')['B'];T_=K.S_
def crv(s):
    a=np.array(s,float);return np.stack([PI(a[:,0],a[:,j])(np.clip(F,a[0,0],a[-1,0])) for j in range(1,a.shape[1])],1)
yaw=[gf(crv(K.YM)[:,0],.8),gf(crv(K.YS)[:,0],.8)];lean=[crv(K.LM),crv(K.LS)];cr=[crv(K.CM)[:,0],crv(K.CS)[:,0]]
c2=[];sc=[]
for w in(0,1):
    p=P[w];c=p[:,[11,12]].mean(1);h=p[:,[23,24]].mean(1);cf=C[w][:,[11,12]].min(1);good=~BAD[w]&(cf>.35)
    ky=np.array([K.CXM,K.CXS][w]);v=np.full((N,2),np.nan);v[good]=c[good]
    # reject jumps
    m=median_filter(np.where(np.isnan(v),0,v),(9,1))
    bad=good&(np.linalg.norm(c-m,axis=1)>90);v[bad]=np.nan
    for a in ky:v[int(a[0])-F[0]]=a[1:]*T_
    ok=~np.isnan(v[:,0]);v=np.stack([PI(X[ok],v[ok,j])(np.clip(X,X[ok][0],X[ok][-1])) for j in(0,1)],1);c2.append(gf(v,1.0,axis=0))
    # torso length: undo foreshortening by the lean
    t=np.linalg.norm(c-h,axis=1);ln=np.radians(lean[w]);t=t/np.maximum(np.cos(ln[:,1]*.9),.5);g=good&(C[w][:,[23,24]].min(1)>.3)&(F<1411);s=np.full(N,np.nan);s[g]=t[g]
    for a in [K.SCM,K.SCS][w]:s[int(a[0])-F[0]]=a[1]*T_
    ok=~np.isnan(s);s=np.interp(X,X[ok],s[ok]);s=gf(median_filter(s,25),8);sc.append(s/18.)
    print('MS'[w],'good',good.mean().round(2),'units px',sc[-1][::60].round(1))
# blades: hand keys + automatic in between when it agrees
G2=[];U2=[];ED=[]
for w in(0,1):
    ky=K.keys([K.BM,K.BS][w]);kf=np.array(sorted(ky));v=np.array([ky[k] for k in kf]);rel=np.c_[(v[:,:2]-c2[w][kf-F[0]])/sc[w][kf-F[0],None],(v[:,2:]-v[:,:2])/sc[w][kf-F[0],None]]
    I=PI(kf,rel);r=I(np.clip(F,kf[0],kf[-1]));edge=np.zeros(N,bool)
    L=np.linalg.norm(rel[:,2:],axis=1);cut=np.array([not(0<x<1920 and 0<y<1080) for x,y in v[:,2:]])
    gapf=np.min(np.abs(F[:,None]-kf[None]),1)
    a=bl[w];ga=(a[:,:2]-c2[w])/sc[w][:,None];da=(a[:,2:4]-a[:,:2])/sc[w][:,None];use=0;R=r.copy();kk=set(kf.tolist());W=np.zeros(N)
    for i,f in enumerate(F):
        if a[i,4]<=0 or f in kk:continue
        ang=np.degrees(np.arccos(np.clip(da[i]@r[i,2:]/(np.linalg.norm(da[i])*np.linalg.norm(r[i,2:])+1e-9),-1,1)))
        if ang<32 and np.linalg.norm(ga[i]-r[i,:2])<6 and gapf[i]<=4:
            R[i,:2]=ga[i];R[i,2:]=da[i] if a[i,4]==1 else da[i]/np.linalg.norm(da[i])*max(np.linalg.norm(da[i]),np.linalg.norm(r[i,2:]));use+=1
    print('MS'[w],'blade len units pct',np.percentile(np.linalg.norm(rel[:,2:],axis=1)[~cut],[50,75,90,97]).round(1),'auto used',use)
    dv=R-r;dv=np.where(np.abs(median_filter(dv,(5,1))-dv)>0,median_filter(dv,(5,1)),dv);R=r+gf(dv,1.3,axis=0)
    def calm(v,ref):   # still moments get a strong filter, strikes a light one
        sp=np.linalg.norm(np.gradient(gf(v,2.5,axis=0),axis=0),axis=1);k=np.clip((sp-.35*ref)/(1.0*ref),0,1)[:,None];k=gf(k,1.2,axis=0);return gf(v,4,axis=0)*(1-k)+gf(v,.7,axis=0)*k
    R=np.c_[calm(R[:,:2],1.),calm(R[:,2:],1.6)]
    G2.append(R[:,:2]);U2.append(R[:,2:])
np.savez('w/s1.npz',F=F,yaw=yaw,lean=lean,cr=cr,c2=c2,sc=sc,G=G2,U=U2)
d=(c2[1]-c2[0])[:,0]/((sc[0]+sc[1])/2);rt=sc[0]/sc[1]
for i in range(0,N,30):print(F[i],'dx',d[i].round(0),'size M/S',rt[i].round(2),end=' | ')
