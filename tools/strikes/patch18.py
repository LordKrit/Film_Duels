f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("Distance(at, t->currentOrigin) > 62.0f","Distance(at, t->currentOrigin) > 78.0f")
r("!Roll(0.55f)))\n		{\n			return;\n		}\n		const float left","!Roll(0.75f)))\n		{\n			return;\n		}\n		const float left")
r("Q_irand(1500, 4000);","Q_irand(900, 2600);\n			d.twinBlend = Q_max(260, static_cast<int>(left * 850.0f));")
r("		bool twinHit = false;\n","		bool twinHit = false;\n		int twinBlend = 260;\n")
r("(level.time - d.twinStart) / 260.0f)","(level.time - d.twinStart) / static_cast<float>(d.twinBlend))")
r("					d.twinRate = 1.1f;\n","					d.twinRate = 1.1f;\n					d.twinBlend = 200;\n")
open(f,'w',encoding='utf-8').write(s)
