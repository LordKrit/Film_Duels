f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("			const int held = level.time - d.startTime;\n","			const int held = level.time - d.startTime;\n			if (d.third >= 0 && held > 650 && Changes(d, e, -1, att, true))\n			{\n				return CHANGED;                                                    // nobody can hold a lock while the other one comes for him\n			}\n")
r("(watched ? 0.14f : 0.22f) + 0.13f","(watched ? 0.18f : 0.28f) + 0.14f")
open(f,'w',encoding='utf-8').write(s)
