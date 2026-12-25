# fv.sh A B sA sB from to step cols out ; with frame labels
cd /tmp/fg; ./fv $1 $2 $3 $4 $5 $6 $7 /tmp/fg/o.ppm $8
python3 - "$@" <<'P'
import cv2,sys
a=sys.argv;im=cv2.imread('/tmp/fg/o.ppm');f,t,s,c=[int(x) for x in a[5:9]];B=[l.split() for l in open(f'/tmp/fg/raw/{a[1]}.txt')]
for q,i in enumerate(range(f,t+1,s)):
    b=[x for x in B if int(x[3])<i<=int(x[4])] or B[:1];b=b[0];cv2.putText(im,f"{i} {b[0]}{b[1]} a{b[2]} {i-int(b[4])}",((q%c)*660+4,(q//c)*300+16),0,.5,(0,255,255),1,cv2.LINE_AA)
cv2.imwrite(a[9],im,[1,86])
P
