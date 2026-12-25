# what a form looks like in numbers: a man's own view, x to the other man, y to his left, z up
import numpy as np,sys
def loc(n):
    z=np.load(f'/tmp/moc/t/{n}_fit.npz');J=z['J'].astype(float);g=z['g'].astype(float);u=z['u'].astype(float);Rc=z['Rc'].astype(float);Rp=z['Rp'].astype(float);hip=J[:,:,6:8].mean(2);sm=z['sm'].astype(float);o={}
    for w in(0,1):
        d=(hip[:,1-w]-hip[:,w]);d[:,2]=0;D=np.linalg.norm(d,axis=1);from scipy.ndimage import gaussian_filter1d as gf
        d=gf(d,4,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;l=np.stack([-d[:,1],d[:,0],0*d[:,0]],1);A=np.stack([d,l,np.tile([0,0,1.],(len(d),1))],2);t=lambda v:np.einsum('nij,ni->nj',A,v);k=.538/(np.exp(z['p_len'][w])*np.array([.185,.105,.50,.285,.255,.42,.41,.17]))[3:5].sum()
        fc=-Rc[:,w,:,1];fp=-Rp[:,w,:,1];c=t(fc);p=t(fp);L=(np.exp(z['p_len'][w])*np.array([.185,.105,.50,.285,.255,.42,.41,.17]));leg=L[5]+L[6]+.09
        o[w]=dict(D=D,g=t(g[:,w]-sm[:,w])*k,u=t(u[:,w]),lh=t(J[:,w,4]-sm[:,w])*k,cy=np.degrees(np.arctan2(c[:,1],c[:,0])),cp=np.degrees(np.arctan2(Rc[:,w,2,2]*0+t(Rc[:,w,:,2])[:,0],Rc[:,w,2,2])),cr=-np.degrees(np.arctan2(t(Rc[:,w,:,2])[:,1],Rc[:,w,2,2])),py=np.degrees(np.arctan2(p[:,1],p[:,0])),hz=hip[:,w,2]/leg,two=z['two'][:,w],ft=np.stack([t(J[:,w,10]-hip[:,w]),t(J[:,w,11]-hip[:,w])],1),tip=np.r_[0,np.linalg.norm(np.diff(g[:,w]+u[:,w]*.95,axis=0),axis=1)]*30)
    return o,z
if __name__=='__main__':
    for n in sys.argv[2:]:
        o,z=loc(n);a0=int(z['a0']);w=int(sys.argv[1]);x=o[w];f=lambda v:' '.join('%+.2f'%q for q in v);C=[int(c) for c in z['CI']]
        print('==',n,'man',w,'dist %.2f'%np.median(x['D']),'chest yaw',np.percentile(x['cy'],[10,50,90]).round(),'pitch',np.percentile(x['cp'],[10,50,90]).round(),'hips',np.percentile(x['hz'],[10,50,90]).round(2),'two hands %.2f'%(x['two']>.5).mean(),'tip m/s',np.percentile(x['tip'],[50,90,99]).round(1),'stance',np.percentile(np.linalg.norm(x['ft'][:,0]-x['ft'][:,1],axis=1),[10,50,90]).round(2))
        s=int(z['STF'])
        for i in (C if C else range(0,len(x['cy']),12)):
            print(a0+i,'g',f(x['g'][i]),'u',f(x['u'][i]),'lh',f(x['lh'][i]),'cy %4.0f cp %3.0f cr %3.0f py %4.0f hz %.2f D %.2f tw %.1f'%(x['cy'][i],x['cp'][i],x['cr'][i],x['py'][i],x['hz'][i],x['D'][i],x['two'][i]))
