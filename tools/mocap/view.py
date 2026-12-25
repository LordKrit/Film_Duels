import numpy as np,cv2,sys,subprocess
T=sys.argv[1];fr=[int(x) for x in sys.argv[2].split(',')] if ',' in sys.argv[2] else list(range(*[int(x) for x in sys.argv[2].split(':')]))
L=[l.strip().split('|') for l in open('/tmp/moc/takes.txt') if l.startswith(T+'|')][0];z=np.load(f't/{T}.npz');P=z['P'];B=np.fromfile(f't/{T}.bl','f4').reshape(-1,2,10);out=[]
p=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-ss',L[2],'-t',L[3],'-i',L[1],'-vf',f'fps={L[4]},scale=640:360','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE);i=0
E_=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28)]
while True:
    b=p.stdout.read(640*360*3)
    if len(b)<640*360*3 or i>max(fr):break
    if i in fr and i<len(B):
        im=np.frombuffer(b,np.uint8).reshape(360,640,3).copy()
        for w,c in((0,(255,200,0)),(1,(0,220,255))):
            for x,y in E_:cv2.line(im,tuple((P[i,w,x,:2]/3).astype(int)),tuple((P[i,w,y,:2]/3).astype(int)),c if x%2 or x==12 else tuple(int(v*.5) for v in c),2,cv2.LINE_AA)
            q=B[i,w]/3
            if B[i,w,4]>0:
                cv2.line(im,(int(q[0]),int(q[1])),(int(q[2]),int(q[3])),(80,255,80) if w==0 else (255,80,255),3)
                if B[i,w,8]>0:cv2.line(im,(int(q[6]),int(q[7])),(int(q[8]),int(q[9])),(255,255,255),3)
        cv2.putText(im,str(i),(6,24),0,.8,(255,255,255),2);out.append(cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA))
    i+=1
while len(out)%4:out.append(out[-1]*0)
cv2.imwrite(sys.argv[3],np.vstack([np.hstack(out[i:i+4]) for i in range(0,len(out),4)]),[1,85])
