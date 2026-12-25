import cv2,json,subprocess,numpy as np
from PIL import ImageFont,ImageDraw,Image
D=json.load(open('/tmp/hx9/n1.json'));F=D['F'];nf=D['nf'];fo=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34);fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
OUT='/mnt/user-data/outputs/fd/New strikes.mp4'
p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','30','-i','-','-c:v','libx264','-crf','17','-preset','fast','-maxrate','9M','-bufsize','18M','-pix_fmt','yuv420p','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
cache={};n=0
def text(items):
    k=str(items)
    if k not in cache:
        I=Image.new('RGBA',(1280,720));d=ImageDraw.Draw(I)
        for x,y,t,f,c in items:d.text((x,y),t,font=f,fill=c,stroke_width=3,stroke_fill=(0,0,0))
        cache[k]=np.array(I)
    return cache[k]
def put(im,items):
    a=text(items);y=np.where(a[...,3].any(1))[0];s=slice(y[0],y[-1]+1);m=a[s,:,3:].astype('f4')/255;im[s]=(im[s]*(1-m)+a[s,:,:3]*m).astype('u1')
def out(im,k=1):
    global n
    for _ in range(k):p.stdin.write(im.tobytes());n+=1
def card(a,b,k):
    im=np.full((720,1280,3),14,'u1');put(im,[(90,300,a,fo,(255,255,255)),(90,356,b,fs,(190,190,200))]);out(im,k)
def fr(i):return cv2.cvtColor(cv2.resize(cv2.imread(f'/tmp/hx9/vid/n1_{i:04d}.ppm'),(1280,720),interpolation=cv2.INTER_CUBIC),cv2.COLOR_BGR2RGB)
for i in range(nf):
    im=fr(i)
    if i>=nf-12:im=cv2.convertScaleAbs(im,alpha=(nf-1-i)/12)
    if i<8:im=cv2.convertScaleAbs(im,alpha=(i+1)/8)
    out(im)
card('The eight strikes','One for every direction key. First parried, then landing.',60)
for i in range(nf,len(F)):
    f=F[i];im=fr(i);land=f['seg'][0]=='h';it=[(40,618,f['lab'][0],fo,(215,175,255)),(40,664,f['lab'][1],fs,(235,235,240))]
    if f['touch']>=0:it.append((1090,630,'lands' if land else 'parried',fs,(255,215,120) if land else (200,230,255)))
    put(im,it);out(im)
p.stdin.close();print('exit',p.wait(),n,n/30)
