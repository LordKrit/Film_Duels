# hips and chest that snap round (a turn solved the wrong way about): the window is taken out and both go the same, short way instead
import numpy as np
from scipy.spatial.transform import Rotation as Q
wrap=lambda a:(a+180)%360-180
yaw=lambda R:np.degrees(np.unwrap(np.arctan2(R[:,1,0],R[:,0,0])))
def windows(Rp,Rc,thr,pad):
    b=np.zeros(len(Rp),bool)
    for R in(Rp,Rc):
        q=Q.from_matrix(R);a=np.degrees((q[:-2].inv()*q[2:]).magnitude());b[1:-1]|=a>thr
    i=np.where(b)[0]
    if not len(i):return []
    g=np.split(i,np.where(np.diff(i)>2*pad)[0]+1);return [(max(0,q[0]-pad),min(len(Rp)-1,q[-1]+pad)) for q in g]
def unwind(Rp,Rc,thr=45,pad=7,say=''):
    Rp,Rc=Rp.astype(float).copy(),Rc.astype(float).copy();n=0
    for a,b in windows(Rp,Rc,thr,pad):
        hp,hc=[np.degrees(np.arctan2(R[[a,b],1,0],R[[a,b],0,0])) for R in(Rp,Rc)];ra,rb=wrap(hc[0]-hp[0]),wrap(hc[1]-hp[1]);d0=wrap(hp[1]-hp[0]);best=min((abs(d)+abs(d+rb-ra),d) for d in(d0-360,d0,d0+360));dh=best[1];dc=dh+rb-ra
        L=b-a
        # long enough for the way: 12 degrees a sample at most
        need=int(max(abs(dh),abs(dc))/9)
        if need>L:e=(need-L)//2+1;a2,b2=max(0,a-e),min(len(Rp)-1,b+e)
        else:a2,b2=a,b
        if (a2,b2)!=(a,b):
            hp,hc=[np.degrees(np.arctan2(R[[a2,b2],1,0],R[[a2,b2],0,0])) for R in(Rp,Rc)];ra,rb=wrap(hc[0]-hp[0]),wrap(hc[1]-hp[1]);d0=wrap(hp[1]-hp[0]);dh=min((abs(d)+abs(d+rb-ra),d) for d in(d0-360,d0,d0+360))[1];dc=dh+rb-ra;a,b=a2,b2
        x=np.linspace(0,1,b-a+1);x=x*x*(3-2*x)
        for R,h,d in((Rp,hp,dh),(Rc,hc,dc)):
            Za=Q.from_euler('z',-h[0],degrees=True)*Q.from_matrix(R[a]);Zb=Q.from_euler('z',-h[1],degrees=True)*Q.from_matrix(R[b]);r=(Za.inv()*Zb).as_rotvec();R[a:b+1]=(Q.from_euler('z',(h[0]+d*x)[:,None],degrees=True)*(Za*Q.from_rotvec(x[:,None]*r))).as_matrix()
        n+=1
        if say:print(say,a,b,'hips %d chest %d, twist %d -> %d'%(dh,dc,ra,rb))
    return Rp,Rc,n
