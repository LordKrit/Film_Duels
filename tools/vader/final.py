import sys;from sfilm import *
TI=dict(guard='The Empire Strikes Back: raising the guard',wheel='The Empire Strikes Back: hold, exchange, wheel, back to guard',press='The Empire Strikes Back: one arm holds Luke down',hold='Obi-Wan Kenobi, part 3: one arm drives him back',answer='Obi-Wan Kenobi, part 6: short two-handed answers',heavy='SC 38 Reimagined: both hands, heavy blows from above')
n=sys.argv[1];F=ImgF=None
from PIL import Image,ImageDraw,ImageFont
ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30);fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
def lab(im,L):
    p=Image.fromarray(im[...,::-1]);d=ImageDraw.Draw(p)
    for x,y,t,f in L:d.text((x,y),t,font=f,fill=(225,225,225))
    return np.array(p)[...,::-1]
pp=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','24','-i','-','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',f'x_{n}.mp4'],stdin=subprocess.PIPE)
O=go(n,'')
bg=np.full((1080,1920,3),(20,18,17),np.uint8);h=O[0].shape[0];y=(1080-h)//2+10;bg=lab(bg,[(40,60,TI[n],ft),(40,y+h+18,'Film',fs),(1000,y+h+18,'Your models',fs)])
def put(o,k=1):
    c=bg.copy();c[y:y+h]=o
    for _ in range(k):pp.stdin.write(c.tobytes())
for o in O:put(o)
put(O[-1],8);[put(o,2) for o in O];put(O[-1],8)
q=SH[n]
if n in('hold','answer','heavy'):
  for i,o in enumerate(go(n,'',free=dict(hold=80).get(n,62),half=1)):pp.stdin.write(lab(cv2.resize(o,(1920,1080),interpolation=cv2.INTER_CUBIC),[(40,1010,'Same moment, other side, half speed',fs)]).tobytes())
pp.stdin.close();pp.wait();print(n,len(O))
