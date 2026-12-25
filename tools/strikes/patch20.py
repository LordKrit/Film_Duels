f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("		if (strikes && StrikeStep(d, e, before, now) != GOES_ON)\n		{\n","		if (strikes && StrikeStep(d, e, before, now) != GOES_ON)\n		{\n			if (d.on && d.third >= 0)\n			{\n				ThirdStep(d);\n			}\n")
r("		int twinBlend = 260;\n","		int twinBlend = 260;\n		float twinTurn = 1000;\n")
r("			d.twinYaw = yaw;\n","			d.twinYaw = yaw;\n			d.twinTurn = 1000;\n")
r("					d.twinBlend = 200;\n","					d.twinBlend = 200;\n					d.twinTurn = 1000;\n")
r("				Walk(t, to, LerpAngle(d.waitFromYaw, p.yaw + d.twinYaw, ease));","				if (d.twinTurn > 900.0f)\n				{\n					d.twinTurn = AngleNormalize180(d.waitFromYaw - p.yaw - d.twinYaw);\n				}\n				Walk(t, to, p.yaw + d.twinYaw + d.twinTurn * (1.0f - ease));")
open(f,'w',encoding='utf-8').write(s)
