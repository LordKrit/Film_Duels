# after solve1: body scales that agree with the axis seen in the film (axis.py)
import numpy as np;from scipy.ndimage import gaussian_filter1d as gf;from axis import axis
z=dict(np.load('/tmp/duel/w_v1/s1.npz'));f=1900.;bias=np.array([1.,1.13])[:,None];N=len(z['F']);s=z['sc']*bias
an=np.radians(gf(axis(N),2.5));sm=s.mean(0);lat=np.abs(z['c2'][1,:,0]-z['c2'][0,:,0])/sm;co=np.abs(np.cos(an));zm=f/sm
old=np.hypot(lat,f/s[1]-f/s[0]);k=np.clip((co-.45)/.3,0,1);D=gf(np.clip(k*lat/np.maximum(co,.4)+(1-k)*np.clip(old,38,48),36,68),4)
dz=D*np.sin(an);n=np.stack([f/(zm-dz/2),f/(zm+dz/2)]);r=s/n;print('scale change',np.percentile(r,[1,25,50,75,99]).round(2));z['sc']=n/bias;z['G']=z['G']*r[...,None];z['U']=z['U']*r[...,None]
np.savez('s1.npz',D=D,**z);print('blade len',[np.percentile(np.linalg.norm(z['U'][w],axis=1),[50,75,90,97]).round(1) for w in(0,1)])
