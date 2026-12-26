p='/tmp/b9/code/game/md_filmduel.cpp';s=open(p).read()
def R(a,b,n=1):
    global s
    assert s.count(a)>=1,a[:90]
    s=s.replace(a,b) if n==0 else s.replace(a,b,n)
R("HM_OPENL, HM_OPENR, HM_FLOOR, MAX_HARD };","HM_OPENL, HM_OPENR, HM_FLOOR,\n\t\tFX_CHARGE, FX_TURN, FX_PRESS, FX_WHEEL, FX_RIVALS, FX_CLOSE, FX_STAIRS, FX_CORE, MAX_HARD };      // whole exchanges, picture by picture out of the stunt tests and the film")
R('"guard beaten open, right", "on the floor" };','"guard beaten open, right", "on the floor",\n\t\t"exchange: Anakin charges", "exchange: Dooku turns him round", "exchange: Dooku presses, blades down", "exchange: the leaping turn", "exchange: high and low", "exchange: over their heads", "exchange: Maul and Obi-Wan", "exchange: Maul and Qui-Gon" };')
R("struct HardEvent { int frame, type, part; };     // part: who does it","struct HardEvent { int frame, type, part, line; };     // part: who does it. line: where a touch goes (exchanges only)")
R("""			else if (sscanf(line.c_str(), "event %d %d %d", &f, &a, &b) == 3)
			{
				film.events.push_back({ f, a, b ? 1 : 0 });""","""			else if (int l = 0; sscanf(line.c_str(), "event %d %d %d %d", &f, &a, &b, &l) >= 3)
			{
				film.events.push_back({ f, a, b ? 1 : 0, Com_Clampi(0, LINES - 1, l) });""")
R("		int hold = 0, holdUntil = 0; ","		int biteUntil = 0;                   // blade on blade, boot on body: the clip almost stands for a few hundredths, so that it is felt\n		float biteRate = 1.0f;\n		bool bitten = false;\n		int pace = 0;                        // 0 not yet, 1 he gathers himself, 2 it flies\n		int hold = 0, holdUntil = 0; ")
R("	float Tempo(const Duel& d)\n","""	// the same clip goes on from here at another speed
	void Pace(Duel& d, const float rate)
	{
		const float frame = FilmFrame(d);
		d.rate = Q_max(0.05f, rate);
		d.startFrame = static_cast<int>(frame);
		d.startTime = level.time - static_cast<int>((frame - d.startFrame) * 1000.0f / (FILM_FPS * d.rate));
		for (int k = 0; k < 2; k++)
		{
			PlayClip(Ent(d.ent[k]), k, frame, 30, d.deck, d.rate);
		}
	}

	// how long two blades stick to each other: longer, the harder the strike
	void Bite(Duel& d, const int ms)
	{
		const float weight = Com_Clamp(0.0f, 2.0f, g_filmWeight->value);
		if (weight <= 0 || d.biteUntil || d.lockFrame >= 0)
		{
			return;
		}
		d.biteUntil = level.time + static_cast<int>(ms * weight);
		d.biteRate = d.rate;
		Pace(d, d.rate * 0.22f);
	}

	float Tempo(const Duel& d)
""")
R("		d.settled = d.perfect = d.feinted = d.feintRolled = false;\n","		d.settled = d.perfect = d.feinted = d.feintRolled = d.bitten = false;\n		d.biteUntil = d.pace = 0;\n")
# the touch of an ordinary strike
R("""			FilmContact c = {};
			c.frame = m.touch;
			c.attacker = att;
			c.strength = 10;
""","""			if (d.bitten && d.biteUntil)
			{
				return GOES_ON;                                                    // they still stick to each other
			}
			const int mode = g_SerenityJediEngineMode ? g_SerenityJediEngineMode->integer : 0;
			if (!d.bitten)
			{
			d.bitten = true;
			FilmContact c = {};
			c.frame = m.touch;
			c.attacker = att;
			c.strength = 10;
""")
R("""				d.blockTime[def] = level.time;
			}
			const int mode = g_SerenityJediEngineMode ? g_SerenityJediEngineMode->integer : 0;
			if (!Defend(d, c))""","""				d.blockTime[def] = level.time;
			}
			if (!Defend(d, c))""")
R("""					return Broken(d, m.line, 0, att, 60);                          // his counter is broken, and his stance with it
				}
			}
""","""					return Broken(d, m.line, 0, att, 60);                          // his counter is broken, and his stance with it
				}
			}
			if (!d.twin && g_filmWeight->value > 0)
			{
				Bite(d, d.power == 2 ? 75 : d.power == 1 ? 48 : 26);
				return GOES_ON;
			}
			}
""")
# he gathers himself, then lets go
R("""			// a feint: in the wind-up the strike turns into another one, from the other side
			const float way =""","""			// weight in the swing: slow while he gathers himself, then faster than before. The harder the strike, the more of it
			if (const float w = (d.power == 2 ? 0.17f : d.power == 1 ? 0.09f : 0.03f) * Com_Clamp(0.0f, 2.0f, g_filmWeight->value); w > 0 && !d.twin && !d.hold && !d.settled)
			{
				if (d.pace == 0 && now < m.touch - 6)
				{
					d.pace = 1;
					Pace(d, d.rate * (1.0f - w));
				}
				else if (d.pace == 1 && now >= m.touch - 5)
				{
					d.pace = 2;
					Pace(d, d.rate / (1.0f - w) * (1.0f + 1.2f * w));
				}
			}
			// a feint: in the wind-up the strike turns into another one, from the other side
			const float way =""")
# exchanges
R("	// a kick, a fist, a leap: what happens on the way\n","""	// a whole exchange, as it was fought in front of the camera. He leads it (m.swap); every touch can be the last one
	template<class Fresh>
	int Exchange(Duel& d, gentity_t* e[2], const int before, const int now, const Fresh& fresh)
	{
		const FilmData& film = decks[DECK_STRIKES];
		const Move& m = *d.move;
		const auto npc = [&d](const int k) { return d.ent[k] != 0; };
		const auto wants = [&d](const int k, const int within) { return d.ent[k] == 0 && d.attackTime[k] && level.time - d.attackTime[k] < within; };
		const float frame = FilmFrame(d), own = Com_Clamp(0.5f, 1.5f, g_filmTempo->value);
		for (const HardEvent& v : film.events)
		{
			if (v.frame < m.first || v.frame > m.last || v.type != EV_TOUCH)
			{
				continue;
			}
			const int att = v.part, def = 1 - v.part;
			// four frames before the blades meet it is settled whether he gets his up
			if (before < v.frame - 4 && now >= v.frame - 4)
			{
				if (npc(def) ? Roll(0.10f * (1.2f - Skill(e[def]))) : !Parries(d, def, v.line))
				{
					const Move* l = FindOut(film.lands, v.line);
					Go(d, *l, Duel::LAND, att, Q_max(static_cast<float>(l->first), l->from - (v.frame - frame)), 100, d.rate / own);
					d.power = 1;
					return CHANGED;
				}
				if (npc(def))
				{
					d.perfect = false;
				}
			}
			if (v.frame <= before || v.frame > now)
			{
				continue;
			}
			FilmContact c = {};
			c.frame = v.frame;
			c.attacker = att;
			c.strength = 13;
			for (const FilmContact& x : film.contacts)
			{
				if (x.frame == v.frame)
				{
					VectorCopy(x.pos, c.pos);
				}
			}
			Clash(d, c);
			Heat(d, 0.07f);
			Drive(d, att, 0.05f);
			SeeAnswer(e[att], e[def], v.line, d.perfect ? TAPPED : HELD);
			if (!Defend(d, c))
			{
				return Broken(d, v.line, 1, att, 100);
			}
			// whoever has had enough of it strikes on his own, or he kicks his way out
			for (const int k : { def, att })
			{
				if (wants(k, 260) || npc(k) && v.frame > m.touch && Roll(0.05f + 0.08f * Fury()))
				{
					return fresh(k, 140, false);
				}
			}
			d.perfect = false;
			Bite(d, 40);
			return GOES_ON;
		}
		if (now >= m.from + 3)
		{
			for (const int k : { m.swap, 1 - m.swap })
			{
				if (wants(k, 250) || npc(k) && now > before && Roll(ByMood(e[k], 0.12f, 0.04f, 0.07f, 0.0f, 0.15f) * (0.5f + 0.5f * Fury())))
				{
					return fresh(k, 160, false);
				}
			}
		}
		return now >= m.last - 1 ? OVER : GOES_ON;
	}

	// a kick, a fist, a leap: what happens on the way
""")
open(p,'w').write(s)
s=open(p).read()
R("	template<class Fresh>\n	int Exchange(Duel& d, gentity_t* e[2], const int before, const int now, const Fresh& fresh)","	template<class Fresh, class Breathe>\n	int Exchange(Duel& d, gentity_t* e[2], const int before, const int now, const Fresh& fresh, const Breathe& breathe)")
R("		return now >= m.last - 1 ? OVER : GOES_ON;","		return now >= m.last - 1 ? breathe() : GOES_ON;")
R("		const int id = m.line, he = m.swap, other = 1 - he, line = HardLine(id);\n","		const int id = m.line, he = m.swap, other = 1 - he, line = HardLine(id);\n		if (id >= FX_CHARGE)\n		{\n			return Exchange(d, e, before, now, fresh, breathe);\n		}\n")
R("		const int att = m.part, def = 1 - att;\n		const float frame = FilmFrame(d);\n		const auto wants = [&d](const int k, const int within)\n		{","		const int att = m.part, def = 1 - att;\n		if (d.biteUntil && level.time >= d.biteUntil)\n		{\n			d.biteUntil = 0;\n			Pace(d, d.biteRate);\n		}\n		const float frame = FilmFrame(d);\n		const auto wants = [&d](const int k, const int within)\n		{")
R("	cvar_t* g_filmFalls = nullptr;\n","	cvar_t* g_filmFalls = nullptr;\n	cvar_t* g_filmWeight = nullptr;\n	cvar_t* g_filmExchange = nullptr;\n")
R("""		g_filmFalls = gi.cvar("g_filmFalls", "1", CVAR_ARCHIVE);""","""		g_filmWeight = gi.cvar("g_filmWeight", "1", CVAR_ARCHIVE);     // how much the blades stick at a touch and the swing gathers itself: 0 off, 2 a lot
		g_filmExchange = gi.cvar("g_filmExchange", "1", CVAR_ARCHIVE);     // whole exchanges out of the film and the stunt tests: 0 never, 1 now and then, 2 often
		g_filmFalls = gi.cvar("g_filmFalls", "1", CVAR_ARCHIVE);""")
# blows are felt
R("				G_AddEvent(b, EV_PAIN, 50);\n				WP_BlockPointsDrain(b, id == LK_FISTS ? 5 : 10);","				G_AddEvent(b, EV_PAIN, 50);\n				Bite(d, id == LK_FISTS ? 45 : 70);\n				WP_BlockPointsDrain(b, id == LK_FISTS ? 5 : 10);")
R("					Clash(d, c);\n					if (seen)\n					{\n						CGCam_Shake(0.35f, 200);","					Clash(d, c);\n					Bite(d, 70);\n					if (seen)\n					{\n						CGCam_Shake(0.35f, 200);")
# choosing one
R("	// a hard attack out of the guard, each to his taste. -1: an ordinary strike\n","""	// which exchange fits these two: the staff has its own, and nobody else can play them
	int AnyExchange(const gentity_t* man, const gentity_t* foe)
	{
		if (g_filmExchange->value <= 0)
		{
			return -1;
		}
		const int a = formNow[man->s.number], b = formNow[foe->s.number], who = personNow[man->s.number], other = personNow[foe->s.number];
		float w[MAX_HARD - FX_CHARGE] = {};
		if (a == FORM_STAFF && b != FORM_STAFF)
		{
			w[FX_STAIRS - FX_CHARGE] = other == OBIWAN ? 4.0f : 2.0f;
			w[FX_CORE - FX_CHARGE] = other == QUIGON ? 4.0f : 2.0f;
		}
		else if (a != FORM_STAFF && b != FORM_STAFF)
		{
			const bool makashi = who == DOOKU || a == FORM_MAKASHI;
			w[FX_CHARGE - FX_CHARGE] = makashi ? 0.5f : who == ANAKIN ? 5.0f : 3.0f;
			w[FX_CLOSE - FX_CHARGE] = makashi ? 0.3f : who == ANAKIN ? 3.0f : 2.0f;
			for (const int k : { FX_TURN, FX_PRESS, FX_WHEEL, FX_RIVALS })
			{
				w[k - FX_CHARGE] = makashi ? 3.0f : 1.0f;
			}
		}
		else
		{
			return -1;
		}
		static int last = -1;                                                  // not the same one twice in a row
		float sum = 0;
		for (int i = 0; i < MAX_HARD - FX_CHARGE; i++)
		{
			w[i] = i == last ? 0.0f : w[i];
			sum += w[i];
		}
		float x = Q_flrand(0.0f, sum);
		for (int i = 0; i < MAX_HARD - FX_CHARGE; i++)
		{
			x -= w[i];
			if (w[i] > 0 && x <= 0)
			{
				last = i;
				return FX_CHARGE + i;
			}
		}
		return -1;
	}

	// a hard attack out of the guard, each to his taste. -1: an ordinary strike
""")
R("""			return -1;
		}
		const float* w = likes[personNow[man->s.number]];""","""			return -1;
		}
		if (const int k = d.ent[0] == man->s.number ? 0 : 1; d.third < 0 && Roll(0.34f * g_filmExchange->value))
		{
			if (const int id = AnyExchange(man, Ent(d.ent[1 - k])); id >= 0)
			{
				return id;
			}
		}
		const float* w = likes[personNow[man->s.number]];""")
R("""		if (d.buttons[k] & BUTTON_BLOCK && level.time > d.hardTime)
		{""","""		if (d.buttons[k] & BUTTON_BLOCK && level.time > d.hardTime)
		{
			if (cmd.forwardmove > 40 && d.third < 0)
			{
				if (const int id = AnyExchange(Ent(d.ent[k]), Ent(d.ent[1 - k])); id >= 0)
				{
					return id;
				}
			}""")
open(p,'w').write(s)
