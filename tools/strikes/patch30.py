p='/tmp/b9/code/game/md_filmduel.cpp';s=open(p).read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:90],s.count(a));s=s.replace(a,b)
# ---- data
r("		std::vector<Move> tumbles;                      // he catches","""		std::vector<Move> hards;                        // the hard moves. line: which, from: when the man on the floor gets up, swap: who does it, touch: first blow
		std::vector<Move> stances;                      // after the duel each waits in the stance of his form. from: which part is Mace, touch..last: goes round
		std::vector<HardEvent> events;
		std::vector<Move> tumbles;                      // he catches""")
r("	constexpr int LINES = 8;                         // one for every direction key\n","""	constexpr int LINES = 8;                         // one for every direction key
	// Kicks, fists, leaps and falls. Read off the duels of the films and the stunt tests at full speed
	enum { LK_KICK, LK_FISTS, LK_HAND, LK_SWEEP, LK_RAM, LK_STAFF, LK_HEAD,             // out of a blade lock
		HM_KICK, HM_HEEL, HM_FORCE, HM_LEAP, HM_LEAPCUT, HM_TURNL, HM_TURNR, HM_AIRL, HM_AIRR, HM_OPENL, HM_OPENR, HM_FLOOR, MAX_HARD };
	const char* const hardNames[MAX_HARD] = { "lock: the boot", "lock: fists", "lock: the open hand", "lock: under the blades, his leg away", "lock: the shoulder", "lock: the staff in his face", "lock: head and heel",
		"kick", "spinning kick", "Force, off his feet", "leap", "leap, it cuts", "turning strike, left", "turning strike, right", "turning leap, left", "turning leap, right", "guard beaten open, left", "guard beaten open, right", "on the floor" };
	enum { EV_BLOW, EV_TOUCH, EV_CUT, EV_FLOOR, EV_FORCE };
	struct HardEvent { int frame, type, part; };     // part: who does it
""")
r("CIRCLE, EXIT, KNEE, SHOVE, GUARD } phase","CIRCLE, EXIT, KNEE, SHOVE, GUARD, HARD, STANCE } phase")
r("		int turnTime = 0;                    // how long he takes to turn to the other man\n","""		int turnTime = 0;                    // how long he takes to turn to the other man
		bool cut = false;                    // on the floor: he does not get his blade up in time
		bool boot = false;                   // the man in the middle gets the second one out of the way
		int bootTime = 0, hardTime = 0;
		Move rest = {};                      // what is left of his fall for the man who lies on the floor while the others go on
		int stanceUntil = 0;
""")
r("	cvar_t* g_filmStaffBreak = nullptr;\n","	cvar_t* g_filmStaffBreak = nullptr;\n	cvar_t* g_filmAggression = nullptr;\n	cvar_t* g_filmFalls = nullptr;\n",1)
r("		g_filmStaffBreak = gi.cvar(","		g_filmAggression = gi.cvar(\"g_filmAggression\", \"1\", CVAR_ARCHIVE); // 0 patient, 1 as in the films, 2 without mercy\n		g_filmFalls = gi.cvar(\"g_filmFalls\", \"1\", CVAR_ARCHIVE);     // 1 kicks, fists and the Force can put a man on the floor\n		g_filmStaffBreak = gi.cvar(")
r("""{ "strafe", &film.strafes } };""","""{ "strafe", &film.strafes } };
					if (!Q_stricmp(n[0], "stance"))
					{
						film.stances.push_back(m);
					}""")
r("""			else if (Move m = {}; sscanf(line.c_str(), "%15s %d""","""			else if (sscanf(line.c_str(), "event %d %d %d", &f, &a, &b) == 3)
			{
				film.events.push_back({ f, a, b ? 1 : 0 });
			}
			else if (Move h = {}; sscanf(line.c_str(), "hard %d %d %d %d %d %d %d", &h.line, &h.from, &h.swap, &h.part, &h.first, &h.touch, &h.last) == 7)
			{
				if (h.line >= 0 && h.line < MAX_HARD && h.part >= 0 && h.part < 2 && h.first <= h.touch && h.touch <= h.last)
				{
					film.hards.push_back(h);
				}
			}
			else if (Move m = {}; sscanf(line.c_str(), "%15s %d""")
r("				formAnim[k][1] = AnimId(formAnims[k][1]);\n			}\n","""				formAnim[k][1] = AnimId(formAnims[k][1]);
			}
			for (int k = 0; k < MAX_HARD && d.ok; k++)
			{
				d.ok = Pick(d.hards, k, -1) != nullptr;
			}
			d.ok = d.ok && !d.stances.empty();
""")
# ---- mood helpers
r("	int Burst(const Duel& d, const gentity_t* man)\n	{\n		const int more = static_cast<int>(3 * d.heat);","	// how hard they go at each other\n	float Fury()\n	{\n		return Com_Clamp(0.0f, 2.0f, g_filmAggression->value);\n	}\n\n	int Burst(const Duel& d, const gentity_t* man)\n	{\n		const int more = static_cast<int>(3 * d.heat + 2.0f * Fury());")
r("return own * (0.98f + 0.40f * d.heat)","return own * (0.96f + 0.03f * Fury() + 0.40f * d.heat)")
# ---- the moves
r("	bool StartStrike(gentity_t* attacker, gentity_t* defender, const bool grace = false)\n","""	// ---------------------------------------------------------------- the hard moves

	int HardLine(const int id)
	{
		return id == HM_TURNL || id == HM_AIRL || id == HM_OPENL ? 2 : id == HM_TURNR || id == HM_AIRR || id == HM_OPENR ? 6 : 0;
	}

	// who: he does it. att: the man who struck last; out of the guard it is the same for both
	bool Hard(Duel& d, const int id, const int who, const int att, const int blend, const float rate = 1.0f)
	{
		const Move* m = nullptr;
		const int striker = id >= HM_KICK ? who : att;
		for (const Move& x : decks[DECK_STRIKES].hards)
		{
			if (x.line == id && (x.swap == x.part) == (who == striker))
			{
				m = &x;
			}
		}
		if (!m)
		{
			return false;
		}
		d.shove = -1;
		d.shoveTime = level.time + 2500;
		d.hardTime = level.time + Q_irand(1800, 4200);
		d.cut = false;
		d.attackTime[who] = 0;
		d.twinWith = nullptr;
		if (g_filmDebug->integer)
		{
			gi.Printf("film duel: %s\\n", hardNames[id]);
		}
		Go(d, *m, Duel::HARD, striker, static_cast<float>(m->first), blend, rate);
		d.counter = d.free = false;
		d.power = 2;
		d.hold = d.holdUntil = 0;
		return true;
	}

	// how he gets out of a blade lock
	int Breakout(const gentity_t* man)
	{
		const int n = man->s.number, form = formNow[n];
		if (form == FORM_STAFF)
		{
			return Roll(0.75f) ? LK_STAFF : LK_KICK;
		}
		switch (personNow[n])
		{
		case DOOKU: return Roll(0.65f) ? LK_HAND : LK_KICK;
		case ANAKIN: return Roll(0.70f) ? LK_FISTS : LK_RAM;
		case OBIWAN: return Roll(0.60f) ? LK_SWEEP : LK_KICK;
		case QUIGON: return Roll(0.65f) ? LK_RAM : LK_KICK;
		case MACE: return Roll(0.60f) ? LK_RAM : LK_FISTS;
		case SIDIOUS: return Roll(0.60f) ? LK_KICK : LK_HAND;
		case MAUL: return Roll(0.70f) ? LK_HEAD : LK_KICK;
		default: break;
		}
		switch (form)
		{
		case FORM_MAKASHI: return Roll(0.6f) ? LK_HAND : LK_KICK;
		case FORM_DJEMSO: return Roll(0.6f) ? LK_FISTS : LK_RAM;
		case FORM_SORESU: return Roll(0.5f) ? LK_SWEEP : LK_RAM;
		case FORM_BROKEN: return Roll(0.6f) ? LK_HEAD : LK_KICK;
		default: return Q_irand(0, 1) ? LK_RAM : LK_KICK;
		}
	}

	// a hard attack out of the guard, each to his taste. -1: an ordinary strike
	int HardAttack(const Duel& d, const gentity_t* man)
	{
		static constexpr float likes[MAX_PEOPLE][7] = { { 2, 2, 1, 3, 1, 1, 0 }, { 2, 1, 0, 4, 1, 0, 1 }, { 3, 3, 3, 2, 0, 1, 3 }, { 0, 3, 0, 3, 1, 3, 2 },
			{ 4, 2, 2, 5, 2, 1, 0 }, { 3, 3, 3, 2, 2, 1, 0 }, { 1, 3, 0, 3, 1, 0, 1 }, { 2, 5, 6, 3, 3, 4, 1 } };   // leap, turn, turn in the air, beat the guard open, kick, heel, Force
		if (level.time < d.hardTime || !Roll(ByMood(man, 0.36f, 0.12f, 0.34f, 0.02f, 0.46f) * (0.4f + 0.6f * Fury())))
		{
			return -1;
		}
		const float* w = likes[personNow[man->s.number]];
		float sum = 0;
		for (int i = 0; i < 7; i++)
		{
			sum += i >= 4 && !g_filmFalls->integer || i == 6 && man->client->ps.forcePower < 40 ? 0.0f : w[i];
		}
		float x = Q_flrand(0.0f, sum);
		for (int i = 0; i < 7; i++)
		{
			x -= i >= 4 && !g_filmFalls->integer || i == 6 && man->client->ps.forcePower < 40 ? 0.0f : w[i];
			if (x <= 0)
			{
				static constexpr int first[7] = { HM_LEAP, HM_TURNL, HM_AIRL, HM_OPENL, HM_KICK, HM_HEEL, HM_FORCE };
				return first[i] + (i >= 1 && i <= 3 ? Q_irand(0, 1) : 0);
			}
		}
		return -1;
	}

	// what the player asks for together with attack: jump the leap, crouch the turning strike, block beats the guard open; left and right say from where
	int AskedHard(const Duel& d, const int k)
	{
		const usercmd_t& cmd = Ent(d.ent[k])->client->usercmd;
		const int side = cmd.rightmove > 40 ? 1 : cmd.rightmove < -40 ? 0 : -1;
		if (level.time - d.leap < 380 && d.leap)
		{
			return side < 0 ? HM_LEAP : side ? HM_AIRR : HM_AIRL;
		}
		if (level.time - d.duck < 380 && d.duck)
		{
			return side < 0 ? Q_irand(HM_TURNL, HM_TURNR) : side ? HM_TURNR : HM_TURNL;
		}
		if (d.buttons[k] & BUTTON_BLOCK)
		{
			return side < 0 ? Q_irand(HM_OPENL, HM_OPENR) : side ? HM_OPENR : HM_OPENL;
		}
		return -1;
	}

	bool StartStrike(gentity_t* attacker, gentity_t* defender, const bool grace = false)
""")
# Relay is defined later than nothing needed here; the hub gets the second man out of the way
r("	// put him there, not through walls and not over an edge\n	bool Walk(","""	// the man in the middle turns to the one who waits and kicks him off his feet, and is back with the first one before he is up again (Maul against
	// Obi-Wan at the hangar door)
	bool Boot(Duel& d, gentity_t* e[2], const bool asked)
	{
		gentity_t* t = Ent(d.third);
		gentity_t* hub = Ent(d.hub);
		if (!t || !hub || !d.wait || d.twin || t->health <= 0 || level.time < d.bootTime || !g_filmFalls->integer || Distance(t->currentOrigin, hub->currentOrigin) > 130)
		{
			return false;
		}
		if (!asked)
		{
			const int who = personNow[d.hub];
			if (hub->s.number == 0 || !Roll((who == MAUL ? 0.20f : who == DOOKU ? 0.15f : 0.08f) * (0.5f + 0.5f * Fury())))
			{
				return false;
			}
		}
		d.bootTime = level.time + Q_irand(7000, 13000);
		Relay(d);
		const int h = d.ent[0] == d.hub ? 0 : 1;
		e[1 - h] = t;
		d.boot = true;
		const int id = personNow[d.hub] == DOOKU && hub->client->ps.forcePower >= 40 && Roll(0.4f) ? HM_FORCE : Roll(0.5f) ? HM_HEEL : HM_KICK;
		if (!Hard(d, id, h, h, 170, 1.08f))
		{
			d.boot = false;
			return false;
		}
		return true;
	}

	// he lies there and gets up in his own time; the man in the middle and the other one go on meanwhile
	bool LeaveHim(Duel& d, gentity_t* e[2], const Move& m, const int now)
	{
		const int h = d.ent[0] == d.hub ? 0 : 1, o = 1 - h;
		gentity_t* t = e[o];
		gentity_t* old = Ent(d.third);
		if (!old || old->health <= 0)
		{
			d.boot = false;
			return false;
		}
		const float rate = d.rate;
		d.boot = false;
		d.rest = m;
		d.rest.first = now;
		Relay(d);
		e[o] = old;
		const FilmPoint p = PathAt(o, static_cast<float>(now), DECK_STRIKES);
		d.twin = &d.rest;
		d.twinHit = true;
		d.twinStart = level.time;
		d.twinFrame = static_cast<float>(now);
		d.twinRate = rate;
		d.twinBlend = 1;
		d.twinTurn = 0;
		d.twinYaw = t->client->ps.viewangles[YAW] - p.yaw;
		const float r = DEG2RAD(d.twinYaw), c = cosf(r), s = sinf(r);
		d.twinStage[0] = t->currentOrigin[0] - (p.x * c - p.y * s) * d.scale;
		d.twinStage[1] = t->currentOrigin[1] - (p.x * s + p.y * c) * d.scale;
		d.waitPart = o;
		VectorCopy(t->currentOrigin, d.waitFrom);
		d.waitFromYaw = t->client->ps.viewangles[YAW];
		// who goes for whom now?
		const int who = e[0]->s.number != 0 && e[1]->s.number != 0 ? Q_irand(0, 1) : e[h]->s.number == 0 ? 1 - h : h;
		const int line = AnyLine(-1, e[who], e[1 - who]);
		const Move* n = FindStrike(-1, line, 0);
		SeeStrike(e[who], e[1 - who], line);
		d.chain = 0;
		d.run = 1;
		d.burst = Burst(d, e[who]);
		Go(d, *n, Duel::SWING, who, static_cast<float>(n->first), 190, Tempo(d));
		d.grace = e[1 - who]->s.number == 0;
		d.power = 1;
		d.hold = d.holdUntil = 0;
		d.counter = false;
		return true;
	}

	// put him there, not through walls and not over an edge
	bool Walk(""")
r("		Relay(d);\n		e[1 - h] = t;\n		MindOf(hub, t);\n		MindOf(t, hub);\n","		Relay(d);\n		e[1 - h] = t;\n		MindOf(hub, t);\n		MindOf(t, hub);\n		if (from < 0 && t->s.number != 0 && Roll(0.5f))\n		{\n			// he comes in with all he has\n			if (const int id = HardAttack(d, t); id >= 0 && id != HM_FORCE && Hard(d, id, 1 - h, 1 - h, 180))\n			{\n				d.grace = hub->s.number == 0;\n				return true;\n			}\n		}\n")
# ---- step
r("		if ((d.jump[0] > 60 || d.jump[1] > 60) && !(d.phase == Duel::DODGE && d.evade == 3))","		const auto leaping = [&d](const int k) { return d.ent[k] == 0 && (d.buttons[k] & BUTTON_ATTACK || d.attackTime[k] && level.time - d.attackTime[k] < 400); };\n		if ((d.jump[0] > 140 && !leaping(0) || d.jump[1] > 140 && !leaping(1)) && !(d.phase == Duel::DODGE && (d.evade == 3 || d.evade == 7)))")
r("d.phase == Duel::CIRCLE || d.phase == Duel::EXIT || d.phase == Duel::DODGE)","d.phase == Duel::CIRCLE || d.phase == Duel::EXIT || d.phase == Duel::DODGE || d.phase == Duel::STANCE)")
r("			const Move* n = open ? FindOut(film.lands, line) : FindStrike(-1, line, 0);\n","""			if (!open)
			{
				if (const int id = npc(who) ? HardAttack(d, e[who]) : AskedHard(d, who); id >= 0)
				{
					d.leap = d.duck = 0;
					d.tired[0] = d.tired[1] = 0;
					if (Hard(d, id, who, who, blend, Q_flrand(0.98f, 1.08f)))
					{
						return static_cast<int>(CHANGED);
					}
				}
			}
			const Move* n = open ? FindOut(film.lands, line) : FindStrike(-1, line, 0);
""")
r("ByMood(e[k], 0.06f, 0.05f, 0.20f, 0.30f, 0.08f)) && Shove(d, 0, 1 - k, 110))","ByMood(e[k], 0.06f, 0.05f, 0.20f, 0.30f, 0.08f))\n					&& (g_filmFalls->integer && e[k]->client->ps.forcePower >= 40 && Roll(0.5f) ? Hard(d, HM_FORCE, k, k, 120) : Shove(d, 0, 1 - k, 110)))")
r("npc(k) && Roll(ByMood(e[k], 0.50f, 0.08f, 0.30f, 0.0f, 0.65f))","npc(k) && Roll(ByMood(e[k], 0.50f, 0.08f, 0.30f, 0.0f, 0.65f) * (0.7f + 0.5f * Fury()))")
r("(npc(who) ? power == 1 && Roll(ByMood(e[who], 0.75f, 0.25f, 0.35f, 0.10f, 0.90f) + 0.2f * mine)","(npc(who) ? power == 1 && Roll(ByMood(e[who], 0.75f, 0.25f, 0.35f, 0.10f, 0.90f) + 0.2f * mine + 0.18f * (Fury() - 0.2f))")
r("Roll(ByMood(e[k], 0.055f, 0.008f, 0.030f, 0.0f, 0.075f))","Roll(ByMood(e[k], 0.055f, 0.008f, 0.030f, 0.0f, 0.075f) * (0.6f + 0.7f * Fury()))")
r("d.waits < 2 && Roll(ByMood(e[who], 0.05f, 0.75f, 0.35f, 0.85f, 0.0f))","d.waits < 2 && Roll(ByMood(e[who], 0.05f, 0.75f, 0.35f, 0.85f, 0.0f) * (1.15f - 0.30f * Fury()))")
r("ByMood(e[att], 0.84f, 0.50f, 0.64f, 0.25f, 0.92f) + 0.12f * d.heat","ByMood(e[att], 0.84f, 0.50f, 0.64f, 0.25f, 0.92f) + 0.06f * Fury() + 0.12f * d.heat")
r("ByMood(e[def], 0.72f, 0.66f, 0.55f, 0.15f, 0.80f) + 0.10f * d.heat","ByMood(e[def], 0.72f, 0.66f, 0.55f, 0.15f, 0.80f) + 0.08f * Fury() + 0.10f * d.heat")
# evasions
r("					if (fresh_(d.duck))\n					{\n						kind = 0;","					if (fresh_(d.duck))\n					{\n						kind = Q_irand(0, 1) ? 0 : 6;                                  // down, or down and round")
r("						kind = 3;\n","						kind = Q_irand(0, 1) ? 3 : 7;\n")
r("kind = fresh_(d.side) ? 4 : Q_irand(0, 99) < 45 ? -1 : 1;","kind = fresh_(d.side) ? 4 : Q_irand(0, 99) < 35 ? -1 : Q_irand(0, 1) ? 1 : 5;")
r("if (!o && (kind == 0 || kind == 2 || kind == 3))","if (!o && (kind == 0 || kind == 6))\n					{\n						o = Pick(film.evades, m.line, 6 - kind);\n					}\n					if (!o && kind != -1 && kind != 1 && kind != 4 && kind != 5)")
# touch: the hub's boot, kicks that floor, locks
r("			if (Changes(d, e, m.line, att, false))\n			{\n				return CHANGED;\n			}\n","""			if (d.third >= 0)
			{
				const int h = d.ent[0] == d.hub ? 0 : 1;
				const bool ask = !npc(h) && d.shove == 1 && level.time - d.shoveAsk < 400 && e[h]->client->usercmd.forwardmove < -20;   // kick and back: the one behind you
				if (Boot(d, e, ask))
				{
					return CHANGED;
				}
			}
			if (Changes(d, e, m.line, att, false))
			{
				return CHANGED;
			}
""")
r("""			if (const int k = asked(400); k >= 0 && Shove(d, d.shove, 1 - k, 110))
			{
				return CHANGED;
			}
			if (npc(att)""","""			if (const int k = asked(400); k >= 0 && !(d.third >= 0 && d.ent[k] == d.hub && d.shove == 1 && e[k]->client->usercmd.forwardmove < -20)
				&& (d.shove == 1 && g_filmFalls->integer && (d.heat > 0.4f || Q_irand(0, 1)) ? Hard(d, LK_KICK, k, att, 110) : Shove(d, d.shove, 1 - k, 110)))
			{
				return CHANGED;
			}
			if (npc(att)""")
r("""			if (const int k = asked(250); k >= 0 && Shove(d, d.shove, 1 - k, 120))
			{
				return CHANGED;
			}
			for (const int k : { att, def })
			{
				if (now - m.first > 7 && wants(k, 200))""","""			if (const int k = asked(250); k >= 0 && kickHim(k, now - m.first > 6))
			{
				return CHANGED;
			}
			for (const int k : { att, def })
			{
				if (now - m.first > 7 && wants(k, 200))""")
r("""				if (const int k = asked(250); k >= 0 && Shove(d, d.shove, 1 - k, 120))
				{
					return CHANGED;
				}
				for (const int k : { 0, 1 })
				{
					if (wants(k, 200)""","""				if (const int k = asked(250); k >= 0 && kickHim(k, true))
				{
					return CHANGED;
				}
				for (const int k : { 0, 1 })
				{
					if (wants(k, 200)""")
r("		const auto leaping = [&d]","""		// out of the pause: with a step in, or turning if he holds left or right. It puts the other man on the floor
		const auto kickHim = [&](const int k, const bool apart)
		{
			if (apart && g_filmFalls->integer && d.shove != 2 && (d.shove || e[k]->client->ps.forcePower >= 40))
			{
				return Hard(d, d.shove == 0 ? HM_FORCE : abs(e[k]->client->usercmd.rightmove) > 40 ? HM_HEEL : HM_KICK, k, k, 130);
			}
			return Shove(d, d.shove, 1 - k, 120);
		};
		const auto leaping = [&d]""")
r("d.heat > 0.35f && level.time > d.lockTime)","d.heat > 0.35f - 0.12f * Fury() && level.time > d.lockTime)")
r("if (press && Q_irand(0, 99) < 35 + static_cast<int>(30 * d.heat))","if (press && Q_irand(0, 99) < 35 + static_cast<int>(30 * d.heat + 8 * Fury()))")
r("					d.lockTime = level.time + 9000;","					d.lockTime = level.time + 7000;")
r("""				const int ask = asked(900) == winner ? d.shove : -1;
				const int roll""","""				const int ask = asked(900) == winner ? d.shove : -1;
				if (g_filmFalls->integer && (ask == 1 || ask < 0 && Roll(0.85f)) && Hard(d, Breakout(e[winner]), winner, att, 120, 1.04f))
				{
					return CHANGED;                                                // everybody has his own way out
				}
				const int roll""")
# exit -> stance
r("""			if (now >= m.last - 1)
			{
				Finish(d, -1);
				return OVER;
			}
			return GOES_ON;
		}
		case Duel::LAND:""","""			if (now >= m.last - 1)
			{
				// and there they stand, each in the stance of his form, and look at each other
				const int mace = PartOf(e[0]) == 1 || PartOf(e[1]) == 0 ? 1 : 0;
				const Move* w = d.third < 0 ? Pick(film.stances, -1, -1, mace) : nullptr;
				if (w)
				{
					Go(d, *w, Duel::STANCE, w->part, static_cast<float>(w->first), 90, 1.0f);
					d.stanceUntil = level.time + Q_irand(1500, 3600);
					return CHANGED;
				}
				Finish(d, -1);
				return OVER;
			}
			return GOES_ON;
		}
		case Duel::STANCE:
		{
			for (int k = 0; k < 2; k++)
			{
				if (npc(k))
				{
					continue;
				}
				const usercmd_t& cmd = e[k]->client->usercmd;
				if (wants(k, 200))
				{
					return fresh(k, 230, false);                                   // it begins again
				}
				if (now > m.first + 6 && (cmd.forwardmove || cmd.rightmove || cmd.upmove))
				{
					Finish(d, -1);
					return OVER;
				}
			}
			for (const int k : { 0, 1 })
			{
				if (e[k]->client->ps.blockPoints < 100 && level.time / 60 != level.previousTime / 60)
				{
					e[k]->client->ps.blockPoints++;
				}
			}
			if (level.time > d.stanceUntil)
			{
				for (const int k : { Q_irand(0, 1), 0, 1 })
				{
					Mood(e[k], e[1 - k], true);
					if (npc(k) && Roll(ByMood(e[k], 0.45f, 0.10f, 0.30f, 0.0f, 0.55f) * (0.4f + 0.6f * Fury())))
					{
						return fresh(k, 230, false);
					}
				}
				Finish(d, -1);
				return OVER;
			}
			if (now >= m.last - 1)
			{
				Go(d, m, Duel::STANCE, m.part, static_cast<float>(m.touch), 120, 1.0f);   // they breathe, and wait
				return CHANGED;
			}
			return GOES_ON;
		}
		case Duel::HARD:
			return HardStep(d, e, before, now, fresh, breathe);
		case Duel::LAND:""")
r("	int StrikeStep(Duel& d, gentity_t* e[2], const int before, const int now)\n","""	// a kick, a fist, a leap: what happens on the way
	template<class Fresh, class Breathe>
	int HardStep(Duel& d, gentity_t* e[2], const int before, const int now, const Fresh& fresh, const Breathe& breathe)
	{
		const FilmData& film = decks[DECK_STRIKES];
		const Move& m = *d.move;
		const int id = m.line, he = m.swap, other = 1 - he, line = HardLine(id);
		const float frame = FilmFrame(d);
		const auto npc = [&d](const int k) { return d.ent[k] != 0; };
		const auto wants = [&d](const int k, const int within) { return d.ent[k] == 0 && d.attackTime[k] && level.time - d.attackTime[k] < within; };
		const float own = Com_Clamp(0.5f, 1.5f, g_filmTempo->value);
		const bool blade = id >= HM_LEAP && id <= HM_OPENR && id != HM_LEAPCUT;
		int thud = -1;                                                         // when he hits the ground
		for (const HardEvent& v : film.events)
		{
			if (v.type == EV_FLOOR && v.frame >= m.first && v.frame <= m.last)
			{
				thud = v.frame;
			}
		}
		// out of the way of it
		if (blade && !d.settled && now >= m.touch - 9 && now < m.touch - 4 && level.time > d.dodgeTime)
		{
			bool away = false;
			int kind = -1;
			if (npc(other))
			{
				away = now > before && Roll((0.03f + 0.05f * Skill(e[other])) * ByMood(e[other], 0.7f, 1.0f, 1.8f, 2.0f, 0.5f));
			}
			else if (!(d.buttons[other] & BUTTON_BLOCK))
			{
				const auto fresh_ = [](const int t) { return t && level.time - t < 320; };
				away = fresh_(d.duck) || fresh_(d.back[other]) || fresh_(d.side);
				kind = fresh_(d.duck) ? 0 : fresh_(d.side) ? 2 : -1;
			}
			if (away)
			{
				const Move* o = kind >= 0 ? Pick(film.evades, line, kind) : nullptr;
				o = o ? o : Pick(film.evades, line, -1);
				if (o)
				{
					d.evade = o->swap;
					d.evadeLine = line;
					d.back[other] = d.duck = d.side = d.leap = 0;
					d.tired[other]++;
					d.dodgeTime = level.time + (npc(other) ? 1800 : 700);
					WP_BlockPointsDrain(e[other], 3);
					d.offEnt = d.ent[he];
					d.off = level.time + 1100;
					G_SoundOnEnt(e[other], CHAN_BODY, "sound/weapons/melee/swing4.wav");
					Go(d, *o, Duel::DODGE, he, Q_max(static_cast<float>(o->first), o->from - (m.touch - frame)), 130, d.rate / own);
					return CHANGED;
				}
			}
		}
		// does he get his blade up?
		if (blade && !d.settled && now >= m.touch - 4)
		{
			const bool parried = Parries(d, other, line), perfect = d.perfect, opens = id == HM_OPENL || id == HM_OPENR;
			d.settled = true;
			if (opens && perfect)
			{
				// he meets it in time: a strike like any other
				const Move* n = FindStrike(-1, line, 0);
				Go(d, *n, Duel::SWING, he, Q_max(static_cast<float>(n->first), n->touch - (m.touch - frame)), 90, d.rate / own);
				d.settled = d.perfect = true;
				d.power = 2;
				return CHANGED;
			}
			if (!parried && id == HM_LEAP)
			{
				const Move* n = Pick(film.hards, HM_LEAPCUT, -1);
				Go(d, *n, Duel::HARD, he, n->first + (frame - m.first), 70, d.rate / own);
				d.settled = true;
				d.power = 2;
				return CHANGED;
			}
			if (!parried && !opens)
			{
				const Move* l = FindOut(film.lands, line);
				Go(d, *l, Duel::LAND, he, Q_max(static_cast<float>(l->first), l->from - (m.touch - frame)), 80, d.rate / own);
				d.power = 2;
				return CHANGED;
			}
			d.perfect = perfect;
		}
		for (const HardEvent& v : film.events)
		{
			if (v.frame < m.first || v.frame > m.last || v.frame <= before || v.frame > now)
			{
				continue;
			}
			gentity_t* a = e[v.part];
			gentity_t* b = e[1 - v.part];
			vec3_t dir, at;
			VectorSubtract(b->currentOrigin, a->currentOrigin, dir);
			dir[2] = 0;
			VectorNormalize(dir);
			const bool seen = !npc(0) || !npc(1);
			if (v.type == EV_BLOW || v.type == EV_FORCE)
			{
				if (v.type == EV_FORCE)
				{
					G_Sound(a, G_SoundIndex("sound/weapons/force/push.mp3"));
					a->client->ps.forcePower = Q_max(0, a->client->ps.forcePower - 30);
				}
				else
				{
					G_Sound(b, G_SoundIndex(va("sound/weapons/melee/punch%d", Q_irand(1, 4))));
				}
				if (g_filmDamage->integer > 0)
				{
					G_Damage(b, a, a, dir, b->currentOrigin, Q_max(1, g_filmDamage->integer / (id == LK_FISTS ? 6 : 4)), DAMAGE_NO_KNOCKBACK | DAMAGE_NO_ARMOR, MOD_MELEE, HL_CHEST);
				}
				G_AddEvent(b, EV_PAIN, 50);
				WP_BlockPointsDrain(b, id == LK_FISTS ? 5 : 10);
				Drive(d, v.part, 0.25f);
				Heat(d, 0.05f);
				if (seen)
				{
					CGCam_Shake(0.6f, 220);
				}
			}
			else if (v.type == EV_FLOOR)
			{
				G_SoundOnEnt(b, CHAN_BODY, va("sound/player/bodyfall_human%d.wav", Q_irand(1, 3)));
				if (seen)
				{
					CGCam_Shake(0.35f, 180);
				}
				if (d.third >= 0 && d.ent[1 - v.part] != d.hub && (d.boot || Roll(0.7f)) && LeaveHim(d, e, m, now))
				{
					return CHANGED;
				}
			}
			else if (v.type == EV_TOUCH)
			{
				FilmContact c = {};
				c.attacker = v.part;
				c.strength = 20;
				for (const FilmContact& x : film.contacts)
				{
					if (x.frame == v.frame)
					{
						VectorCopy(x.pos, c.pos);
					}
				}
				if (id == HM_FLOOR && d.cut)
				{
					VectorMA(b->currentOrigin, -4, dir, at);
					at[2] -= 14;
					G_PlayEffect("saber/saber_bodyhit", at);
					G_Sound(b, G_SoundIndex(va("sound/weapons/saber/saberhit%d.mp3", Q_irand(1, 3))));
					if (g_filmDamage->integer > 0)
					{
						G_Damage(b, a, a, dir, at, Q_max(1, g_filmDamage->integer), DAMAGE_NO_KNOCKBACK | DAMAGE_NO_ARMOR, MOD_SABER, HL_CHEST);
					}
				}
				else
				{
					Clash(d, c);
					if (seen)
					{
						CGCam_Shake(0.35f, 200);
					}
					Heat(d, 0.15f);
					Drive(d, v.part, 0.30f);
					SeeAnswer(a, b, line, d.perfect ? TAPPED : HELD);
					if (!Defend(d, c) && id != HM_FLOOR && id != HM_OPENL && id != HM_OPENR)
					{
						return Broken(d, line, 1, v.part, 90);
					}
				}
			}
			else
			{
				VectorMA(b->currentOrigin, -8, dir, at);
				at[2] += id == HM_LEAPCUT ? 28 : 12;
				G_PlayEffect("saber/saber_bodyhit", at);
				G_Sound(b, G_SoundIndex(va("sound/weapons/saber/saberhit%d.mp3", Q_irand(1, 3))));
				if (seen)
				{
					CGCam_Shake(0.4f, 200);
				}
				if (g_filmDamage->integer > 0)
				{
					G_Damage(b, a, a, dir, at, Q_max(1, static_cast<int>(g_filmDamage->integer * 1.35f)), DAMAGE_NO_KNOCKBACK | DAMAGE_NO_ARMOR, MOD_SABER, HL_CHEST);
				}
				SeeAnswer(a, b, line, HIT);
				Drive(d, v.part, 0.5f);
			}
			if (b->health <= 0)
			{
				Finish(d, -1);
				return OVER;
			}
		}
		// down on the floor he raises his blade, or he is too late
		if (id == HM_FLOOR)
		{
			int cut = -1;
			for (const HardEvent& v : film.events)
			{
				if (v.type == EV_TOUCH && v.frame >= m.first && v.frame <= m.last)
				{
					cut = v.frame;
				}
			}
			if (before < cut - 3 && now >= cut - 3)
			{
				d.cut = !Parries(d, other, 0);
			}
		}
		// he lies there: the other one does not wait until he is up
		else if (thud >= 0 && now > thud + 1 && now < m.from - 2 && (npc(he) ? now > before && Roll(ByMood(e[he], 0.040f, 0.008f, 0.015f, 0.0f, 0.070f) * (0.4f + 0.6f * Fury())) : wants(he, 350)))
		{
			const Move* n = Pick(film.hards, HM_FLOOR, -1);
			int from = n->first;
			for (const HardEvent& v : film.events)
			{
				if (v.type == EV_FLOOR && v.frame >= n->first && v.frame <= n->last)
				{
					from = v.frame + 1;
				}
			}
			d.attackTime[he] = 0;
			Go(d, *n, Duel::HARD, he, static_cast<float>(from), 200, 1.0f);
			d.settled = true;
			d.cut = false;
			return CHANGED;
		}
		// on his feet again
		if (now >= m.from + (thud >= 0 ? 12 : 3))
		{
			for (const int k : { he, other })
			{
				if (wants(k, 250) || npc(k) && now > before && Roll(ByMood(e[k], 0.09f, 0.02f, 0.05f, 0.0f, 0.12f) * (0.5f + 0.5f * Fury())))
				{
					return fresh(k, 160, false);
				}
			}
		}
		if (now >= m.last - 1)
		{
			d.boot = false;
			return d.third < 0 && Roll(0.25f) ? Exit(d, 120) : breathe();
		}
		return GOES_ON;
	}

	int StrikeStep(Duel& d, gentity_t* e[2], const int before, const int now)
""")
open(p,'w').write(s)
