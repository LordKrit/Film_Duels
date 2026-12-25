p='/tmp/b9/code/game/md_filmduel.cpp';s=open(p).read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:90],s.count(a));s=s.replace(a,b)
r("	void Finish(Duel& d, const int loser)\n	{\n		if (!d.on)\n		{\n			return;\n		}\n		d.on = false;\n","""	// the other one is dead: his own flourish, and then he stands in the stance of his form until something happens
	struct Solo { int ent = -1, part = 0, first = 0, last = 0, start = 0; vec3_t stage = {}; float yaw = 0, scale = 1; } solos[MAX_DUELS];

	Solo* SoloOf(const gentity_t* ent)
	{
		for (Solo& x : solos)
		{
			if (x.ent == ent->s.number)
			{
				return &x;
			}
		}
		return nullptr;
	}

	void StopSolo(Solo& x)
	{
		if (gentity_t* e = Ent(x.ent); e && !DuelOf(e))
		{
			e->client->ps.torsoAnimTimer = e->client->ps.legsAnimTimer = 0;
			Quiet(e);
		}
		x.ent = -1;
	}

	void StartSolo(gentity_t* man, const int part, const float scale)
	{
		const FilmData& film = decks[DECK_STRIKES];
		const Move* w = Pick(film.stances, -1, -1);
		if (!w || !Clip(man, part, DECK_STRIKES))
		{
			return;
		}
		Solo* x = nullptr;
		for (Solo& y : solos)
		{
			x = y.ent < 0 ? &y : x;
		}
		if (!x)
		{
			return;
		}
		*x = Solo();
		x->ent = man->s.number;
		x->part = part;
		x->first = w->first;
		x->last = w->last;
		x->scale = scale;
		for (const Move& o : film.exits)
		{
			if (o.last == w->first)
			{
				x->first = o.first;
			}
		}
		x->start = level.time;
		const FilmPoint a = PathAt(part, static_cast<float>(x->first), DECK_STRIKES);
		x->yaw = man->client->ps.viewangles[YAW] - a.yaw;
		const float t = DEG2RAD(x->yaw), c = cosf(t), n = sinf(t);
		x->stage[0] = man->currentOrigin[0] - (a.x * c - a.y * n) * scale;
		x->stage[1] = man->currentOrigin[1] - (a.x * n + a.y * c) * scale;
		PlayClip(man, part, static_cast<float>(x->first), 220, DECK_STRIKES, 1.0f);
	}

	void Finish(Duel& d, const int loser)
	{
		if (!d.on)
		{
			return;
		}
		d.on = false;
		const bool two = d.third < 0 && d.deck == DECK_STRIKES;
""")
r("				G_Stagger(e);\n				G_AddEvent(e, EV_PAIN, 50);\n			}\n		}\n	}\n","""				G_Stagger(e);
				G_AddEvent(e, EV_PAIN, 50);
			}
		}
		for (int k = 0; k < 2 && two; k++)
		{
			gentity_t* e = Ent(d.ent[k]);
			const gentity_t* o = Ent(d.ent[1 - k]);
			if (e && o && e->health > 0 && o->health <= 0 && e->client->ps.SaberActive() && !PM_InKnockDown(&e->client->ps))
			{
				StartSolo(e, k, d.scale);
			}
		}
	}
""")
r("	// the third man: his steps are those of the duel as well","""	void StepSolo(Solo& x)
	{
		gentity_t* e = Ent(x.ent);
		if (!e)
		{
			x.ent = -1;
			return;
		}
		const float frame = x.first + (level.time - x.start) * 0.001f * FILM_FPS;
		const playerState_t& ps = e->client->ps;
		if (e->health <= 0 || frame >= x.last - 1 || PM_InKnockDown(&ps) || !e->client->ps.SaberActive() || ps.weapon != WP_SABER || ps.saberInFlight || in_camera || DuelOf(e)
			|| e->s.number != 0 && frame > x.first + 20 && e->enemy && e->enemy->client && e->enemy->health > 0 && Distance(e->enemy->currentOrigin, e->currentOrigin) < 700)
		{
			StopSolo(x);
			return;
		}
		const FilmPoint a = PathAt(x.part, frame, DECK_STRIKES);
		const float t = DEG2RAD(x.yaw), c = cosf(t), n = sinf(t);
		vec3_t to = { x.stage[0] + (a.x * c - a.y * n) * x.scale, x.stage[1] + (a.x * n + a.y * c) * x.scale, e->currentOrigin[2] };
		if (const int anim = AnimOf(e, x.part, DECK_STRIKES); ps.legsAnim != anim || ps.torsoAnim != anim)
		{
			PlayClip(e, x.part, frame, 100, DECK_STRIKES, 1.0f);
		}
		e->client->ps.torsoAnimTimer = e->client->ps.legsAnimTimer = 1000;
		e->client->ps.saberMove = LS_READY;
		if (!Walk(e, to, a.yaw + x.yaw))
		{
			StopSolo(x);
		}
	}

	// the third man: his steps are those of the duel as well""")
r("		memset(clashTime, 0, sizeof clashTime);\n","		memset(clashTime, 0, sizeof clashTime);\n		for (Solo& x : solos)\n		{\n			x.ent = -1;\n		}\n")
r("		any = any || d.on;\n	}\n","		any = any || d.on;\n	}\n	for (const Solo& x : solos)\n	{\n		any = any || x.ent >= 0;\n	}\n")
r("			seenFlash = g_saberFlashTime;                                    // the clashes","			seenFlash = g_saberFlashTime;                                    // the clashes")
r("	if (g_filmCombat->integer >= 1 && !in_camera)\n	{\n		LookForExchanges();","	for (Solo& x : solos)\n	{\n		if (x.ent >= 0)\n		{\n			StepSolo(x);\n		}\n	}\n	if (g_filmCombat->integer >= 1 && !in_camera)\n	{\n		LookForExchanges();")
r("	Duel* d = DuelOf(ent, &k);\n	if (!d)\n	{\n		return false;\n	}\n	if (k == 2)","""	Duel* d = DuelOf(ent, &k);
	if (Solo* x = d ? nullptr : SoloOf(ent))
	{
		if (ent->s.number == 0 && level.time - x->start > 250 && (ucmd->forwardmove || ucmd->rightmove || ucmd->upmove || ucmd->buttons & (BUTTON_ATTACK | BUTTON_BLOCK | BUTTON_KICK | BUTTON_USE)))
		{
			StopSolo(*x);
			return false;
		}
		ent->client->usercmd = *ucmd;
		ent->client->ps.commandTime = ucmd->serverTime;
		vec3_t look;
		VectorCopy(ent->client->ps.viewangles, look);
		SetClientViewAngle(ent, look);
		return true;
	}
	if (!d)
	{
		return false;
	}
	if (k == 2)""")
open(p,'w').write(s)
