import sys;from lib import *
G=GLA('../out/models/players/_humanoid/_humanoid.gla');A=cfg('../out/models/players/_humanoid/animation.cfg')
P=[l.split() for l in open('../out/ext_data/filmduel/rots_office.fdl') if l.startswith('p ')];P=np.array([[float(x) for x in l[1:]] for l in P])
O=np.array([905.,415.,690.]);Y=float(sys.argv[3]) if len(sys.argv)>3 else 60.
def st(x,y):r=np.radians(Y);return O[:2]+[x*np.cos(r)-y*np.sin(r),x*np.sin(r)+y*np.cos(r)]
fr=[int(x) for x in sys.argv[2].split(',')];o="""size 640 460
set r_ext_multisample 0
set r_threads 0
set r_smaa 0
set r_ssr 0
set r_cubeMappingBounces 0
set r_dlightMode 0
set r_cubeMapping 0
set r_shadowMapSize 1024
set r_picmip 1
set cl_renderer MovieDuels-RendMD-rend2
map duel_dotf
dt 16
vel 0 0 0
""".splitlines()
for n,f in enumerate(fr):
    if n:o.append('clear')
    i=f-373;p=P[i];mid=st((p[1]+p[5])/2,(p[2]+p[6])/2)
    for w,(mdl,an) in enumerate((('mace_film','BOTH_FILMDUEL1_MACE'),('PL_PalpatineChancellor','BOTH_FILMDUEL1_PAL'))):
        x,y,ya,_=p[1+4*w:5+4*w];q=st(x,y);yw=ya+Y;k=A[an][0]+i;o.append('g2 %s default %.2f %.2f %.2f %.2f %d'%(mdl,q[0],q[1],O[2],yw,k))
        M=G.pose(k);bp=bpt(M);bd=bdr(M);r=np.radians(yw+90);R_=np.array([[np.cos(r),-np.sin(r),0],[np.sin(r),np.cos(r),0],[0,0,1]]);b=R_@bp+[q[0],q[1],O[2]];d=R_@bd
        o.append('saber %.2f %.2f %.2f %.3f %.3f %.3f 38 %s ep3'%(*b,*d,('purple','red')[w]))
    ax=np.arctan2(*(st(p[5],p[6])-st(p[1],p[2]))[::-1]);c=ax-np.pi/2;e=mid+np.array([np.cos(c),np.sin(c)])*112;o.append('cam %.1f %.1f %.1f 4 %.1f 58'%(e[0],e[1],O[2]+18,np.degrees(c)+180));o.append('light %.1f %.1f %.1f 260 .8 .8 .9'%(e[0],e[1],O[2]+50))
    o+=['frames 24','shot %s_%d.ppm 3'%(sys.argv[1],n)]
open('/tmp/hx9/%s.txt'%sys.argv[1],'w').write('\n'.join(o)+'\n')
