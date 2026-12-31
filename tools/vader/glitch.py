# glitch.py: every frame of a retargeted clip: turn per frame of each arm joint, wrist bend and forearm twist against the resting arm
import sys;from mfilm import *
def rel(M,a,b):return R.from_matrix(np.swapaxes(M[:,a,:3,:3],1,2)@M[:,b,:3,:3])
def report(M,sk,name='',fps=60.,pr=1):
    I=sk.i;o={}
    for s in 'lr':
        fa,h,hu=I(s+'radius'),I(s+'hand'),I(s+'humerus');ax=nz(sk.b[h]-sk.b[fa])
        q=rel(M,fa,h).as_quat();tw=np.degrees(2*np.arctan2(q[:,:3]@ax,q[:,3]));tw=(tw+180)%360-180
        d=np.einsum('nij,j->ni',M[:,h,:3,:3],ax);f=np.einsum('nij,j->ni',M[:,fa,:3,:3],ax);bend=np.degrees(np.arccos(np.clip((d*f).sum(1),-1,1)))
        sp=lambda a:np.degrees((R.from_matrix(M[1:,a,:3,:3])*R.from_matrix(M[:-1,a,:3,:3]).inv()).magnitude())
        rs=np.degrees((rel(M,fa,h)[1:]*rel(M,fa,h)[:-1].inv()).magnitude());X=I(s+'radiusX')
        o[s]=dict(bend95=np.percentile(bend,95),bendmax=bend.max(),twist95=np.percentile(abs(tw),95),twmax=abs(tw).max(),wrist_turn_max=rs.max(),wrist_at=int(rs.argmax()),wrist_turn99=np.percentile(rs,99),forearmX_max=sp(X).max(),upper_max=sp(hu).max(),upX=sp(I(s+'humerusX')).max())
        if pr:print(name.ljust(13),s,*['%s %d'%(k,round(float(v))) for k,v in o[s].items()])
    return o
if __name__=='__main__':
    from shotkeys import S as SH
    for n in SH:
        z=np.load(f'/tmp/vp/s_{n}_fit.npz');np.savez('/tmp/vp/tmp_fit.npz',**{k:z[k] for k in('J','g','u','sm','Rp','Rc','two')});zz,X,Y=bake('tmp','vader_kenobi',SH[n]['who']);report(X[0],model('vader_kenobi')[0],n+' V')
        report(Y[0],model(SH[n]['who'])[0],n+' other')
