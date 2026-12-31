# legs4.py: Vader's own feet. He stands tall and narrow, sets one long heavy step for a blow, brings the other foot after it, and then stands
import numpy as np;from scipy.ndimage import gaussian_filter1d as gf
K=36.5;ANK=7.62/K;LEG=28.64/K
nz=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
# feet from the pelvis (ahead, to his left), metres in his own scale: 0 left, 1 right. waiting / in a blow
WAIT=np.array([[-.130,.115],[.160,-.095]]);BLOW=np.array([[-.205,.120],[.250,-.100]]);YAW=(38.,-4.)
def ss(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def plan(P,E,RU,knots,blow,free,feet,Rt,walk=None):
    '''P pelvis (metres), E frame of the line to the other man (rows), knots: frames where a clip can be entered or left, blow 0..1, free: 1 = his own feet, 0 = the borrowed ones'''
    N=len(P);F=np.zeros((N,2,3));Y=np.zeros((N,2));PI=np.zeros((N,2));ax=E[:,0];lf=E[:,1];an=np.unwrap(np.arctan2(ax[:,1],ax[:,0]));st=[]
    def C(i,j,b=None):
        b=blow[i] if b is None else b;o=WAIT[j]*(1-b)+BLOW[j]*b;return P[i,:2]+ax[i,:2]*o[0]+lf[i,:2]*o[1]
    def yw(i,j):return an[i]+np.radians(YAW[j])
    bt=np.stack([feet['ltalus'],feet['rtalus']],1)/K
    byw=np.stack([np.arctan2(-Rt[:,j,1,1],-Rt[:,j,0,1]) for j in(0,1)],1)
    for a,e in RU:
        kn=sorted({a,e-1}|{k for k in knots if a<=k<e});kn2=[kn[0]]
        for k in kn[1:]:
            n=k-kn2[-1];tr=np.linalg.norm(P[k,:2]-P[kn2[-1],:2])
            m=1
            for q in range(1,m):kn2.append(kn2[-1]+(k-kn2[-1])//(m-q+1))
            kn2.append(k)
        cur=np.stack([C(a,0),C(a,1)]) if free[a]>.5 else bt[a,:,:2].copy();cy=[yw(a,0),yw(a,1)];F[a,:,:2]=cur;F[a,:,2]=ANK;Y[a]=cy;half=0
        def swing(j,q0,q1,goal,yg,t_):
            r=np.arange(int(np.floor(q0)),t_+1);p=np.clip((r-q0)/max(q1-q0,1e-6),0,1)
            k=p**1.25;k=k*k*(3-2*k);k=k*.85+.15*p            # lifts slowly, comes down hard
            dst=np.linalg.norm(goal-cur[j]);h=min(.030+.075*dst,.075)
            F[r,j,:2]=cur[j]+(goal-cur[j])*k[:,None];F[r,j,2]=ANK+h*np.sin(np.pi*np.clip(p,0,1)**.85)**1.3
            dyw=(yg-cy[j]+np.pi)%(2*np.pi)-np.pi;Y[r,j]=cy[j]+dyw*k
            # heel leaves first and lands first when he goes forward, the ball when he goes back
            w_=np.sign((goal-cur[j])@ax[t_,:2])*min(dst/.45,1.)
            PI[r,j]=w_*(np.sin(np.pi*np.clip(p/.55,0,1))*.42*(p<.55)-np.sin(np.pi*np.clip((p-.5)/.5,0,1))*.26*(p>.5))
            st.append((q0,q1,j,dst));cur[j]=goal;cy[j]=cy[j]+dyw
        for u,(s,t) in enumerate(zip(kn2,kn2[1:])):
            n=t-s;r=np.arange(s,t+1);F[r,:,:2]=cur;F[r,:,2]=ANK;Y[r]=cy;PI[r]=0
            if free[t]<.5:cur=bt[t,:,:2].copy();cy=[yw(t,0),yw(t,1)];continue
            if n>=16 or (n>=8 and walk is not None and walk[s:t+1].all()):                                   # a longer way: he walks, one foot at a time, as his hips ask for it
                i=s
                while i<t:
                    sp=np.linalg.norm(P[min(i+6,t),:2]-P[i,:2])/6;du=9 if sp>.030 else 12 if sp>.012 else 14;tl=min(i+du,t)
                    if tl-i<6:break
                    v_=(P[min(tl+4,t),:2]-P[max(tl-4,s),:2])/max(min(tl+4,t)-max(tl-4,s),1)
                    G_=[C(tl,j)*(1-0)+v_*du*.45 for j in(0,1)];er=[np.linalg.norm(G_[j]-cur[j]) for j in(0,1)];j=int(np.argmax(er))
                    if er[j]>(.10 if t-i>24 else .06):
                        F[np.arange(i,t+1),:,:2]=cur;Y[i:t+1]=cy;swing(j,i,tl,G_[j],yw(tl,j),t);F[tl:t+1,j,:2]=cur[j];F[tl:t+1,j,2]=ANK;PI[tl:t+1,j]=0;Y[tl:t+1,j]=cy[j];i=tl
                    else:i+=1
                continue
            inner=False
            go=np.stack([C(t,0),C(t,1)]);d=np.linalg.norm(go-cur,axis=1);dy=[abs((yw(t,j)-cy[j]+np.pi)%(2*np.pi)-np.pi) for j in(0,1)]
            mv=P[t,:2]-P[s,:2];fw=mv@ax[t,:2];tr=np.linalg.norm(mv)
            if inner:                                   # walking: one foot per beat, set down beyond the hips
                md=mv/max(tr,1e-6);j=int(np.argmin((cur-P[t,:2])@md));order=[j];go[j]=P[t,:2]+mv*.52+lf[t,:2]*WAIT[j,1]
            else:
                order=[j for j in(0,1) if d[j]>.07 or dy[j]>.30]
                if len(order)==2:order=[1,0] if fw>-.02 else [0,1]
                if n<=5:order=[j for j in order if d[j]>.13]     # the few frames after a touch: he stands
            if not order:continue
            # when each foot is in the air
            if len(order)==1:W=[(.10,.92)] if n>8 else [(0.,1.)]
            else:W=[(0.,.60),(.46,1.)] if n<=11 else [(.02,.54),(.48,1.)]
            for j,(x0,x1) in zip(order,W):swing(j,s+x0*n,s+x1*n,go[j],yw(t,j),t)
            F[t,:,:2]=cur;Y[t]=cy
        # his own feet and the borrowed ones meet softly
    f=free[:,None,None];F=F*f+bt*(1-f);dy=(byw-Y+np.pi)%(2*np.pi)-np.pi;Y=Y+dy*(1-free[:,None]);PI*=free[:,None]
    return F,Y,PI,st
def height(P,F,RU,flex=.9905):
    '''how high the hips stand over nearly straight legs; the standing foot carries'''
    z=np.zeros((len(P),2))
    for j in(0,1):
        r=np.linalg.norm(F[:,j,:2]-P[:,:2]-0*P[:,:2],axis=1);z[:,j]=F[:,j,2]+np.sqrt(np.maximum((LEG*flex)**2-np.maximum(r-.02,0)**2,.2))
    up=np.clip((F[:,:,2]-ANK)/.03,0,1);z=z+up*.10;m=z.min(1)
    return m
