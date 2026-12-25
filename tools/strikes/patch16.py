f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("		return !ps.dualSabers && ps.saber[0].numBlades == 2;","		return !ps.dualSabers && ps.saber[0].numBlades == 2 && ps.saber[0].blade[0].active && ps.saber[0].blade[1].active;")
r("		else if (ps.saber[0].type == SABER_SINGLE_MAUL)","		else if (ps.saber[0].type == SABER_SINGLE_MAUL || ps.saber[0].numBlades == 2)   // half a staff, or a staff with one blade lit")
r("		d.deck = DECK_STRIKES;\n		d.move = &m;","		d.deck = DECK_STRIKES;\n		for (const int n : d.ent)\n		{\n			if (const gentity_t* man = Ent(n))\n			{\n				LearnForm(man);                                                // his staff may have been cut meanwhile\n			}\n		}\n		d.move = &m;")
open(f,'w',encoding='utf-8').write(s)
