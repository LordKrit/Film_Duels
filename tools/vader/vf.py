import zipfile,struct,numpy as np,zlib,re,sys
N='zzz_zz_zz_zz_zz_film_duels_vader.pk3';A=zipfile.ZipFile('/mnt/user-data/uploads/MD_FilmDuels/'+N);B=zipfile.ZipFile('/tmp/g4/MD_FilmDuels/'+N);print('same names',A.namelist()==B.namelist())
def g(d):
    n,of,nb,op,os_,oe=struct.unpack_from('<iiiiii',d,76);r=np.frombuffer(d,'u1',n*nb*3,of).reshape(-1,3).astype('u4');return n,nb,(r[:,0]|r[:,1]<<8|r[:,2]<<16).reshape(n,nb),np.frombuffer(d,'V14',(oe-op)//14,op),d[:76],d[100:of]
for f in A.namelist():
    a,b=A.read(f),B.read(f)
    if not f.endswith('.gla'):print(f,'same',a==b);continue
    c=A.read(f.rsplit('/',1)[0]+'/animation.cfg').decode('latin1');s=int(re.search(r'BOTH_VADER_ONE\s+(\d+)',c)[1]);x,y=g(a),g(b);k=np.ones(x[0],bool);k[s:s+32870]=0;ok=True
    for q in range(0,x[0],40000):
        i=np.arange(q,min(q+40000,x[0]));i=i[k[i]]
        if len(i):ok&=bool((x[3][x[2][i]]==y[3][y[2][i]]).all())
    d=zlib.decompress(open(f'/tmp/fg/clips/{x[1]}.vfc','rb').read());_,nb,n,kk,_=struct.unpack_from('<4s4i',d);o=20+116*nb;p=np.frombuffer(d,'V14',kk,o);ix=np.frombuffer(d,'<u4',n*nb,o+14*kk).reshape(n,nb);print(f.split('/')[-2],'frames',x[0],y[0],'old frames all the same',ok,'| new Vader frames right',bool((y[3][y[2][s:s+32870]]==p[ix]).all()),'| header same',x[4]==y[4],x[5]==y[5],'pool',len(x[3]),len(y[3]),'size',len(a),len(b))
