import numpy as np,sys,subprocess
from scipy.ndimage import gaussian_filter1d as gf
from scipy.signal import butter,sosfilt,find_peaks
T=sys.argv[1];L=[l.strip().split('|') for l in open('takes.txt') if l.startswith(T+'|')][0]
a=np.frombuffer(subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-ss',L[2],'-t',L[3],'-i',L[1],'-ac','1','-ar','16000','-f','f32le','-'],stdout=subprocess.PIPE).stdout,'f4')
FP=float(L[4]);B=np.fromfile(f't/{T}.bl','f4').reshape(-1,2,10);N=len(B);P=np.load(f't/{T}.npz')['P'];tor=np.linalg.norm(P[:,0,[11,12],:2].mean(1)-P[:,0,[23,24],:2].mean(1),axis=-1)
s=sosfilt(butter(4,[1500,6000],'band',fs=16000,output='sos'),a);e=np.sqrt(gf(s**2,40));on=np.maximum(gf(e,20)-np.roll(gf(e,60),240),0)
fr=np.array([on[int(i*16000/FP):int((i+1)*16000/FP)].max() if int(i*16000/FP)<len(on) else 0 for i in range(N)]);fr/=np.percentile(fr,99)
def sd(p1,p2,q1,q2):
    x=np.linspace(0,1,24)[:,None];A=p1+(p2-p1)*x;C=q1+(q2-q1)*x;return np.linalg.norm(A[:,None]-C[None],axis=-1).min()
D=np.full(N,9.)
for i in range(N):
    if B[i,0,4]>0 and B[i,1,4]>0:
        D[i]=sd(B[i,0,:2],B[i,0,2:4],B[i,1,:2],B[i,1,2:4])/tor[i]
        if B[i,1,8]>0:D[i]=min(D[i],sd(B[i,0,:2],B[i,0,2:4],B[i,1,6:8],B[i,1,8:10])/tor[i])
pk,_=find_peaks(fr,height=.18,distance=6);out=[]
for p in pk:
    d=D[max(0,p-2):p+3].min();out.append((int(p),round(float(fr[p]),2),round(float(d),2)))
print(T,len(out));print(' '.join('%d:%.2f/%.2f'%o for o in out))
