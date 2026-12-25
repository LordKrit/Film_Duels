f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("		if (d.feinted)\n		{\n			perfect *= 0.25f;\n		}\n","		if (d.third >= 0 && d.ent[def] == d.hub)\n		{\n			// alone against two he is at his best, or it would be over at once\n			chance += 0.05f + 0.05f * s;\n			perfect += 0.05f + 0.06f * s;\n		}\n		if (d.feinted)\n		{\n			perfect *= 0.25f;\n		}\n")
open(f,'w',encoding='utf-8').write(s)
