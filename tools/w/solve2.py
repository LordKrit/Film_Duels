import sys;sys.path[:0]=['/tmp/duel/w'];import os;os.chdir('/tmp/duel/w')
import numpy as np;from scipy.ndimage import gaussian_filter1d as gf,median_filter
z=np.load('s1.npz');F=z['F'];N=len(F);f=1900.
c2,sc,yaw,lean,cr,G,U=[z[k] for k in('c2','sc','yaw','lean','cr','G','U')]
bias=np.array([1.,1.13])[:,None]            # the robe hides his hips, he measures shorter
s=sc*bias
beta=np.degrees(np.arctan((c2[...,0]-960)/f));beta=np.array([gf(b,3) for b in beta])
pos=np.stack([(c2[...,0]-960)/s,f/s],-1);pos=np.array([gf(p,4,axis=0) for p in pos])
yw=yaw-beta
if __name__=='__main__':
    d=pos[1]-pos[0];dist=np.linalg.norm(d,axis=1);ax=np.degrees(np.unwrap(np.arctan2(d[:,1],d[:,0])))
    w=lambda a:(a+180)%360-180
    for i in range(0,N,10):print(F[i],'dist',dist[i].round(0),'axis',ax[i].round(0),'M off',w(yw[0][i]-ax[i]).round(0),'S off',w(yw[1][i]-ax[i]-180).round(0),end=' | ')
