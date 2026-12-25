p='/tmp/b9/code/game/md_filmduel.cpp';s=open(p).read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:90],s.count(a));s=s.replace(a,b)
r("			if (d.third >= 0 && held > 650 && Changes(d, e, -1, att, true))\n","""			if (d.third >= 0 && held > 550 && g_filmFalls->integer)
			{
				// the other one is coming: the man in the middle has to get out of it now
				const int h = d.ent[0] == d.hub ? 0 : 1;
				if ((npc(h) || asked(900) == h) && level.time > d.hardTime && Roll(npc(h) ? 0.12f : 1.0f) && Hard(d, Breakout(e[h]), h, att, 120, 1.08f))
				{
					return CHANGED;
				}
			}
			if (d.third >= 0 && held > 1100 && Changes(d, e, -1, att, true))
""")
open(p,'w').write(s)
