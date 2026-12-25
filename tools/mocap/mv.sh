# mv.sh fit take from to staffB label out
cd /tmp/moc
python3 - $1 $2 $3 $4 $5 "$6" <<'P'
import numpy as np,cv2,sys,subprocess
F,T,a,b,st,lab=sys.argv[1:7];a=int(a);b=int(b);z=np.load(f't/{F}_fit.npz');a0=int(z['a0']);n=len(z['g']);k=np.stack([z['J'].reshape(n,2,-1)[:,:,:0]]) 
A=np.concatenate([z['J'].reshape(n,2,-1),z['g'],z['u'],z['sm'],z['Rc'][...,2],-z['Rc'][...,1]],2).astype('<f4');A.tofile(f'/tmp/fg/raw/{F}.raw')
subprocess.run(['/tmp/fg/fv',F,F,'0',st,str(a-a0),str(b-a0),'1','/tmp/moc/x.ppm','1'],check=True)
f=open('/tmp/moc/x.ppm','rb');f.readline();f.readline();f.readline()
L=[l.strip().split('|') for l in open('takes.txt') if l.startswith(T+'|')][0];p=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-ss',str(float(L[2])+a/30),'-t',str((b-a+1)/30),'-i',L[1],'-vf','fps=30,scale=640:360','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
o=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1300x360','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',f'/tmp/moc/mv_{F}.mp4'],stdin=subprocess.PIPE)
E_=[(0,1),(0,2),(2,4),(1,3),(3,5),(0,6),(1,7),(6,7),(6,8),(8,10),(7,9),(9,11),(10,12),(11,13)];uv=z['uv']/3;S=z['st']/3
for i in range(a,b+1):
    q=p.stdout.read(640*360*3);r=f.read(660*300*3)
    if len(q)<640*360*3 or len(r)<660*300*3:break
    im=np.frombuffer(q,np.uint8).reshape(360,640,3).copy();v=np.frombuffer(r,np.uint8).reshape(300,660,3)[:,:,::-1]
    for w,c in((0,(230,150,70)),(1,(70,140,235))):
        for x,y in E_:cv2.line(im,tuple(uv[i-a0,w,x].astype(int)),tuple(uv[i-a0,w,y].astype(int)),c,2,cv2.LINE_AA)
    fr=np.full((360,1300,3),26,np.uint8);fr[:,:640]=im;fr[30:330,640:]=v;cv2.putText(fr,lab,(652,20),0,.5,(235,235,235),1,cv2.LINE_AA);o.stdin.write(fr.tobytes())
o.stdin.close();o.wait()
P
