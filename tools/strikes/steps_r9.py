import sys;sys.argv=['x'];import forge as f,json
P=f.sides();f.build(P);d=json.load(open('/tmp/vp/r9.json'));d['steps']=f.STEPS;json.dump(d,open('/tmp/vp/r9.json','w'));print(len(f.STEPS))
