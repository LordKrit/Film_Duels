# trk.sh take colA colB staff
cd /tmp/moc; L=$(grep "^$1|" takes.txt); IFS='|' read n f a l r m <<< "$L"
python3 - $1 <<'P'
import numpy as np,sys
z=np.load(f't/{sys.argv[1]}.npz');P=z['P']/1.;N=len(P);o=np.zeros((N,2,7),'f4');rh=P[:,:,[16,18,20],:2].mean(2)/2;lh=P[:,:,[15,17,19],:2].mean(2)/2
o[...,:2]=rh;o[...,2:4]=lh;o[...,4]=np.linalg.norm(P[:,:,[11,12],:2].mean(2)-P[:,:,[23,24],:2].mean(2),axis=-1)/2;o[...,5]=z['Q']>.5
from scipy.ndimage import median_filter;o[...,4]=median_filter(o[...,4],(15,1));o.tofile(f't/{sys.argv[1]}.bin');open('t/N','w').write(str(N))
P
ffmpeg -nostdin -loglevel error -ss $a -t $l -i "$f" -vf fps=$r,scale=960:540 -f rawvideo -pix_fmt rgb24 - | ./bl3 t/$1.bin $(cat t/N) $2 $3 $4 t/$1.bl
