# caps.py NAME LOG T0 T1 ... : adds the names of the hard moves to a film made by demo9
import sys,re,pickle;exec(open('/tmp/simt/pick12.py').read().split('L=int')[0])
NMS=dict(fa1='stunt test, Anakin charges',fa2='stunt test, he turns him round',fa3='stunt test, blades down',fb1='stunt test, the leaping turn',fb2='stunt test, high and low',fc1='stunt test, over their heads',fm1='The Phantom Menace, Maul and Obi-Wan',fq1='The Phantom Menace, Maul and Qui-Gon',fq2='The Phantom Menace, at the edge',lk='boot out of the lock',lp='fists out of the lock',lo='open hand out of the lock',ls='under the blades, his leg away',lb='the shoulder out of the lock',lm='staff in the face, and the boot',lh='head and heel out of the lock',gk='kick to the floor',gs='spinning kick',gp='Force, off his feet',js='leap',jh='leap, it cuts',tnl='turning strike',tnr='turning strike',jtl='turning leap',jtr='turning leap',bol='guard beaten open',bor='guard beaten open',fl='fight on the floor',stance='back into the stance')
sc=pickle.load(open('/tmp/hx9/%s.pkl'%sys.argv[1],'rb'))
for s,(f,a,b) in zip(sc,zip(*[iter(sys.argv[2:])]*3)):
    a=int(a);c=[]
    for l in open('/tmp/simt/'+f,errors='replace'):
        w=l.split()
        if w and w[0]=='A' and a-1200<int(w[2])<int(b):
            fr=float(w[3]);q=[x for x in st if x<=fr<x+N]
            for x0,z,n in H+[(x,y,'stance') for x,y in ST]:
                if q and x0-1<=fr-q[0]<z:
                    t=(int(w[2])-a)/1000.
                    if not c or c[-1][2]!=NMS[n] or t-c[-1][0]>2.5:c.append((max(t,0),t+1.9,NMS[n]))
    for i in range(len(c)-1):c[i]=(c[i][0],min(c[i][1],c[i+1][0]),c[i][2])
    s['cap']=c;print(s['who'],[(round(x[0],1),x[2]) for x in c])
pickle.dump(sc,open('/tmp/hx9/%s.pkl'%sys.argv[1],'wb'))
