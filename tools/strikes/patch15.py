f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("				d.lockFrame = m.from + (m.last - m.from) * 0.5f;\n","				d.lockFrame = m.from + (m.last - m.from) * 0.5f;\n				d.turnTime = 0;\n")
r("	constexpr int LINES = 8; ","	// the man with the staff strikes in front of him, and the other end stops the one behind him: which strike of the\n	// second man (out of the guard) meets it there, and where he has to stand for it\n	struct Twin { int touch, line; float x, y, yaw; };\n	constexpr int LINES = 8; ")
r("		std::vector<Move> tumbles;","		std::vector<Twin> twins;\n		std::vector<Move> tumbles;")
r("			else if (sscanf(line.c_str(), \"push %d %d\", &f, &a) == 2)","			else if (Twin t = {}; sscanf(line.c_str(), \"twin %d %d %f %f %f\", &t.touch, &t.line, &t.x, &t.y, &t.yaw) == 5)\n			{\n				if (t.line >= 0 && t.line < LINES)\n				{\n					film.twins.push_back(t);\n				}\n			}\n			else if (sscanf(line.c_str(), \"push %d %d\", &f, &a) == 2)")
r("		int turns = 0;                       // touches since","		const Move* twin = nullptr;          // he strikes together with his friend, into the other end of the staff\n		int twinStart = 0;\n		float twinFrame = 0, twinRate = 1.0f, twinYaw = 0;\n		vec3_t twinStage = { 0, 0, 0 };\n		bool twinHit = false;\n		const Move* twinWith = nullptr;\n		int twinTime = 0;                    // not every time\n		int turns = 0;                       // touches since")
r("		d.third = -1;\n		d.wait = nullptr;\n	}\n\n	void Finish","		d.third = -1;\n		d.wait = d.twin = nullptr;\n	}\n\n	void Finish")
r("		if (!t || !d.wait || t->health <= 0)\n","		if (!t || !d.wait || d.twin || t->health <= 0)\n")
r("		d.startTime -= rest;\n		Turn(d);\n","		d.startTime -= rest;\n		Turn(d);\n		if (phase == Duel::SWING && d.third >= 0 && !d.twin && d.ent[m.part] == d.hub)\n		{\n			TryTwin(d);\n		}\n")
r("			if (d.hold > 0 && !d.settled && now >= m.touch - 5)","			if (d.hold > 0 && !d.twin && !d.settled && now >= m.touch - 5)")
r("	// play this piece from \"frame\" on.","""	// both at once: the one in front parries, the one behind strikes into the other end of the staff
	void TryTwin(Duel& d)
	{
		gentity_t* t = Ent(d.third);
		const gentity_t* hub = Ent(d.hub);
		if (!t || !hub || !d.wait || t->health <= 0 || formNow[d.hub] != FORM_STAFF || level.time < d.twinTime)
		{
			return;
		}
		const bool asks = t->s.number == 0 && d.thirdAsk && level.time - d.thirdAsk < 900;
		if (!asks && (t->s.number == 0 || !Roll(0.55f)))
		{
			return;
		}
		const float left = (d.move->touch - d.startFrame) / (FILM_FPS * d.rate) - (level.time - d.startTime) * 0.001f;
		if (left < 0.22f || left > 0.75f)
		{
			return;
		}
		const FilmData& film = decks[DECK_STRIKES];
		for (const Twin& w : film.twins)
		{
			if (w.touch != d.move->touch)
			{
				continue;
			}
			const Move* m = FindStrike(-1, w.line, 0);
			if (!m)
			{
				return;
			}
			vec3_t stage, at;
			OnStage(d, w.x, w.y, stage);
			const float yaw = d.stageYaw + w.yaw, r = DEG2RAD(yaw), c = cosf(r), s = sinf(r);
			const FilmPoint p = PathAt(m->part, static_cast<float>(m->touch), DECK_STRIKES);
			at[0] = stage[0] + (p.x * c - p.y * s) * d.scale;
			at[1] = stage[1] + (p.x * s + p.y * c) * d.scale;
			at[2] = t->currentOrigin[2];
			if (Distance(at, t->currentOrigin) > 62.0f)
			{
				return;                                                        // he does not get there in time
			}
			const float from = Q_max(static_cast<float>(m->first), m->touch - left * FILM_FPS * 1.12f);
			d.twin = m;
			d.twinWith = d.move;
			d.twinHit = false;
			d.twinStart = level.time;
			d.twinFrame = from;
			d.twinRate = (m->touch - from) / (left * FILM_FPS);
			d.twinYaw = yaw;
			VectorCopy(stage, d.twinStage);
			d.waitPart = m->part;
			VectorCopy(t->currentOrigin, d.waitFrom);
			d.waitFromYaw = t->client->ps.viewangles[YAW];
			d.thirdAsk = 0;
			d.twinTime = level.time + Q_irand(1500, 4000);
			PlayClip(t, d.waitPart, from, 150, DECK_STRIKES, d.twinRate);
			G_SoundOnEnt(t, CHAN_WEAPON, va("sound/weapons/saber/saberhup%d.wav", Q_irand(1, 9)));
			if (g_filmDebug->integer)
			{
				gi.Printf("film duel: both at once\\n");
			}
			return;
		}
	}

	// play this piece from \"frame\" on.""")
r("		float frame = d.wait ? d.waitFirst","""		if (d.twin)
		{
			float f = d.twinFrame + (level.time - d.twinStart) * 0.001f * FILM_FPS * d.twinRate;
			if (!d.twinHit && f >= d.twin->touch)
			{
				d.twinHit = true;
				if (d.move == d.twinWith || d.phase == Duel::GUARD || d.phase == Duel::OUT || d.phase == Duel::SWING)
				{
					FilmContact k = {};
					for (const FilmContact& x : film.contacts)
					{
						if (x.frame == d.twin->touch)
						{
							k = x;
						}
					}
					const float r = DEG2RAD(d.twinYaw), c = cosf(r), s = sinf(r);
					vec3_t p = { d.twinStage[0] + (k.pos[0] * c - k.pos[1] * s) * d.scale, d.twinStage[1] + (k.pos[0] * s + k.pos[1] * c) * d.scale,
						t->currentOrigin[2] + k.pos[2] * d.scale };
					const int mode = g_SerenityJediEngineMode ? g_SerenityJediEngineMode->integer : 0;
					G_PlayEffect(mode == 2 ? "saber/saber_block_AMD" : mode ? "saber/saber_block_MD" : "saber/saber_block", p);
					G_Sound(t, G_SoundIndex(va("sound/weapons/saber/saberblock%d.mp3", Q_irand(1, 9))));
					WP_BlockPointsDrain(hub, 3);
				}
				// back into the guard from where he is
				if (const Move* o = FindOut(film.outs, d.twin->line))
				{
					const FilmPoint p = PathAt(o->part, static_cast<float>(o->first), DECK_STRIKES);
					d.twin = o;
					d.twinStart = level.time;
					d.twinFrame = f = static_cast<float>(o->first);
					d.twinRate = 1.1f;
					d.twinYaw = t->client->ps.viewangles[YAW] - p.yaw;
					const float r = DEG2RAD(d.twinYaw), c = cosf(r), s = sinf(r);
					d.twinStage[0] = t->currentOrigin[0] - (p.x * c - p.y * s) * d.scale;
					d.twinStage[1] = t->currentOrigin[1] - (p.x * s + p.y * c) * d.scale;
					d.waitPart = o->part;
					VectorCopy(t->currentOrigin, d.waitFrom);
					d.waitFromYaw = t->client->ps.viewangles[YAW];
					PlayClip(t, d.waitPart, f, 50, DECK_STRIKES, d.twinRate);
				}
			}
			if (f >= d.twin->last - 1)
			{
				d.twin = nullptr;
				d.wait = nullptr;
			}
			else
			{
				const FilmPoint p = PathAt(d.waitPart, f, DECK_STRIKES);
				const float r = DEG2RAD(d.twinYaw), c = cosf(r), s = sinf(r), in = Com_Clamp(0.0f, 1.0f, (level.time - d.twinStart) / 260.0f), ease = in * in * (3.0f - 2.0f * in);
				vec3_t to = { d.twinStage[0] + (p.x * c - p.y * s) * d.scale, d.twinStage[1] + (p.x * s + p.y * c) * d.scale, t->currentOrigin[2] };
				for (int i = 0; i < 2; i++)
				{
					to[i] = d.waitFrom[i] + (to[i] - d.waitFrom[i]) * ease;
				}
				if (const int anim = AnimOf(t, d.waitPart, DECK_STRIKES); t->client->ps.legsAnim != anim || t->client->ps.torsoAnim != anim)
				{
					PlayClip(t, d.waitPart, f, 100, DECK_STRIKES, d.twinRate);
				}
				t->client->ps.torsoAnimTimer = t->client->ps.legsAnimTimer = 1000;
				t->client->ps.saberMove = d.twinHit ? LS_READY : LS_A_R2L;
				Walk(t, to, LerpAngle(d.waitFromYaw, p.yaw + d.twinYaw, ease));
				return;
			}
		}
		float frame = d.wait ? d.waitFirst""")
# the part that moves him, shared
i=s.index("		trace_t tr;\n		constexpr int mask = CONTENTS_SOLID | CONTENTS_PLAYERCLIP | CONTENTS_MONSTERCLIP;\n		const vec3_t mins = { -14, -14, -8 }, maxs = { 14, 14, 30 }, fmins")
j=s.index("		if (const int anim = AnimOf(t, d.waitPart, DECK_STRIKES); t->client->ps.legsAnim != anim || t->client->ps.torsoAnim != anim)\n		{\n			PlayClip(t, d.waitPart, frame, 100",i)
body=s[i:j];s=s[:i]+s[j:]
r("		t->client->ps.saberMove = LS_READY;\n		Place(t, to, yaw);\n","		t->client->ps.saberMove = LS_READY;\n		if (!Walk(t, to, yaw))\n		{\n			LetGo(d);                                                          // the edge of a floor\n			return;\n		}\n")
walk="	// put him there, not through walls and not over an edge\n	bool Walk(gentity_t* t, vec3_t to, const float yaw)\n	{\n"+body.replace("			LetGo(d);                                                          // the edge of a floor\n			return;\n","			return false;\n")+"		Place(t, to, yaw);\n		return true;\n	}\n\n"
r("	// the third man: his steps are those of the duel as well",walk+"	// the third man: his steps are those of the duel as well")
# with a staff in the middle he likes to be behind him
r("			else if (off < 95.0f)\n","			else if (off < (formNow[d.hub] == FORM_STAFF ? 118.0f : 95.0f))\n")
r("			else if (off > 155.0f)\n","			else if (off > (formNow[d.hub] == FORM_STAFF ? 178.0f : 155.0f))\n")
r("			G_SoundOnEnt(t, CHAN_WEAPON, va(","			G_SoundOnEnt(t, CHAN_WEAPON, va(")
open(f,'w',encoding='utf-8').write(s)
