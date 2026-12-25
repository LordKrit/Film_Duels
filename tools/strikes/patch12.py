f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("	// AnimId below; the rest of the cvars\n","")
# turning to another man takes a moment
r("		VectorCopy(one->currentOrigin, d.from[0]);\n		VectorCopy(two->currentOrigin, d.from[1]);\n		const FilmPoint a","		VectorCopy(one->currentOrigin, d.from[0]);\n		VectorCopy(two->currentOrigin, d.from[1]);\n		d.fromYaw[0] = one->client->ps.viewangles[YAW];\n		d.fromYaw[1] = two->client->ps.viewangles[YAW];\n		d.turnTime = 0;\n		const FilmPoint a")
r("			yaw[k] = p.yaw + d.stageYaw;\n","""			yaw[k] = p.yaw + d.stageYaw;
			if (const int since = level.time - d.startTime; d.turnTime > 0 && since < d.turnTime)
			{
				const float t = Com_Clamp(0.0f, 1.0f, since / static_cast<float>(d.turnTime));
				yaw[k] = LerpAngle(d.fromYaw[k], yaw[k], t * t * (3.0f - 2.0f * t));      // the hips go round first, the blade follows
			}
""")
# the third man goes when the duel is over
r("		d.on = false;\n		for (int k = 0; k < 2; k++)\n		{\n			gentity_t* e = Ent(d.ent[k]);\n			if (!e)\n			{\n				continue;\n			}\n			playerState_t& ps","		d.on = false;\n		LetGo(d);\n		for (int k = 0; k < 2; k++)\n		{\n			gentity_t* e = Ent(d.ent[k]);\n			if (!e)\n			{\n				continue;\n			}\n			playerState_t& ps")
r("	void Finish(Duel& d, const int loser)\n","""	// the third man is on his own again
	void LetGo(Duel& d)
	{
		if (gentity_t* t = Ent(d.third))
		{
			playerState_t& ps = t->client->ps;
			ps.communicatingflags &= ~(1 << CF_SABERLOCKING);
			ps.torsoAnimTimer = ps.legsAnimTimer = 0;
			Quiet(t);
			cooldown[d.third] = level.time + 300;
		}
		d.third = -1;
		d.wait = nullptr;
	}

	void Finish(Duel& d, const int loser)
""")
# ---- two against one: who comes next
r("	int StrikeStep(Duel& d, gentity_t* e[2], const int before, const int now)\n	{\n","""	// ---------------------------------------------------------------- two against one
	// The man in the middle fights one of them at a time, as in the films: the other one goes round him, looks for his
	// opening and comes in from the side, and the blades go on from one man to the next without a pause.

	float YawTo(const gentity_t* a, const gentity_t* b)
	{
		vec3_t v;
		VectorSubtract(b->currentOrigin, a->currentOrigin, v);
		return RAD2DEG(atan2f(v[1], v[0]));
	}

	// the man who waits and the one who fought change places
	void Relay(Duel& d)
	{
		const int o = d.ent[0] == d.hub ? 1 : 0, was = d.ent[o];
		d.ent[o] = d.third;
		d.third = was;
		d.wait = nullptr;
		d.turns = 0;
		d.thirdAsk = 0;
		d.attackTime[o] = d.blockTime[o] = d.buttons[o] = d.away[o] = d.back[o] = d.jump[o] = d.push[o] = d.tired[o] = 0;
		d.key[o] = -1;
		d.fast[o] = false;
		d.drive *= 0.4f;
		d.offEnt = -1;
	}

	void Turn(Duel& d)
	{
		float most = 0;
		for (int k = 0; k < 2; k++)
		{
			const float to = PathAt(k, FilmFrame(d), d.deck).yaw + d.stageYaw;
			most = Q_max(most, fabsf(AngleNormalize180(to - d.fromYaw[k])));
		}
		d.turnTime = most > 12.0f ? static_cast<int>(130 + 1.7f * most) : 0;
	}

	// is it time for the other one? from: the line of the last touch, -1 out of the guard
	bool Changes(Duel& d, gentity_t* e[2], const int from, const int att, const bool must)
	{
		gentity_t* t = Ent(d.third);
		if (!t || !d.wait || t->health <= 0)
		{
			return false;
		}
		gentity_t* hub = Ent(d.hub);
		const int h = e[0] == hub ? 0 : 1;
		const float gap = fabsf(AngleNormalize180(YawTo(hub, t) - YawTo(hub, e[1 - h])));
		const bool player = t->s.number == 0;
		const bool asks = player && d.thirdAsk && level.time - d.thirdAsk < 700;
		if (!must && !asks)
		{
			const bool watched = e[1 - h]->s.number == 0;                      // the player fights: he keeps his man a little longer
			const float chance = player ? 0.05f : (watched ? 0.10f : 0.16f) + 0.10f * Q_min(d.turns, 4) + (gap > 70.0f ? 0.10f : -0.10f);
			if (d.turns < 1 || !Roll(chance))
			{
				return false;
			}
		}
		Relay(d);
		e[1 - h] = t;
		MindOf(hub, t);
		MindOf(t, hub);
		// either he comes in, or the man in the middle sees him first and goes on straight into him
		const int who = asks ? 1 - h : hub->s.number == 0 ? (Roll(0.8f) ? 1 - h : h) : from >= 0 && Roll(ByMood(hub, 0.62f, 0.25f, 0.55f, 0.15f, 0.60f)) ? h : 1 - h;
		int line = e[who]->s.number == 0 ? LineOf(e[who]->client->usercmd) : AnyLine(from, e[who], e[1 - who]);
		if (line < 0 || line == from)
		{
			line = AnyLine(from, e[who], e[1 - who]);
		}
		// the man in the middle goes on out of the last touch, the other one comes out of his guard
		const Move* m = who == h && from >= 0 ? FindStrike(from, line, att == h ? 0 : 1) : FindStrike(-1, line, 0);
		SeeStrike(e[who], e[1 - who], line);
		Heat(d, 0.08f);
		d.chain = Q_max(0, d.chain - 2);
		d.run = 1;
		d.burst = Q_max(d.burst, d.chain + 4);
		d.grace = asks ? false : e[1 - who]->s.number == 0;                    // nobody is hit by a man he could not see coming
		Go(d, *m, Duel::SWING, who, static_cast<float>(m->first) + (m->from < 0 ? 0.18f * (m->touch - m->first) : 0.0f), 170, Tempo(d) * (m->from < 0 ? 1.05f : 0.92f));
		Turn(d);
		d.power = 1;
		d.hold = d.holdUntil = 0;
		d.counter = false;
		if (g_filmDebug->integer)
		{
			gi.Printf("film duel: the other one now (%.0f degrees round)\\n", gap);
		}
		return true;
	}

	// the third man: his steps are those of the duel as well, only that nobody strikes
	void ThirdStep(Duel& d)
	{
		gentity_t* t = Ent(d.third);
		gentity_t* hub = Ent(d.hub);
		const FilmData& film = decks[DECK_STRIKES];
		if (!t || !hub)
		{
			d.third = -1;
			d.wait = nullptr;
			return;
		}
		const playerState_t& ps = t->client->ps;
		if (t->health <= 0 || PM_InKnockDown(&ps) || !t->client->ps.SaberActive() || ps.weapon != WP_SABER || ps.saberInFlight || d.thirdAway > 260
			|| Distance(t->currentOrigin, hub->currentOrigin) > 260 || fabsf(t->currentOrigin[2] - hub->currentOrigin[2]) > 30)
		{
			LetGo(d);
			return;
		}
		gentity_t* foe = Ent(d.ent[0] == d.hub ? d.ent[1] : d.ent[0]);
		const float mine = YawTo(hub, t);
		const float gap = AngleNormalize180(mine - YawTo(hub, foe));
		float frame = d.wait ? d.waitFirst + (level.time - d.waitStart) * 0.001f * FILM_FPS * d.waitRate : 0.0f;
		if (!d.wait || frame >= d.wait->last - 1)
		{
			const Move* was = d.wait;
			// to his own left he goes the way of the clock round the man in the middle
			const float side = gap >= 0 ? 1.0f : -1.0f, off = fabsf(gap);
			int dir = -1;
			if (t->s.number == 0)
			{
				const int right = t->client->usercmd.rightmove;
				dir = right > 40 ? 1 : right < -40 ? 0 : -1;
			}
			else if (off < 95.0f)
			{
				dir = side > 0 ? 1 : 0;
			}
			else if (off > 155.0f)
			{
				dir = side > 0 ? 0 : 1;
			}
			else if (Roll(0.35f))
			{
				dir = Q_irand(0, 1);
			}
			d.waitPart = Q_irand(0, 1);
			d.waitBlend = 220;
			const bool on = was && !film.strafes.empty() && was >= film.strafes.data() && was < film.strafes.data() + film.strafes.size() && was->line == dir;
			if (dir >= 0)
			{
				d.waitPart = on ? was->swap : d.waitPart;
				d.wait = Pick(film.strafes, dir, d.waitPart, on ? 1 : 0);
				d.waitBlend = on ? 60 : 200;
			}
			else
			{
				d.wait = Roll(0.7f) || !Pick(film.circles, -1, -1) ? Pick(film.holds, -1, -1) : Pick(film.holds, -1, 0);
			}
			if (!d.wait)
			{
				LetGo(d);
				return;
			}
			d.waitRate = Q_flrand(0.92f, 1.12f);
			d.waitStart = level.time;
			d.waitFirst = d.wait->first;
			frame = static_cast<float>(d.waitFirst);
			const FilmPoint a = PathAt(d.waitPart, frame, DECK_STRIKES), b = PathAt(1 - d.waitPart, frame, DECK_STRIKES);
			d.waitYaw = mine - RAD2DEG(atan2f(a.y - b.y, a.x - b.x));
			const float far = sqrtf((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y)) * d.scale;
			const float have = Distance(t->currentOrigin, hub->currentOrigin) / Q_max(20.0f, far);
			d.waitRing = Com_Clamp(1.18f, 1.45f, have);                        // a step further out than the one who fights
			VectorCopy(t->currentOrigin, d.waitFrom);
			d.waitFromYaw = t->client->ps.viewangles[YAW];
			PlayClip(t, d.waitPart, frame, d.waitBlend, DECK_STRIKES, d.waitRate);
		}
		const FilmPoint a = PathAt(d.waitPart, frame, DECK_STRIKES), b = PathAt(1 - d.waitPart, frame, DECK_STRIKES);
		const float r = DEG2RAD(d.waitYaw), c = cosf(r), sn = sinf(r), x = (a.x - b.x) * d.scale * d.waitRing, y = (a.y - b.y) * d.scale * d.waitRing;
		vec3_t to = { hub->currentOrigin[0] + x * c - y * sn, hub->currentOrigin[1] + x * sn + y * c, t->currentOrigin[2] };
		// not into his friend
		vec3_t apart;
		VectorSubtract(to, foe->currentOrigin, apart);
		apart[2] = 0;
		if (const float l = VectorNormalize(apart); l < 46.0f)
		{
			VectorMA(to, 46.0f - l, apart, to);
		}
		const float in = Com_Clamp(0.0f, 1.0f, (level.time - d.waitStart) / 420.0f), ease = in * in * (3.0f - 2.0f * in);
		for (int i = 0; i < 2; i++)
		{
			to[i] = d.waitFrom[i] + (to[i] - d.waitFrom[i]) * ease;
		}
		// never faster than a man can step
		vec3_t go;
		VectorSubtract(to, t->currentOrigin, go);
		go[2] = 0;
		const float dt = Q_min(level.time - level.previousTime, 100) * 0.001f, far = VectorNormalize(go), most = 165.0f * dt;
		if (far > most)
		{
			VectorMA(t->currentOrigin, most, go, to);
		}
		const float yaw = LerpAngle(d.waitFromYaw, YawTo(t, hub) + AngleNormalize180(a.yaw - RAD2DEG(atan2f(b.y - a.y, b.x - a.x))), ease);
		trace_t tr;
		constexpr int mask = CONTENTS_SOLID | CONTENTS_PLAYERCLIP | CONTENTS_MONSTERCLIP;
		const vec3_t mins = { -14, -14, -8 }, maxs = { 14, 14, 30 }, fmins = { -12, -12, -24 }, fmaxs = { 12, 12, 8 };
		vec3_t p, q;
		VectorCopy(t->currentOrigin, p);
		VectorCopy(to, q);
		p[2] += 6;
		q[2] += 6;
		gi.trace(&tr, p, mins, maxs, q, t->s.number, mask, G2_NOCOLLIDE, 0);
		if (!tr.startsolid && !tr.allsolid && tr.fraction < 1.0f)
		{
			to[0] = tr.endpos[0];
			to[1] = tr.endpos[1];
		}
		VectorCopy(to, p);
		VectorCopy(to, q);
		p[2] += 20;
		q[2] -= 40;
		gi.trace(&tr, p, fmins, fmaxs, q, t->s.number, mask, G2_NOCOLLIDE, 0);
		if (tr.fraction >= 1.0f)
		{
			LetGo(d);                                                          // the edge of a floor
			return;
		}
		to[2] = tr.startsolid ? t->currentOrigin[2] : tr.endpos[2];
		if (const int anim = AnimOf(t, d.waitPart, DECK_STRIKES); t->client->ps.legsAnim != anim || t->client->ps.torsoAnim != anim)
		{
			PlayClip(t, d.waitPart, frame, 100, DECK_STRIKES, d.waitRate);
		}
		t->client->ps.torsoAnimTimer = t->client->ps.legsAnimTimer = 1000;
		t->client->ps.saberMove = LS_READY;
		Place(t, to, yaw);
		if (t->s.number == 0 && g_filmCamera->integer)
		{
			t->client->ps.communicatingflags |= 1 << CF_SABERLOCKING;
		}
		if (t->client->ps.blockPoints < 100 && level.time / 110 != level.previousTime / 110)
		{
			t->client->ps.blockPoints++;                                       // he gets his breath back
		}
	}

	// somebody else goes for one of the two: he may join
	void LookForThird(Duel& d)
	{
		if (!g_filmTwo->integer || d.third >= 0 || d.wholeFilm || d.deck != DECK_STRIKES || level.time < d.lookTime)
		{
			return;
		}
		d.lookTime = level.time + 250;
		for (int i = 0; i < globals.num_entities; i++)
		{
			gentity_t* o = Ent(i);
			if (!o || o->health <= 0 || DuelOf(o) || !Fit(o))
			{
				continue;
			}
			for (int k = 0; k < 2; k++)
			{
				const gentity_t* hub = Ent(d.ent[k]);
				const gentity_t* mate = Ent(d.ent[1 - k]);
				if (!hub || !mate || Distance(o->currentOrigin, hub->currentOrigin) > 190 || fabsf(o->currentOrigin[2] - hub->currentOrigin[2]) > 24)
				{
					continue;
				}
				const bool against = i == 0 ? o->client->playerTeam != hub->client->playerTeam && o->client->playerTeam == mate->client->playerTeam
					&& Distance(o->currentOrigin, hub->currentOrigin) < 120 && o->client->usercmd.buttons & BUTTON_ATTACK
					: o->enemy == hub && mate->enemy != o && o->enemy != mate;
				if (!against)
				{
					continue;
				}
				d.hub = d.ent[k];
				d.third = i;
				d.wait = nullptr;
				d.turns = 0;
				d.thirdAsk = d.thirdAway = 0;
				Quiet(o);
				if (g_filmDebug->integer)
				{
					gi.Printf("film duel: two against one\\n");
				}
				return;
			}
		}
	}

	// the staff is cut in two: he goes on with the half that is left
	bool CutStaff(gentity_t* man, const bool heavy)
	{
		playerState_t& ps = man->client->ps;
		if (!g_filmStaffBreak->integer || !Staff(man) || !ps.saber[0].brokenSaber1 || !ps.saber[0].brokenSaber1[0] || !Q_stricmp(ps.saber[0].brokenSaber1, "none")
			|| !Roll(heavy ? 0.9f : man->health < 50 ? 0.7f : 0.45f))
		{
			return false;
		}
		const char* half = G_NewString(ps.saber[0].brokenSaber1);
		const saber_colors_t color = ps.saber[0].blade[0].color;
		const int on = ps.saber[0].blade[0].active;
		WP_RemoveSaber(man, 0);
		WP_SetSaber(man, 0, half);
		ps.saber[0].blade[0].color = color;
		if (ps.saberEntityNum > 0 && ps.saberEntityNum < ENTITYNUM_WORLD)
		{
			WP_SetSaberEntModelSkin(man, &g_entities[ps.saberEntityNum]);
		}
		if (!WP_SaberStyleValidForSaber(man, ps.saberAnimLevel))
		{
			WP_UseFirstValidSaberStyle(man, &ps.saberAnimLevel);
		}
		if (on)
		{
			ps.SaberActivate();
		}
		vec3_t p;
		VectorCopy(man->currentOrigin, p);
		p[2] += 14;
		G_PlayEffect("saber/saber_block", p);
		G_Sound(man, G_SoundIndex("sound/weapons/saber/enemy_saber_off.mp3"));
		LearnForm(man);
		return true;
	}

	int StrikeStep(Duel& d, gentity_t* e[2], const int before, const int now)
	{
""")
# a broken guard behind a staff
r("		G_AddEvent(man, EV_PAIN, 50);\n		if (man->s.number == 0 || other->s.number == 0)\n		{\n			CGCam_Shake(0.6f, 250);\n		}\n","		G_AddEvent(man, EV_PAIN, 50);\n		if (who && CutStaff(man, d.power == 2) && g_filmDebug->integer)\n		{\n			gi.Printf(\"film duel: the staff is cut\\n\");\n		}\n		if (man->s.number == 0 || other->s.number == 0)\n		{\n			CGCam_Shake(0.6f, 250);\n		}\n")
r("	int Broken(Duel& d, const int line, const int who, const int striker, const int blend)\n","	bool CutStaff(gentity_t* man, bool heavy);\n	int Broken(Duel& d, const int line, const int who, const int striker, const int blend)\n")
# after a touch
r("			const bool breath = d.chain >= d.burst;\n","			d.turns++;\n			if (Changes(d, e, m.line, att, false))\n			{\n				return CHANGED;\n			}\n			const bool breath = d.chain >= d.burst;\n")
# when they take a breath, the other one does not
r("		const auto breathe = [&]()\n		{\n","		const auto breathe = [&]()\n		{\n			if (d.third >= 0 && Changes(d, e, -1, att, Roll(0.6f)))\n			{\n				return static_cast<int>(CHANGED);\n			}\n")
# one of the two falls: the other one is there
r("""		gentity_t* e[2] = { Ent(d.ent[0]), Ent(d.ent[1]) };
		if (!e[0]""","""		gentity_t* e[2] = { Ent(d.ent[0]), Ent(d.ent[1]) };
		if (d.third >= 0 && strikes)
		{
			const int o = d.ent[0] == d.hub ? 1 : 0;
			gentity_t* hub = Ent(d.hub);
			if (const gentity_t* fallen = e[o]; hub && hub->health > 0 && (!fallen || fallen->health <= 0 || PM_InKnockDown(&fallen->client->ps) || !e[o]->client->ps.SaberActive() || fallen->client->ps.saberInFlight))
			{
				ThirdStep(d);
				if (d.third >= 0)
				{
					Relay(d);
					LetGo(d);
					e[0] = Ent(d.ent[0]);
					e[1] = Ent(d.ent[1]);
					const Move* c = Pick(decks[DECK_STRIKES].circles, -1, -1);
					Go(d, *c, Duel::CIRCLE, c->part, static_cast<float>(c->first), 200, 1.1f);
					Turn(d);
					return;
				}
			}
		}
		if (!e[0]""")
r("				e[k]->client->ps.communicatingflags |= 1 << CF_SABERLOCKING;   // the saber lock's side camera\n			}\n		}\n	}\n","				e[k]->client->ps.communicatingflags |= 1 << CF_SABERLOCKING;   // the saber lock's side camera\n			}\n		}\n		LookForThird(d);\n		if (d.third >= 0)\n		{\n			ThirdStep(d);\n		}\n	}\n")
# from outside
r("	const Duel* d = DuelOf(ent, &part);\n	return d ? Ent(d->ent[1 - part]) : nullptr;","	const Duel* d = DuelOf(ent, &part);\n	return !d ? nullptr : part == 2 ? Ent(d->hub) : Ent(d->ent[1 - part]);")
r("	if (ent->s.number == 0)\n	{\n		if (ucmd->buttons & BUTTON_ATTACK && !(d->buttons[k]","""	if (k == 2)
	{
		// he waits: left and right take him round, attack brings him in, back or a jump takes him out of it
		if (ent->s.number == 0)
		{
			const int ms = Com_Clampi(0, 100, ucmd->serverTime - ent->client->ps.commandTime);
			if (ucmd->buttons & BUTTON_ATTACK && !(ent->client->usercmd.buttons & BUTTON_ATTACK))
			{
				d->thirdAsk = level.time;
			}
			d->thirdAway = ucmd->forwardmove < -40 || ucmd->upmove > 10 ? d->thirdAway + Q_max(1, ms) : 0;
		}
	}
	else if (ent->s.number == 0)
	{
		if (ucmd->buttons & BUTTON_ATTACK && !(d->buttons[k]""")
r("const bool back = ucmd->forwardmove < -40 &&","		const bool back = ucmd->forwardmove < -40 &&")
open(f,'w',encoding='utf-8').write(s)
