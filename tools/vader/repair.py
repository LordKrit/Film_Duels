# repair.py ROLE: solve, find frames where the wrist is asked too much, give the blade a nearby direction, solve again
import sys,os;import comfort as CF,vset as V,numpy as np;from comfort import nz,KU;from touchfit import cone,pens
w=int(sys.argv[1]);CF.FINE=False
con=V.con(w)
def local(v):C=v['Rc'];sm=v['sm'];return np.einsum('nji,nj->ni',C,v['g']-sm),np.einsum('nji,nj->ni',C,v['u'])
REP=None;acc={}
from scipy.spatial.transform import Rotation as R_
for rd in range(4):
    V.solve(w,900,REP);v=dict(np.load(f'/tmp/vs/v{w}.npz'));g,u=local(v);p=pens(g,u);tb=set(v['tb'].tolist());bad=np.flatnonzero(p[:,0]>(3.5 if rd<2 else 3.0));print('round',rd,'role',w,'frames over the limit',len(bad),'of them styled',int((v['sty'][bad]>.5).sum()),'worst',np.sort(p[:,0])[-5:].round(1),flush=True)
    if rd==3 or not len(bad):break
    for i in bad:
        U=cone(u[i],45,(15,30,45),8);piv=0.
        if i in con:piv=float(np.clip((con[i]-v['g'][i])@v['u'][i],.1,.9))
        G=g[i]+u[i]*piv-U*piv;q=pens(G,U);an=np.degrees(np.arccos(np.clip(U@u[i],-1,1)));c=q[:,0]+(an/26)**2*.7;j=c.argmin();C=v['Rc'][i];acc[int(i)]=(C@G[j]+v['sm'][i],C@U[j])
    ks=sorted(acc);REP=(ks,[acc[k][0] for k in ks],[acc[k][1] for k in ks])
V.tips(w)
