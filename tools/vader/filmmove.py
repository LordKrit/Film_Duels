# filmmove.py: the film, the captured motion on the model, and the game move that grew out of it, all at the same moment
import sys;from capview import *;from setshow import V,O,cam;import mesh5 as M5
from PIL import Image,ImageDraw,ImageFont
fo=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
from shotkeys import S as SK_
def lab(im,Q):
    p=Image.fromarray(im[...,::-1]);d=ImageDraw.Draw(p)
    for x,y,t,s in Q:d.text((x,y),t,font=fo(s),fill=(228,228,228))
    return np.array(p)[...,::-1]
def filmpic(cap,q,d,f,W,H):
    cap.set(1,int(round(f)));im=cap.read()[1]
    m=np.array(d['M'][min(d['M'],key=lambda k:abs(k-f))],float);ks=sorted(d['M']);A=np.array([d['M'][k] for k in ks],float);m=np.array([np.interp(f,ks,A[:,0]),np.interp(f,ks,A[:,1])]);s,x0,y0=d['T'];tr=d['tr'] if not isinstance(d['tr'],dict) else np.mean(list(d['tr'].values()));w=tr*5.2*s;cx=x0+(m[0]+d['side']*tr*.8)*s;cy=y0+(m[1]+tr*.35)*s;k=W/w
    k=max(k,W/im.shape[1],H/im.shape[0]);cx=np.clip(cx,W/2/k,im.shape[1]-W/2/k);cy=np.clip(cy,H/2/k,im.shape[0]-H/2/k);return cv2.warpAffine(im,np.float32([[k,0,W/2-cx*k],[0,k,H/2-cy*k]]),(W,H),flags=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC)
def one(name,w,a,t,i,Ln,title,pp,W=960,H=720):
    q=L[name];q0=dict(q);d=CL_.N[name];n=t-a;fr_=np.concatenate([np.zeros(8),np.arange(0,n+.01,.5),np.full(10,n)]);g=a+fr_;ft=np.interp(i+fr_/n*Ln,np.arange(len(q['t'])),q['t']);cap=cv2.VideoCapture(f'/home/claude/v/c/{d["clip"]}.mp4')
    X,Y=V(w),O(1-w);sg=-1 if (w==0)==(d['side']>0) else 1
    def at(Z):
        k=np.floor(g).astype(int);k2=np.minimum(k+1,t);b=(g-k)[:,None];M=Z[0][k]*(1-b[...,None,None])+Z[0][k2]*b[...,None,None];return M,Z[1][k]*(1-b)+Z[1][k2]*b,nz(Z[2][k]*(1-b)+Z[2][k2]*b)
    A,B=at(X),at(Y);cs=np.array([cam(int(x),90*sg,0,118) for x in g]);cs=gf(cs,3,axis=0,mode='nearest');c=lambda Z,o:np.concatenate([Z[1],Z[2],np.tile(np.array(CL[o],float),(len(g),1))],1);scene('/tmp/fg/m/fm.bin','vader_kenobi','Obiwan_Exile',cs,c(A,'red'),c(B,'blue'),A[0].astype('f4'),B[0].astype('f4'))
    r=subprocess.run(['/tmp/fg/mesh_s','/tmp/fg/m/fm.bin',str(W),str(H)],stdout=subprocess.PIPE).stdout;I=np.frombuffer(r,'u1').reshape(len(g),H,W,3)[...,::-1];P=[]
    for j in range(len(g)):
        s=np.hstack([filmpic(cap,q,d,ft[j],W,H),I[j]]);c_=np.full((1080,1920,3),(20,18,17),'u1');c_[150:150+H]=s;P.append(lab(c_,[(40,60,title,30),(40,890,'Film',24),(1000,890,'His move in the game now',24)]))
    for k in(1,2,1,2):
        for p in P:
            for _ in range(k):pp.stdin.write(p.tobytes())
    return P
if __name__=='__main__':
    out,still_=sys.argv[1:3];TT=dict(wheel38='Obi-Wan and Vader, scene 38: the wheel from the shoulder',hammer='Obi-Wan Kenobi, part 3: the blade is lifted past the helmet and dropped',low='Obi-Wan Kenobi: from low into the next cut',across='Scene 38: the cut across')
    G=[]
    for w in(0,1):
        lg=pickle.load(open(f'/tmp/vs/mesh_{w}.pkl','rb'))[1];G+=[(x[6],w)+x for x in lg if x[0] in('strike','sidel','sider','stepl','stepr','riposte')]
    G.sort(key=lambda x:x[0]);pp=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','60','-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE);S=[]
    for nm,c in(('hammer',2),('wheel38',4),('low',1)):
        seen=set()
        for co,w,k,name,i,Ln,a,t,_ in G:
            if name!=nm or (w,i//6) in seen or len(seen)>=c:continue
            seen.add((w,i//6));print(nm,w,k,a,t,round(co,1));P=one(name,w,a,t,i,Ln,TT[nm],pp);S.append(np.hstack([cv2.resize(P[int(j)][150:870],(480,180)) for j in np.linspace(8,len(P)-11,4)]))
    pp.stdin.close();pp.wait();cv2.imwrite(still_,np.vstack(S))
