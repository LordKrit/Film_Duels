import cv2,sys,numpy as np
d,s,e,st,cols,w,out=sys.argv[1],*map(int,sys.argv[2:7]),sys.argv[7]
r=[];row=[]
for i in range(s,e,st):
    m=cv2.imread(f'/tmp/duel/{d}/{i:04d}.jpg')
    if m is None: break
    m=cv2.resize(m,(w,w*m.shape[0]//m.shape[1]),interpolation=cv2.INTER_AREA)
    cv2.putText(m,str(i),(4,16),0,.5,(0,255,255),1,cv2.LINE_AA);row.append(m)
    if len(row)==cols: r.append(np.hstack(row));row=[]
if row:
    row+= [np.zeros_like(row[0])]*(cols-len(row)); r.append(np.hstack(row))
cv2.imwrite(out,np.vstack(r),[1,85])
