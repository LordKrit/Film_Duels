import pickle,numpy as np
O=pickle.load(open('comps.pkl','rb'));Z=np.load('fused.npz');F=Z['F'];P=Z['P'];C=Z['C'];N=len(F)
from scipy.ndimage import median_filter
def scale(w):
    p=P[w];c=C[w];t=np.linalg.norm(p[:,[11,12]].mean(1)-p[:,[23,24]].mean(1),axis=1);t=np.where(c[:,[11,12,23,24]].mean(1)>.3,t,np.nan);x=np.arange(N);ok=~np.isnan(t);t=np.interp(x,x[ok],t[ok]);return median_filter(t,15)
S=[scale(0),scale(1)]   # torso length px (about 0.5 m)
B=np.zeros((2,N,5))
for w in(0,1):
    sg=-1 if w==0 else 1;prev=None;bk=[]
    for i,(f,fl,r) in enumerate(O):
        st=[];u=[]
        sc=S[w][i];p=P[w,i];c=C[w,i];ctr=p[[11,12,23,24]].mean(0)
        for a,b,w0,w1,d,rgb,n,l in r:
            if l<.35*sc or l<60:continue
            if max(w0,w1)>l*1.1:continue
            col=np.clip(sg*d/45,-1.2,1.2)
            if col<-.35:continue
            for g,t,wg,wt in((a,b,w0,w1),(b,a,w1,w0)):
                cost=-1.2*col-min(l/(2.2*sc),1)*1.6
                for k,ww in((15,1),(16,1)):pass
                dw=min(np.linalg.norm(g-p[k])/sc for k in(15,16));cw=max(c[15],c[16]);cost+=min(dw,3)*1.3*(.3+cw)
                cost+=.8*np.clip((wg-wt)/(wg+wt+8),-1,1)
                edge=t[0]<6 or t[0]>1912 or t[1]<6 or t[1]>1072
                gedge=g[0]<6 or g[0]>1912 or g[1]<6 or g[1]>1072
                cost+=1.5*gedge
                st.append((g,t,edge));u.append(cost)
        st.append(None);u.append(1.2);u=np.array(u)
        if prev is None:c_=u;b_=None
        else:
            pc,ps=prev;T=np.zeros((len(st),len(ps)))
            for m,s in enumerate(st):
                for k,q in enumerate(ps):
                    if s is None or q is None:T[m,k]=.5
                    else:
                        v0=q[1]-q[0];v1=s[1]-s[0];an=abs(np.degrees(np.arctan2(v0[0]*v1[1]-v0[1]*v1[0],v0@v1)));T[m,k]=min((an/35)**2,5)+min(np.linalg.norm(s[0]-q[0])/sc*2,3)
            T+=pc;b_=T.argmin(1);c_=u+T.min(1)
        bk.append((st,b_));prev=(c_,st)
    k=int(prev[0].argmin())
    for i in range(N-1,-1,-1):
        st,b_=bk[i];s=st[k]
        if s is not None:B[w,i]=[*s[0],*s[1],2 if s[2] else 1]
        if b_ is not None:k=b_[k]
np.savez('blade.npz',B=B,S=np.array(S));print((B[...,4]>0).sum(1),N)
