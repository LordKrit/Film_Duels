p='/tmp/b9/code/game/md_filmduel.cpp';s=open(p).read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:90],s.count(a));s=s.replace(a,b)
r("		if (d.buttons[k] & BUTTON_BLOCK)\n		{\n			return side","		if (d.buttons[k] & BUTTON_BLOCK && level.time > d.hardTime)\n		{\n			return side")
r("ByMood(man, 0.36f, 0.12f, 0.34f, 0.02f, 0.46f)","ByMood(man, 0.50f, 0.20f, 0.48f, 0.03f, 0.62f)")
r("d.hardTime = level.time + Q_irand(1800, 4200);","d.hardTime = level.time + Q_irand(1200, 3200);")
r("Q_irand(0, 99) < 35 + static_cast<int>(30 * d.heat + 8 * Fury())","Q_irand(0, 99) < 42 + static_cast<int>(30 * d.heat + 10 * Fury())")
open(p,'w').write(s)
