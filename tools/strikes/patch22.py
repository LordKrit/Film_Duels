f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("				if (const int anim = AnimOf(t, d.waitPart, DECK_STRIKES); t->client->ps.legsAnim != anim || t->client->ps.torsoAnim != anim)\n				{\n					PlayClip(t, d.waitPart, f, 100,","""				for (const int n : d.ent)                                      // round them, not through them
				{
					vec3_t apart;
					VectorSubtract(to, Ent(n)->currentOrigin, apart);
					apart[2] = 0;
					if (const float l = VectorNormalize(apart); l < 38.0f)
					{
						VectorMA(to, 38.0f - l, apart, to);
					}
				}
				if (const int anim = AnimOf(t, d.waitPart, DECK_STRIKES); t->client->ps.legsAnim != anim || t->client->ps.torsoAnim != anim)
				{
					PlayClip(t, d.waitPart, f, 100,""")
open(f,'w',encoding='utf-8').write(s)
