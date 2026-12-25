p='/tmp/b9/code/game/md_filmduel.cpp';s=open(p).read()
a="		{ MAUL, 4, { 2, 6, 3, 7 } },"
assert s.count(a)==1
s=s.replace(a,"""		// read off the duels at full speed: Anakin's charge at Dooku and Dooku's answer, Qui-Gon round the melting pit, Maul between the two of them
		{ ANAKIN, 4, { 0, 4, 7, 0 } }, { ANAKIN, 4, { 0, 3, 1, 5 } }, { DOOKU, 4, { 7, 4, 0, 5 } }, { DOOKU, 4, { 5, 1, 4, 7 } }, { QUIGON, 4, { 0, 7, 4, 1 } }, { QUIGON, 4, { 1, 5, 0, 4 } },
		{ OBIWAN, 4, { 5, 1, 4, 0 } }, { MAUL, 4, { 1, 5, 7, 3 } }, { MAUL, 4, { 4, 0, 5, 1 } },
"""+a);assert s.count("float works[32] = {};")==1;s=s.replace("float works[32] = {};","float works[64] = {};");open(p,'w').write(s)
