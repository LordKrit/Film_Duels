# vrt.py: the solved set on a model's own skeleton, and the glitch report over all 16435 frames
import sys;from mfilm import *;import glitch as GX
FORCE=({(13606,13614,13683),(2753,2761,2773)},{(2799,2807,2819)})
def toz(w):
    v=np.load(f'/tmp/vs/v{w}.npz');import vset as VS;o=VS.BW[w][0];q=1-w;n=len(v['g']);K=36.5;J=np.zeros((n,2,14,3));Rc,Rp=v['Rc'],v['Rp'];sm=v['sm'];P=v['P'];dn=np.array([0,0,.035])
    sR=sm-Rc[:,:,0]*.16;sL=sm+Rc[:,:,0]*.16;f=-Rc[:,:,1];l=Rc[:,:,0]
    J[:,0,0]=sL;J[:,0,1]=sR;J[:,0,5]=v['g']-v['u']*.075;J[:,0,6]=P+Rp[:,:,0]*.0985;J[:,0,7]=P-Rp[:,:,0]*.0985
    base='DJEMSO';lw=o[f'{base}_{w}_lhand']/K+(P-o[f'{base}_{w}_pelvis']/K);han=sL-np.array([0,0,1.])*.46+l*.12+f*.06;k=v['sty'][:,None].copy();two=v['two'].copy();push=np.zeros(n)
    for a_,t_,e_ in FORCE[w]:                                    # the Force: the left arm goes out, stays out, sinks again. The sabre stays in one hand
        i=np.arange(a_-10,e_+1);ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1));push[i]=np.maximum(push[i],ss((i-(t_-9))/8)*(1-ss((i-(t_+min(17,(e_-t_)*.45)))/min(16,(e_-t_)*.5))));two[a_-2:e_+1]=0;k[a_-2:e_+1]=1
    out=sL+f*.455+np.array([0,0,1.])*.05+l*.02;lw=han*k+lw*(1-k);pu=push[:,None];J[:,0,4]=lw*(1-pu)+out*pu-pu*(1-pu)*4*.07*(f*.2+np.array([0,0,.3]))
    J[:,0,3]=(sR+J[:,0,5])/2-[0,0,.1];J[:,0,2]=(sL+J[:,0,4])/2-np.array([0,0,.10])+l*.05-f*.03
    for i,s in enumerate('lr'):
        J[:,0,8+i]=v[s+'tibia'];J[:,0,10+i]=v[s+'talus'];Rt=v['Rt'][:,i];J[:,0,12+i]=J[:,0,10+i]-Rt[:,:,1]*.16
    for i,nm in((0,'lhumerus'),(1,'rhumerus')):J[:,1,i]=o[f'STRIKES_{q}_{nm}']/K
    for i in(6,7):J[:,1,i]=o[f'STRIKES_{q}_pelvis']/K
    J=J-dn;z=dict(J=J,g=np.stack([v['g'],v['g']],1)-dn,u=np.stack([v['u'],v['u']],1),sm=np.stack([sm,sm],1)-dn,Rp=np.stack([Rp,Rp],1),Rc=np.stack([Rc,Rc],1),two=np.stack([two]*2,1),Rt=v['Rt'])
    return z,v['cut'],v
def run(w,m='vader_kenobi',pr=1):
    z,cut,v=toz(w);sk=model(m)[0];n=len(cut);s=[0]+list(np.flatnonzero(cut))+[n];M=np.zeros((n,sk.nb,4,4),'f4');G=np.zeros((n,3));miss=np.zeros(n);ang=np.zeros((n,3))
    for a,b in zip(s,s[1:]):
        q={k:x[a:b] for k,x in z.items()};X,g,u=retarget(sk,q,0,chin=.10,fps=30.);M[a:b]=X;G[a:b]=g;miss[a:b]=sk.mi;ang[a:b]=np.stack(sk.angR,1)
    import bridge,os
    np.savez(f'/tmp/vs/M_raw_{w}.npz',M=M)
    M=M.astype('f8');sp=lambda:np.einsum('nij,j->ni',M[:,sk.tb,:3,:3],sk.bp)+M[:,sk.tb,:3,3];g0=sp();print('bridged frames (ever, left over)',bridge.fix(M,sk,cut));g1=sp();dv=np.linalg.norm(g1-g0,axis=1)/.365;tb=v['tb'];print('hilt moved by it, cm: at touches 95/99/max',np.percentile(dv[tb],[95,99,100]).round(1));G=g1;u1=np.einsum('nij,j->ni',M[:,sk.tb,:3,:3],sk.bd);M=M.astype('f4')
    np.savez(f'/tmp/vs/M_{m}_{w}.npz',M=M,g=G,u=u1,miss=miss,ang=ang)
    if pr:
        for a,b in zip(s,s[1:]):GX.report(M[a:b],sk,f'{w}:{a}-{b}')
        tb=v['tb'];print('touch: hilt off its place cm',(np.linalg.norm(G[tb]-(z['g'][tb,0]+[0,0,.035])*36.5,axis=1)/.365)[...] .max().round(2),'arm short >1cm at touches',int((miss[tb]>.365).sum()))
    return M
if __name__=='__main__':
    for w in(0,1):run(w,sys.argv[1] if len(sys.argv)>1 else 'vader_kenobi')
