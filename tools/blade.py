import cv2,numpy as np
Z=np.load('fused.npz');F=Z['F'];P=Z['P'];C=Z['C'];N=len(F)
out=[]
for i,f in enumerate(F):
    im=cv2.resize(cv2.imread(f'f/{f:04d}.jpg'),(960,540),interpolation=cv2.INTER_AREA);mn=im.min(2)
    m=(mn>208).astype('u1');fl=m.mean()
    r=[]
    if fl<.16:
        m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),'u1'));n,lab,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
        for k in range(1,n):
            if st[k,4]<110:continue
            x,y,w,h,_a=st[k];pad=14;x0,y0,x1,y1=max(0,x-pad),max(0,y-pad),min(960,x+w+pad),min(540,y+h+pad);L=(lab[y0:y1,x0:x1]==k).astype('u1')
            ring=(cv2.dilate(L,np.ones((21,21),'u1'))>0)&(cv2.dilate(L,np.ones((9,9),'u1'))==0)&(mn[y0:y1,x0:x1]<200);roi=im[y0:y1,x0:x1]
            if ring.sum()<30:continue
            b,g,rr=np.median(roi[ring].astype(float),0);ys,xs=np.nonzero(L);q=np.c_[xs+x0,ys+y0].astype(float);c=q.mean(0);u,s,vt=np.linalg.svd(q-c,full_matrices=False) if len(q)<4000 else np.linalg.svd((q-c)[::len(q)//4000+1],full_matrices=False)
            ax=vt[0];t=(q-c)@ax;v=(q-c)@vt[1];lo,hi=np.percentile(t,[.5,99.5]);e=(hi-lo)*.12;w0=np.ptp(v[t<lo+e]);w1=np.ptp(v[t>hi-e]);a=c+ax*lo+vt[1]*np.median(v[t<lo+e]);bb=c+ax*hi+vt[1]*np.median(v[t>hi-e])
            r.append((a*2,bb*2,w0*2,w1*2,(rr-b),(b,g,rr),len(q)*4,(hi-lo)*2))
    out.append((f,fl,r))
import pickle;pickle.dump(out,open('comps.pkl','wb'))
print(sum(o[1]>=.16 for o in out),'flash frames');
for o in out[::60]:print(o[0],round(o[1],3),[(np.round(a).tolist(),np.round(b).tolist(),round(w0),round(w1),round(d),n,round(l)) for a,b,w0,w1,d,_,n,l in o[2]])
