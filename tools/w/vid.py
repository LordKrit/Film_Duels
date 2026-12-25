import sys;from lib import *;from scipy.ndimage import gaussian_filter1d as gf
from solve2 import pos
G=GLA('../out/models/players/_humanoid/_humanoid.gla');A=cfg('../out/models/players/_humanoid/animation.cfg')
P=np.array([[float(x) for x in l.split()[1:]] for l in open('../out/ext_data/filmduel/rots_office.fdl') if l.startswith('p ')])
name,Y,a,b,step,W,H_=sys.argv[1],float(sys.argv[2]),*map(int,sys.argv[3:8]);skinM,skinP=(sys.argv[8:]+['robed','default'])[:2]
O=np.array([905.,415.,690.]);r=np.radians(Y);RY=np.array([[np.cos(r),-np.sin(r)],[np.sin(r),np.cos(r)]])
st=lambda xy:O[:2]+np.asarray(xy)@RY.T
N=len(P);mid=st((P[:,1:3]+P[:,5:7])/2);sep=np.linalg.norm(P[:,1:3]-P[:,5:7],axis=1)
m0=pos.mean(0);d=-(m0/np.linalg.norm(m0,axis=1,keepdims=True))@RY.T;d=gf(d,12,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)
dist=gf(112+.42*np.maximum(sep-40,0)*1.6,14);ctr=gf(mid,10,axis=0)
pose=[]
for w,an in enumerate(('BOTH_FILMDUEL1_MACE','BOTH_FILMDUEL1_PAL')):
    q=st(P[:,1+4*w:3+4*w]);yw=P[:,3+4*w]+Y;L=[]
    for i in range(N):
        k=A[an][0]+i;M=G.pose(k);bp=bpt(M);bd=bdr(M);t=np.radians(yw[i]+90);R_=np.array([[np.cos(t),-np.sin(t),0],[np.sin(t),np.cos(t),0],[0,0,1]]);L.append((q[i],yw[i],k,R_@bp+[q[i][0],q[i][1],O[2]],R_@bd))
    pose.append(L)
o=['size %d %d'%(W,H_)]+"""set r_ext_multisample 0
set r_threads 0
set r_smaa 1
set r_ssr 0
set r_cubeMappingBounces 0
set r_dlightMode 0
set r_cubeMapping 0
set r_shadowMapSize 1024
set r_picmip 0
set cl_renderer MovieDuels-RendMD-rend2
map duel_dotf
dt 33
vel 0 0 0""".splitlines()
i=a
for w,m in enumerate((('mace_film',skinM),('pal_film',skinP))):
    q,yw,k,bp,bd=pose[w][i];o.append('g2 %s %s %.2f %.2f %.2f %.2f %d'%(*m,*q,O[2],yw,k));o.append('saber %.2f %.2f %.2f %.3f %.3f %.3f 38 %s ep3'%(*bp,*bd,('purple','red')[w]))
def cam(i):
    e=ctr[i]+d[i]*dist[i];return 'cam %.2f %.2f %.2f 3.5 %.2f 64'%(e[0],e[1],O[2]+14,np.degrees(np.arctan2(*(-d[i])[::-1]))),e
o+=[cam(a)[0],'light %.1f %.1f %.1f 300 .75 .75 .85'%(*cam(a)[1],O[2]+60),'frames 20']
for i in range(a,b,step):
    for w in(0,1):q,yw,k,bp,bd=pose[w][i];o+=['pose %d %.2f %.2f %.2f %.2f %d'%(w,*q,O[2],yw,k),'swd %d %.2f %.2f %.2f %.4f %.4f %.4f 38'%(w,*bp,*bd)]
    c,e=cam(i);o+=[c,'shot vid/%s_%04d.ppm 1'%(name,i)]
open('/tmp/hx9/%s.txt'%name,'w').write('\n'.join(o)+'\n')
