f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
i=s.index("	void Turn(Duel& d)\n");j=s.index("	// is it time for the other one? from:")
turn=s[i:j];s=s[:i]+s[j:]
turn=turn.replace("	void Turn(Duel& d)","	// he does not snap round: the further he has to turn, the longer it takes\n	void Turn(Duel& d)")
r("	// play this piece from \"frame\" on.",turn+"	// play this piece from \"frame\" on.")
r("		d.startTime -= rest;\n","		d.startTime -= rest;\n		Turn(d);\n")
r("0.92f));\n		Turn(d);\n","0.92f));\n")
r("200, 1.1f);\n					Turn(d);\n","200, 1.1f);\n")
r("player ? 0.05f : (watched ? 0.10f : 0.16f) + 0.10f * Q_min(d.turns, 4)","player ? 0.05f : (watched ? 0.14f : 0.22f) + 0.13f * Q_min(d.turns, 4)")
open(f,'w',encoding='utf-8').write(s)
