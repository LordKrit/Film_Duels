f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("				yaw[k] = LerpAngle(d.fromYaw[k], yaw[k], t * t * (3.0f - 2.0f * t));      // the hips","				yaw[k] += d.turnBy[k] * (1.0f - t * t * (3.0f - 2.0f * t));                // the hips")
r("		float fromYaw[2] = { 0, 0 };\n","		float fromYaw[2] = { 0, 0 }, turnBy[2] = { 0, 0 };\n")
r("			most = Q_max(most, fabsf(AngleNormalize180(to - d.fromYaw[k])));","			d.turnBy[k] = AngleNormalize180(d.fromYaw[k] - to);\n			most = Q_max(most, fabsf(d.turnBy[k]));")
open(f,'w',encoding='utf-8').write(s)
