import numpy as np
Z=np.load('fused.npz');F=Z['F'];W=Z['W'];C=Z['C'];P=Z['P']
def inv(R):
    m=np.zeros(len(F),bool)
    for a,b in R:m[(F>=a)&(F<=b)]=1
    return m
BAD=[inv([(538,562),(604,623),(886,898),(938,950),(964,1003),(1005,1012),(1064,1086),(1284,1290),(1398,1403),(1411,1430),(1448,1506),(1514,1533)]),
     inv([(373,382),(411,437),(480,484),(534,553),(641,656),(705,722),(805,849),(938,959),(964,1004),(1013,1032),(1042,1048),(1066,1105),(1109,1123),(1142,1181),(1336,1346),(1398,1403),(1411,1424),(1436,1449),(1466,1484),(1494,1533)])]
def vec(w,a,b):
    v=W[w][:,a]-W[w][:,b];return np.stack([v[:,0],v[:,2],-v[:,1]],-1)
def yaw(v):return np.degrees(np.arctan2(-v[:,0],v[:,1]))
if __name__=='__main__':
    for w in(0,1):
        s=yaw(vec(w,11,12));h=yaw(vec(w,23,24));up=vec(w,[11,12],[23,24]).mean(1) if 0 else ((W[w][:,11]+W[w][:,12])-(W[w][:,23]+W[w][:,24]))
        lean=np.degrees(np.arctan2(up[:,0],-up[:,1]));z=np.degrees(np.arctan2(up[:,2],-up[:,1]))
        print('MS'[w]);print(' '.join(f"{f}:{'x' if BAD[w][i] else ''}{s[i]:.0f}/{h[i]:.0f}|{lean[i]:.0f},{z[i]:.0f}" for i,f in enumerate(F) if i%6==2))
