# bsheet.py OUT step cols from to : solved blades (yellow) and seen ones (white) over close pictures of the men, to find the wrong ones
import sys,cv2,numpy as np,json
O,st,co,a,b=sys.argv[1],*map(int,sys.argv[2:6]);m=json.load(open(f'/tmp/vp/{O}.json'));z=np.load(f'{O}_cam.npz');c=cv2.VideoCapture(f"/tmp/moc/src/{m['take']}.mp4");c.set(1,m['a0']);LUT=(255*(np.arange(256)/255.)**.5).astype('u1');I=[]
for i in range(m['b0']-m['a0']+1):
    ok,im=c.read();f=m['a0']+i
    if f<a or f>b or (f-a)%st:continue
    if m['take'][0]=='f':im=cv2.LUT(im,LUT)
    p=z['uv'][i].reshape(-1,2);x0,x1=p[:,0].min()-170,p[:,0].max()+170;y1=p[:,1].max()+20;y0=p[:,1].min()-230;s=max(x1-x0,(y1-y0)*1.25);cx,cy=(x0+x1)/2,(y0+y1)/2;M=np.array([[520/s,0,260-cx*520/s],[0,520/s,208-cy*520/s]]);q=cv2.warpAffine(im,M,(520,416),flags=cv2.INTER_AREA);t=lambda v:tuple((M[:,:2]@v+M[:,2]).astype(int))
    for w,cl in((0,(0,255,255)),(1,(255,120,255))):
        if z['BC'][i,w]>.1:cv2.line(q,t(z['BS'][i,w]),t(z['BE'][i,w]),(255,255,255),1,cv2.LINE_AA)
        e=z['st'][i,w];cv2.line(q,t(e[0]),t(e[1]),cl,1,cv2.LINE_AA);cv2.circle(q,t(e[0]),3,cl,-1)
    cv2.putText(q,'%d  %.2f %.0f'%(f,1920/s*.271,0),(5,18),0,.55,(0,255,255),1);cv2.putText(q,'x%d y%d'%(x0*0+cx-s/2,cy-s*.4),(360,18),0,.4,(0,255,0),1);I.append(q)
I+=[I[0]*0]*(-len(I)%co);cv2.imwrite(f'{O}_b.jpg',np.vstack([np.hstack(I[k:k+co]) for k in range(0,len(I),co)]),[1,85]);print(len(I))
