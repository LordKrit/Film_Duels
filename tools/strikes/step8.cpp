	enum { OVER, GOES_ON, CHANGED };

	void Heat(Duel& d, const float add)
	{
		d.heat = Com_Clamp(0.0f, 1.0f, d.heat + add);
	}

	// who drives whom: man k gains
	void Drive(Duel& d, const int k, const float add)
	{
		d.drive = Com_Clamp(-1.0f, 1.0f, d.drive + (k == 0 ? add : -add));
	}

	bool Shove(Duel& d, const int kind, const int victim, const int blend)
	{
		const Move* s = Pick(decks[DECK_STRIKES].shoves, kind, victim);
		if (!s)
		{
			return false;
		}
		d.shove = -1;
		d.shoveTime = level.time + 3500;
		gentity_t* man = Ent(d.ent[1 - victim]);
		if (kind == 0)
		{
			man->client->ps.forcePower = Q_max(0, man->client->ps.forcePower - 20);
		}
		Drive(d, 1 - victim, 0.5f);
		Go(d, *s, Duel::SHOVE, s->part, static_cast<float>(s->first), blend, 1.05f);
		return true;
	}

	// a stance is broken: arms wide, open for the next strike. What else it costs depends on the combat mode
	int Broken(Duel& d, const int line, const int who, const int striker, const int blend)
	{
		const Move* b = FindBreak(line, who);
		const int loser = who ? 1 - striker : striker;
		gentity_t* man = Ent(d.ent[loser]);
		gentity_t* other = Ent(d.ent[1 - loser]);
		const int mode = g_SerenityJediEngineMode ? g_SerenityJediEngineMode->integer : 0;
		playerState_t& ps = man->client->ps;
		ps.blockPoints = Q_max(ps.blockPoints, 25);
		G_AddEvent(man, EV_PAIN, 50);
		if (man->s.number == 0 || other->s.number == 0)
		{
			CGCam_Shake(0.6f, 250);
		}
		if (mode == 2 && other->s.number == 0)
		{
			G_StartStasisEffect_FORCE_LEVEL_1(other, MEF_NO_SPIN, 200, 0.3f, 0);  // the same short moment as in the normal fight
		}
		// Movie Duels modes: worn out he can lose his saber
		if (man->s.number != 0 && (mode == 1 && Q_irand(0, 99) < 15 || mode == 2 && ps.saberFatigueChainCount >= 13 && !Q_irand(0, 2)))
		{
			SabBeh_SaberShouldBeDisarmedBlocker(man, 0);
			Finish(d, -1);
			return OVER;
		}
		Heat(d, 0.1f);
		Drive(d, 1 - loser, 0.45f);
		Go(d, *b, Duel::BREAK, striker, static_cast<float>(b->first), blend, 1.0f);
		return CHANGED;
	}

	// they part: each steps back with his own flourish and takes his stance
	int Exit(Duel& d, const int blend)
	{
		const int want = PartOf(Ent(d.ent[0])) == 1 || PartOf(Ent(d.ent[1])) == 0 ? 1 : 0;
		const Move* pick = nullptr;
		int seen = 0;
		for (const Move& x : decks[DECK_STRIKES].exits)
		{
			if (x.from == want && !Q_irand(0, seen++))
			{
				pick = &x;
			}
		}
		if (!pick)
		{
			Finish(d, -1);
			return OVER;
		}
		Go(d, *pick, Duel::EXIT, pick->part, static_cast<float>(pick->first), blend, Q_flrand(0.98f, 1.1f));
		return CHANGED;
	}

	int StrikeStep(Duel& d, gentity_t* e[2], const int before, const int now)
	{
		const FilmData& film = decks[DECK_STRIKES];
		const Move& m = *d.move;
		const int att = m.part, def = 1 - att;
		const float frame = FilmFrame(d);
		const auto wants = [&d](const int k, const int within)
		{
			return d.ent[k] == 0 && d.attackTime[k] && level.time - d.attackTime[k] < within;
		};
		const auto npc = [&d](const int k) { return d.ent[k] != 0; };
		const auto forward = [&d, e](const int k) { return d.ent[k] == 0 && e[k]->client->usercmd.forwardmove > 40; };
		// left or right held, without attack: he wants to move round the other man. 0 left, 1 right, -1 neither
		const auto sideways = [&d, e, &npc](const int k)
		{
			if (npc(k))
			{
				return -1;
			}
			const usercmd_t& cmd = e[k]->client->usercmd;
			return abs(cmd.rightmove) > 40 && cmd.forwardmove > -20 && !(cmd.buttons & BUTTON_ATTACK) ? cmd.rightmove > 0 ? 1 : 0 : -1;
		};
		// the same strike with a step to the side: by the man who strikes, off the line of the other one, or by the man who parries
		const auto step = [&](const int who, const int from, const int line, const int swap) -> const Move*
		{
			const int to = line >= 1 && line <= 3 ? 0 : line >= 5 ? 1 : -1, other = 1 - who;
			int dir = -1;
			if (!npc(other))
			{
				dir = d.buttons[other] & BUTTON_BLOCK ? sideways(other) : -1;
			}
			const bool mine = to >= 0 && (npc(who) ? Roll(ByMood(e[who], 0.14f, 0.18f, 0.34f, 0.12f, 0.14f) + (PartOf(e[who]) == 1 ? 0.08f : 0.0f))
				: d.key[who] == line);
			if (dir < 0 && mine)
			{
				return Pick(film.steps[to], line, swap, from);
			}
			if (dir < 0 && npc(other) && Roll(ByMood(e[other], 0.08f, 0.15f, 0.20f, 0.26f, 0.05f)))
			{
				dir = Q_irand(0, 1);
			}
			return dir >= 0 ? Pick(film.sides[dir], line, swap, from) : nullptr;
		};
		// go on from the touch of this line. who: the man who strikes now
		const auto next = [&](const int who, int line, const int blend)
		{
			const int from = m.line;
			if (line < 0)
			{
				line = npc(who) ? ComboLine(e[who], e[1 - who], from) : -1;
			}
			if (line < 0)
			{
				line = AnyLine(from, e[who], e[1 - who]);
			}
			const Move* n = FindStrike(from, line, who == att ? 0 : 1);
			const bool counter = who != att;
			// the one who has the upper hand drives the other man back, strike by strike
			Drive(d, who, (counter ? 0.15f : 0.12f) + (forward(who) ? 0.12f : 0.0f) + (d.ent[1 - who] == 0 && d.away[1 - who] ? 0.12f : 0.0f)
				+ (e[1 - who]->client->ps.blockPoints < 40 ? 0.08f : 0.0f));
			const float mine = who == 0 ? d.drive : -d.drive;
			// light, medium, heavy: a strike is hard because he comes from further away and goes through it with his whole
			// weight. The player strikes hard by keeping attack pressed, or by going forward with it
			const bool keeps = !npc(who) && d.buttons[who] & BUTTON_ATTACK && d.attackTime[who] && level.time - d.attackTime[who] > 170;
			const int power = npc(who) ? Strength(d, e[who], e[1 - who]) : keeps ? 2 : forward(who) ? 1 : Q_irand(0, 1);
			if (!counter && (power == 2 || (npc(who) ? power == 1 && Roll(ByMood(e[who], 0.75f, 0.25f, 0.35f, 0.10f, 0.90f) + 0.2f * mine) : power == 1 && (forward(who) || mine > 0.0f || Q_irand(0, 99) < 45))))
			{
				if (const Move* p = Pick(film.presses, line, -1, from))
				{
					n = p;
				}
			}
			if (const Move* s = power == 2 ? nullptr : step(who, from, line, who == att ? 0 : 1))
			{
				n = s;
			}
			// every counter and every push forward turns it up
			Heat(d, (counter ? 0.12f : 0.05f) + (forward(who) ? 0.06f : 0.0f));
			d.attackTime[who] = 0;
			d.chain++;
			d.run = counter ? 1 : d.run + 1;
			d.grace = d.free = false;
			SeeStrike(e[who], e[1 - who], line);
			d.tired[who] = 0;
			// two strikes in a row are never of the same length
			static constexpr float pace[3] = { 1.13f, 1.0f, 0.93f };
			const int hold = Hold(d, who, 1 - who, power);                         // before Go: it may turn the two round
			Go(d, *n, Duel::SWING, who, static_cast<float>(n->first), blend, Tempo(d) * pace[power]);
			d.power = power;
			d.hold = hold;
			d.holdUntil = 0;
			d.counter = counter;
			return static_cast<int>(CHANGED);
		};
		// a new strike out of the guard
		const auto fresh = [&](const int who, const int blend, const bool open)
		{
			const int line = d.ent[who] == 0 && d.key[who] >= 0 ? d.key[who] : AnyLine(m.line, e[who], e[1 - who]);
			d.attackTime[who] = 0;
			d.chain = 0;
			d.run = 1;
			d.burst = Burst(d, e[who]);
			d.waits = 0;
			SeeStrike(e[who], e[1 - who], line);
			d.grace = d.counter = false;
			const Move* n = open ? FindOut(film.lands, line) : FindStrike(-1, line, 0);
			if (const Move* s = open ? nullptr : step(who, -1, line, 0))
			{
				n = s;
			}
			Go(d, *n, open ? Duel::LAND : Duel::SWING, who, static_cast<float>(n->first), blend, Tempo(d) * (open ? 1.1f : 1.0f));
			d.free = open;
			d.power = open ? 2 : 1;
			d.hold = d.holdUntil = 0;
			d.tired[0] = d.tired[1] = 0;
			return static_cast<int>(CHANGED);
		};
		// after a burst: at once into the next one, back and after him, a turn, a wait, or apart
		const auto wait = [&](const Move* w, const int blend, const float rate)
		{
			Go(d, *w, Duel::CIRCLE, w->part, static_cast<float>(w->first), blend, rate);
			return static_cast<int>(CHANGED);
		};
		// round the other man, step by step. on: he is already on his way
		const auto strafe = [&](const int k, const int dir, const bool on, const int blend)
		{
			return wait(Pick(film.strafes, dir, k, on ? 1 : 0), blend, Q_flrand(1.08f, 1.16f));
		};
		const auto breathe = [&]()
		{
			const int mace = PartOf(e[0]) == 1 || PartOf(e[1]) == 0 ? 1 : 0;
			const bool player = !npc(0) || !npc(1);
			const float lead = fabsf(d.drive);
			const int loser = d.drive > 0 ? 1 : 0;
			d.drive *= 0.85f;
			for (const int k : { 0, 1 })
			{
				Mood(e[k], e[1 - k], false);
			}
			// the Force: to get air, or because he can
			for (const int k : { 0, 1 })
			{
				if (npc(k) && level.time > d.shoveTime && e[k]->client->ps.forcePower >= 20 && Roll((PartOf(e[k]) == 1 ? 1.0f : 0.3f) * ByMood(e[k], 0.06f, 0.05f, 0.20f, 0.30f, 0.08f)) && Shove(d, 0, 1 - k, 110))
				{
					return static_cast<int>(CHANGED);
				}
			}
			// his guard is low: he makes room and gets it back
			for (const int k : { 0, 1 })
			{
				if (npc(k) && minds[e[k]->s.number].mood == Mind::RECOVER && Roll(0.65f))
				{
					return wait(Pick(film.retreats, Roll(0.8f) ? 0 : 1, k), 120, 1.15f);
				}
			}
			if (lead > 0.12f && Roll(npc(1 - loser) ? ByMood(e[1 - loser], 0.70f, 0.40f, 0.45f, 0.10f, 0.80f) : 0.6f))
			{
				return wait(Pick(film.retreats, Roll(0.85f) ? 0 : 1, loser), 120, Q_flrand(1.0f, 1.2f));   // he gives ground, the other man comes after
			}
			for (const int k : { 0, 1 })
			{
				if (sideways(k) >= 0)
				{
					return strafe(k, sideways(k), false, 120);
				}
			}
			if (Q_irand(0, 99) < (player ? 13 : 10) - static_cast<int>(9 * d.heat))
			{
				return Exit(d, 120);
			}
			// who goes in again, and at once?
			for (const int k : { d.drive > 0 ? 0 : 1, d.drive > 0 ? 1 : 0 })
			{
				if (npc(k) && Roll(ByMood(e[k], 0.50f, 0.08f, 0.30f, 0.0f, 0.65f)))
				{
					return fresh(k, 140, false);
				}
			}
			if (Roll(0.35f))
			{
				return strafe(npc(0) && (!npc(1) || Q_irand(0, 1)) ? 0 : 1, Q_irand(0, 1), false, 130);
			}
			return Roll(0.6f) ? wait(Pick(film.holds, -1, -1, mace), 120, Q_flrand(0.95f, 1.15f)) : wait(Pick(film.circles, -1, -1), 120, Q_flrand(0.95f, 1.15f));
		};
		// asked for by the player: 0 Force push, 1 kick, 2 the hilt
		const auto asked = [&](const int within)
		{
			for (const int k : { 0, 1 })
			{
				if (!npc(k) && d.shove >= 0 && level.time - d.shoveAsk < within && level.time > d.shoveTime && (d.shove || e[k]->client->ps.forcePower >= 20))
				{
					return k;
				}
			}
			return -1;
		};
		if ((d.jump[0] > 60 || d.jump[1] > 60) && !(d.phase == Duel::DODGE && d.evade == 3))
		{
			if (d.phase == Duel::OUT || d.phase == Duel::CIRCLE || d.phase == Duel::EXIT || d.phase == Duel::DODGE)
			{
				Finish(d, -1);                                                     // away with a jump
				return OVER;
			}
		}

		switch (d.phase)
		{
		case Duel::SWING:
		{
			// a feint: in the wind-up the strike turns into another one, from the other side
			const float way = (frame - m.first) / Q_max(1, m.touch - m.first);
			const auto in = [&m](const std::vector<Move>& list) { return !list.empty() && &m >= list.data() && &m < list.data() + list.size(); };
			const bool stepping = in(film.steps[0]) || in(film.steps[1]);
			const bool chained = in(film.strikes) || stepping;
			// left or right held with block: he parries on the move, also if he thought of it a little late
			if (!d.settled && way < 0.42f && d.buttons[def] & BUTTON_BLOCK && sideways(def) >= 0 && (in(film.strikes) || in(film.presses) || stepping))
			{
				if (const Move* n = Pick(film.sides[sideways(def)], m.line, m.from < 0 ? 0 : in(film.presses) ? 0 : m.swap, m.from))
				{
					const bool counter = d.counter, grace = d.grace, feinted = d.feinted, rolled = d.feintRolled;
					Go(d, *n, Duel::SWING, att, n->first + way * (n->touch - n->first), 90, d.rate / Com_Clamp(0.5f, 1.5f, g_filmTempo->value));
					d.counter = counter;
					d.grace = grace;
					d.feinted = feinted;
					d.feintRolled = rolled;
					return CHANGED;
				}
			}
			// the blade is behind him and stays there for a moment: a heavy strike shows itself, and whoever taps or jumps by rhythm is early
			if (d.hold > 0 && !d.settled && now >= m.touch - 5)
			{
				if (!d.holdUntil)
				{
					d.holdUntil = level.time + d.hold;
					const bool counter = d.counter, grace = d.grace, feinted = d.feinted;
					const int until = d.holdUntil, hold = d.hold;
					Go(d, m, Duel::SWING, att, frame, 40, 0.22f / Com_Clamp(0.5f, 1.5f, g_filmTempo->value));
					d.counter = counter;
					d.grace = grace;
					d.feinted = feinted;
					d.feintRolled = true;
					d.hold = hold;
					d.holdUntil = until;
					return CHANGED;
				}
				if (level.time < d.holdUntil && now < m.touch - 4)
				{
					return GOES_ON;
				}
				const bool counter = d.counter, grace = d.grace, feinted = d.feinted;
				Go(d, m, Duel::SWING, att, Q_min(frame, m.touch - 4.05f), 40, Tempo(d) * 1.08f);
				d.counter = counter;
				d.grace = grace;
				d.feinted = feinted;
				d.feintRolled = true;
				d.hold = d.holdUntil = 0;
				return CHANGED;
			}
			if (!d.feinted && !d.settled && chained && way > 0.26f && way < 0.50f)
			{
				bool feint = false;
				int line = -1;
				if (npc(att))
				{
					if (!d.feintRolled)
					{
						d.feintRolled = true;
						const Mind& mm = MindOf(e[att], e[def]);
						const float s = Skill(e[att]);
						feint = Roll((0.3f + 0.9f * s) * ByMood(e[att], 0.07f, 0.10f, 0.24f, 0.03f, 0.10f) + s * Q_max(0.22f * mm.taps, 0.30f * mm.evades));
					}
				}
				else if (d.blockTime[att] > d.startTime && level.time - d.blockTime[att] < 200)
				{
					feint = true;                                                  // block, tapped in his own wind-up
					line = LineOf(e[att]->client->usercmd);
				}
				if (feint)
				{
					static constexpr int side[LINES] = { 0, -1, -1, -1, 1, 1, 1, 1 };
					for (int i = 0; i < 12 && (line < 0 || line == m.line || side[line] == side[m.line]); i++)
					{
						line = AnyLine(m.line, e[att], e[def]);
					}
					const Move* n = line == m.line ? nullptr : FindStrike(m.from, line, m.swap);
					if (n)
					{
						const bool counter = d.counter, grace = d.grace;
						d.blockTime[att] = 0;
						Go(d, *n, Duel::SWING, att, n->first + 0.20f * (n->touch - n->first), 110, d.rate / Com_Clamp(0.5f, 1.5f, g_filmTempo->value) * 1.08f);
						d.counter = counter;
						d.grace = grace;
						d.feinted = true;
						return CHANGED;
					}
				}
			}
			if (!d.settled && now < m.touch - 4 && level.time > d.dodgeTime)
			{
				// 0 duck, 1 lean back, 2 slip aside, 3 leap over it, 4 turn away; -1 spring back; -2 stays
				int kind = -2;
				if (npc(def))
				{
					// he sees it coming or he does not. Which way he goes depends on the strike: he takes one that helps
					if (before < m.touch - 7 && now >= m.touch - 7)
					{
						const Mind& mm = MindOf(e[def], e[att]);
						const float s = Skill(e[def]);
						const float base = ByMood(e[def], 0.07f, 0.08f, 0.17f, 0.24f, 0.05f) + (PartOf(e[def]) == 1 ? 0.06f : 0.0f);
						if (Roll(base * (0.55f + 0.7f * s) + 0.14f * s * Expects(mm, m.line) + (d.power == 2 ? 0.10f * s : 0.0f) - (d.feinted ? 0.06f : 0.0f)))
						{
							const Move* o = Roll(0.72f) ? Pick(film.evades, m.line, -1) : nullptr;
							kind = o ? o->swap : -1;
						}
					}
				}
				else if (!(d.buttons[def] & BUTTON_BLOCK))
				{
					const auto fresh_ = [](const int t) { return t && level.time - t < 320; };
					if (fresh_(d.duck))
					{
						kind = 0;
					}
					else if (fresh_(d.leap))
					{
						kind = 3;
					}
					else if (fresh_(d.back[def]))
					{
						kind = fresh_(d.side) ? 4 : Q_irand(0, 99) < 45 ? -1 : 1;
					}
					else if (fresh_(d.side))
					{
						kind = 2;
					}
				}
				if (kind > -2)
				{
					// not every move helps against every line: then he takes one that does
					const Move* o = kind >= 0 ? Pick(film.evades, m.line, kind) : nullptr;
					if (!o && (kind == 0 || kind == 2 || kind == 3))
					{
						o = Pick(film.evades, m.line, -1);
					}
					d.evade = o ? o->swap : -1;
					if (!o)
					{
						o = FindOut(film.dodges, m.line);
					}
					d.evadeLine = m.line;
					d.back[def] = d.duck = d.side = d.leap = 0;
					d.tired[def]++;                                                // the third in a row costs breath: the next one takes longer
					d.dodgeTime = level.time + (npc(def) ? 1800 : 500 + 400 * Q_min(d.tired[def], 4));
					WP_BlockPointsDrain(e[def], 2 + 2 * Q_min(d.tired[def], 4));
					SeeAnswer(e[att], e[def], m.line, EVADED);
					d.offEnt = d.ent[att];
					d.off = level.time + 900;
					G_SoundOnEnt(e[def], CHAN_BODY, "sound/weapons/melee/swing4.wav");
					Go(d, *o, Duel::DODGE, att, Q_max(static_cast<float>(o->first), o->from - (m.touch - frame)), 90, d.rate / Com_Clamp(0.5f, 1.5f, g_filmTempo->value));
					return CHANGED;
				}
			}
			if (!d.settled && now >= m.touch - 4)
			{
				// just before the touch it is settled whether he parries
				const bool parried = Parries(d, def, m.line), perfect = d.perfect;
				d.settled = true;
				if (!parried)
				{
					const Move* l = FindOut(film.lands, m.line);
					Go(d, *l, Duel::LAND, att, Q_max(static_cast<float>(l->first), l->from - (m.touch - frame)), 80, d.rate / Com_Clamp(0.5f, 1.5f, g_filmTempo->value));
					return CHANGED;
				}
				d.perfect = perfect;
				const int guard = e[def]->client->ps.blockPoints;
				// not always the same parry: the blade hanging from one hand, or behind his back
				if (const Move* g = Pick(film.guards, m.line, -1); g && !(m.line == 0 && guard < 60) && Roll((g->swap ? 0.09f : 0.15f) + (npc(def) && PartOf(e[def]) == 1 ? 0.06f : 0.0f)))
				{
					const bool counter = d.counter;
					Go(d, *g, Duel::GUARD, att, Q_max(static_cast<float>(g->first), g->from - (m.touch - frame)), 80, d.rate / Com_Clamp(0.5f, 1.5f, g_filmTempo->value));
					d.perfect = perfect;
					d.counter = counter;
					return CHANGED;
				}
				if (m.line == 0 && !perfect && guard < 60 && Q_irand(0, 99) < 70)
				{
					const Move& n = film.knees[0];
					Go(d, n, Duel::KNEE, att, Q_max(static_cast<float>(n.first), n.from - (m.touch - frame)), 80, d.rate / Com_Clamp(0.5f, 1.5f, g_filmTempo->value));
					return CHANGED;
				}
			}
			if (now < m.touch)
			{
				return GOES_ON;
			}
			FilmContact c = {};
			c.frame = m.touch;
			c.attacker = att;
			c.strength = 10;
			for (const FilmContact& x : film.contacts)
			{
				if (x.frame == m.touch)
				{
					VectorCopy(x.pos, c.pos);
					c.strength = x.strength;
				}
			}
			c.strength += static_cast<int>(5 * d.heat) + (d.power == 2 ? 12 : d.power == 0 ? -5 : 0);
			Clash(d, c);
			if (d.power == 2 && (!npc(0) || !npc(1)))
			{
				CGCam_Shake(0.16f, 130);
			}
			if (d.power == 2 && !d.perfect)
			{
				Drive(d, att, 0.14f);                                              // he holds it, but it pushes him back
			}
			d.tired[def] = 0;
			SeeAnswer(e[att], e[def], m.line, d.perfect ? TAPPED : HELD);
			if (d.perfect)
			{
				d.blockTime[def] = level.time;
			}
			const int mode = g_SerenityJediEngineMode ? g_SerenityJediEngineMode->integer : 0;
			if (!Defend(d, c))
			{
				return Broken(d, m.line, 1, att, 60);                              // his guard is worn down
			}
			if (d.perfect)
			{
				// a perfect parry costs the man who struck
				WP_BlockPointsDrain(e[att], (mode ? 8 : 4) + (d.power == 2 ? 5 : 0));   // the harder he struck, the more it takes out of him
				if (d.counter && (mode || e[att]->client->ps.blockPoints < 60) || e[att]->client->ps.blockPoints <= 3)
				{
					return Broken(d, m.line, 0, att, 60);                          // his counter is broken, and his stance with it
				}
			}
			// out of the clash: a kick, the hilt, the Force
			if (const int k = asked(400); k >= 0 && Shove(d, d.shove, 1 - k, 110))
			{
				return CHANGED;
			}
			if (npc(att) && level.time > d.shoveTime && d.chain > 2
				&& Roll((0.5f + 0.7f * Skill(e[att])) * (ByMood(e[att], 0.03f, 0.02f, 0.06f, 0.05f, 0.03f) + 0.03f * d.heat + 0.10f * Q_max(0.0f, MindOf(e[att], e[def]).holds - 0.55f)))
				&& Shove(d, PartOf(e[att]) == 1 ? 1 : Q_irand(1, 2), def, 110))
			{
				return CHANGED;
			}
			// blades lock when both press on
			if ((m.line == 0 || m.line == 1 || m.line == 7) && d.heat > 0.35f && level.time > d.lockTime)
			{
				const bool press = (npc(att) || wants(att, 400) || d.buttons[att] & BUTTON_ATTACK) && (npc(def) || d.buttons[def] & BUTTON_BLOCK || wants(def, 300));
				if (press && Q_irand(0, 99) < 35 + static_cast<int>(30 * d.heat))
				{
					const Move& l = film.locks[0];
					d.lockTime = level.time + 9000;
					d.balance = 0;
					d.push[0] = d.push[1] = 0;
					Go(d, l, Duel::LOCK, att, static_cast<float>(l.first), 90, 1.0f);
					G_Sound(e[0], G_SoundIndex(va("sound/weapons/saber/saberlock%d.mp3", Q_irand(1, 9))));
					return CHANGED;
				}
			}
			// the touch: whoever is ready goes on, the man with the perfect parry first
			if (npc(def) ? d.perfect && Roll(0.42f + 0.38f * Skill(e[def]) + 0.25f * Expects(MindOf(e[def], e[att]), m.line) + ByMood(e[def], 0.05f, 0.18f, 0.0f, -0.25f, 0.10f)) : d.perfect && wants(def, 350))
			{
				return next(def, npc(def) ? -1 : d.key[def], 60);
			}
			const bool breath = d.chain >= d.burst;
			const float mine = att == 0 ? d.drive : -d.drive;
			if (npc(att) ? !breath && Roll(g_filmChain->value / 65.0f * ByMood(e[att], 0.84f, 0.50f, 0.64f, 0.25f, 0.92f) + 0.12f * d.heat + 0.18f * mine - 0.05f * d.run) : wants(att, 450))
			{
				return next(att, npc(att) ? -1 : d.key[att], 60);
			}
			if (npc(def) && !breath && Roll(ByMood(e[def], 0.72f, 0.66f, 0.55f, 0.15f, 0.80f) + 0.10f * d.heat - (npc(att) ? 0.0f : 0.12f * (1.0f - Skill(e[def])))))
			{
				return next(def, -1, 60);                                         // the pressure is off: he strikes back
			}
			const Move* o = FindOut(film.outs, m.line);
			Go(d, *o, Duel::OUT, att, static_cast<float>(o->first), 60, 1.0f);
			return CHANGED;
		}
		case Duel::OUT:
		{
			Heat(d, -0.003f * (now - before));
			// the blades have just met: a late press still goes on from here, by either man
			for (const int k : { att, def })
			{
				if (now - m.first <= 7 && wants(k, 200))
				{
					return next(k, d.key[k], 100);
				}
			}
			if (const int k = asked(250); k >= 0 && Shove(d, d.shove, 1 - k, 120))
			{
				return CHANGED;
			}
			for (const int k : { att, def })
			{
				if (now - m.first > 7 && wants(k, 200))
				{
					return fresh(k, 140, false);
				}
				if (now - m.first > 5 && d.back[k] && level.time - d.back[k] < 250)
				{
					d.back[k] = 0;                                                 // he gives ground. Still holding back at the end of it, he is out
					Drive(d, 1 - k, 0.15f);
					return wait(Pick(film.retreats, level.time - d.side < 250 ? 1 : 0, k), 130, 1.1f);
				}
			}
			for (const int k : { att, def })
			{
				if (now - m.first > 5 && sideways(k) >= 0)
				{
					return strafe(k, sideways(k), false, 130);
				}
			}
			if (now >= m.last - 1)
			{
				return breathe();
			}
			return GOES_ON;
		}
		case Duel::CIRCLE:
		{
			const bool strafing = !film.strafes.empty() && &m >= film.strafes.data() && &m < film.strafes.data() + film.strafes.size();
			Heat(d, -0.003f * (now - before));
			for (int f = before + 1; f <= now; f++)
			{
				for (const int k : { 0, 1 })
				{
					playerState_t& ps = e[k]->client->ps;
					if (f % 3 == 0 && ps.blockPoints < 100)
					{
						ps.blockPoints++;
					}
				}
			}
			const bool retreat = &m >= film.retreats.data() && &m < film.retreats.data() + film.retreats.size();
			if (now >= m.touch)
			{
				if (const int k = asked(250); k >= 0 && Shove(d, d.shove, 1 - k, 120))
				{
					return CHANGED;
				}
				for (const int k : { 0, 1 })
				{
					if (wants(k, 200) || npc(k) && now > before && Roll(ByMood(e[k], 0.055f, 0.008f, 0.030f, 0.0f, 0.075f)))
					{
						return fresh(k, 160, false);
					}
				}
			}
			for (const int k : { 0, 1 })
			{
				if (!retreat && d.back[k] && level.time - d.back[k] < 250)
				{
					d.back[k] = 0;
					return wait(Pick(film.retreats, level.time - d.side < 250 ? 1 : 0, k), 130, 1.1f);
				}
			}
			for (const int k : { 0, 1 })
			{
				const int dir = sideways(k);
				if (dir < 0 || retreat && now < m.touch)
				{
					continue;
				}
				if (!strafing || m.swap != k || m.line != dir && now > m.first + 4)
				{
					return strafe(k, dir, false, 140);
				}
				if (now >= m.last - 1)
				{
					const int other = 1 - k;
					Mood(e[other], e[k], false);
					if (npc(other) && Roll(ByMood(e[other], 0.34f, 0.12f, 0.24f, 0.0f, 0.45f)))
					{
						return fresh(other, 130, false);
					}
					return strafe(k, dir, true, 50);
				}
			}
			if (strafing && npc(m.swap) && now >= m.last - 1 && Roll(0.35f))
			{
				return strafe(m.swap, m.line, true, 50);
			}
			if (now >= m.last - 1)
			{
				if (d.away[0] > 300 || d.away[1] > 300)
				{
					return Exit(d, 130);
				}
				for (const int k : { 0, 1 })
				{
					Mood(e[k], e[1 - k], false);
				}
				if (retreat && npc(1 - m.swap) && Roll(ByMood(e[1 - m.swap], 0.90f, 0.45f, 0.60f, 0.10f, 0.95f)))
				{
					Drive(d, 1 - m.swap, 0.25f);
					return fresh(1 - m.swap, 140, false);
				}
				// one who waits lets the other man come. But not for ever
				const int who = npc(0) && (!npc(1) || Q_irand(0, 1)) ? 0 : 1;
				if (npc(who) && d.waits < 2 && Roll(ByMood(e[who], 0.05f, 0.75f, 0.35f, 0.85f, 0.0f)))
				{
					d.waits++;
					const int mace = PartOf(e[0]) == 1 || PartOf(e[1]) == 0 ? 1 : 0;
					if (Roll(0.4f))
					{
						return strafe(who, Q_irand(0, 1), false, 140);
					}
					return Roll(0.5f) ? wait(Pick(film.holds, -1, -1, mace), 140, Q_flrand(0.9f, 1.1f)) : wait(Pick(film.circles, -1, -1), 140, Q_flrand(0.9f, 1.1f));
				}
				if (npc(who))
				{
					return fresh(who, 140, false);
				}
				return Exit(d, 120);
			}
			return GOES_ON;
		}
		case Duel::KNEE:
		{
			if (before < m.touch && now >= m.touch)
			{
				FilmContact c = {};
				c.attacker = att;
				c.strength = 16;
				for (const FilmContact& x : film.contacts)
				{
					if (x.frame == m.touch)
					{
						VectorCopy(x.pos, c.pos);
					}
				}
				Clash(d, c);
				Drive(d, att, 0.4f);
				if (!Defend(d, c))
				{
					return Broken(d, 0, 1, att, 100);
				}
			}
			if (now > m.touch + 5)
			{
				// down there he is quick on his feet again, but the other man stands over him
				if (const int k = asked(300); k >= 0 && Shove(d, d.shove, 1 - k, 140))
				{
					return CHANGED;
				}
				if (npc(att) ? now > before && Q_irand(0, 99) < 5 : wants(att, 300))
				{
					return fresh(att, 170, false);
				}
				if (now > m.touch + 12 && (npc(def) ? now > before && Q_irand(0, 99) < 6 : wants(def, 300)))
				{
					return fresh(def, 160, false);
				}
			}
			if (now >= m.last - 1)
			{
				return breathe();
			}
			return GOES_ON;
		}
		case Duel::GUARD:
		{
			if (before < m.touch && now >= m.touch)
			{
				FilmContact c = {};
				c.attacker = att;
				c.strength = 12 + static_cast<int>(4 * d.heat) + (d.power == 2 ? 8 : 0);
				for (const FilmContact& x : film.contacts)
				{
					if (x.frame == m.touch)
					{
						VectorCopy(x.pos, c.pos);
					}
				}
				Clash(d, c);
				SeeAnswer(e[att], e[def], m.line, d.perfect ? TAPPED : HELD);
				if (d.perfect)
				{
					d.blockTime[def] = level.time;
					WP_BlockPointsDrain(e[att], 6);
				}
				if (!Defend(d, c))
				{
					return Broken(d, m.line, 1, att, 100);
				}
			}
			// straight out of it into his own strike
			if (now >= m.touch + 3 && now <= m.touch + 8 && (npc(def) ? now > before && Roll((0.12f + 0.25f * Skill(e[def])) * ByMood(e[def], 1.0f, 1.3f, 1.2f, 0.3f, 1.2f)) : wants(def, 400)))
			{
				if (const Move* r = Pick(film.answers, -1, m.swap, m.line))
				{
					Heat(d, 0.12f);
					Drive(d, def, 0.18f);
					d.attackTime[def] = 0;
					d.chain++;
					d.run = 1;
					SeeStrike(e[def], e[att], r->line);
					d.power = 1;
					d.hold = d.holdUntil = 0;
					Go(d, *r, Duel::SWING, def, static_cast<float>(r->first), 60, Tempo(d));
					d.counter = true;
					return CHANGED;
				}
			}
			if (now >= m.touch + 1 && (npc(att) ? now > before && Roll(0.10f * ByMood(e[att], 1.0f, 0.4f, 0.7f, 0.1f, 1.4f)) : wants(att, 450)))
			{
				return next(att, npc(att) ? -1 : d.key[att], 110);
			}
			if (now >= m.last - 1)
			{
				return breathe();
			}
			return GOES_ON;
		}
		case Duel::SHOVE:
		{
			const int victim = m.swap, other = 1 - victim;
			if (before < m.touch && now >= m.touch)
			{
				const int kind = m.line;
				vec3_t dir;
				VectorSubtract(e[victim]->currentOrigin, e[other]->currentOrigin, dir);
				dir[2] = 0;
				VectorNormalize(dir);
				if (kind == 0)
				{
					G_Sound(e[other], G_SoundIndex("sound/weapons/force/push.mp3"));
				}
				else
				{
					G_Sound(e[victim], G_SoundIndex(va("sound/weapons/melee/punch%d", Q_irand(1, 4))));
					if (g_filmDamage->integer > 0)
					{
						G_Damage(e[victim], e[other], e[other], dir, e[victim]->currentOrigin, Q_max(1, g_filmDamage->integer / 4), DAMAGE_NO_KNOCKBACK | DAMAGE_NO_ARMOR, MOD_MELEE, HL_CHEST);
					}
				}
				G_AddEvent(e[victim], EV_PAIN, 50);
				WP_BlockPointsDrain(e[victim], 10);
				if (!npc(0) || !npc(1))
				{
					CGCam_Shake(0.5f, 220);
				}
				if (e[victim]->health <= 0)
				{
					Finish(d, -1);
					return OVER;
				}
			}
			if (now >= m.last - 1)
			{
				// he catches himself with a flourish and that is the end of it, or the other man comes straight after him
				const int mace = PartOf(e[0]) == 1 || PartOf(e[1]) == 0 ? 1 : 0;
				const bool after = wants(other, 500) || forward(other) || npc(other) && Roll(ByMood(e[other], 0.55f, 0.25f, 0.30f, 0.05f, 0.75f));
				const Move* t = after ? nullptr : Pick(film.tumbles, -1, victim, mace);
				if (t)
				{
					Go(d, *t, Duel::EXIT, t->part, static_cast<float>(t->first), 70, 1.05f);
					return CHANGED;
				}
				return wait(Pick(film.recovers, -1, victim), 70, 1.15f);
			}
			return GOES_ON;
		}
		case Duel::DODGE:
		{
			// it goes past him: straight out of the evasion into his own strike
			if (d.evade >= 0 && now >= m.from + 4 && now <= m.from + 9 && (npc(def) ? now > before && Roll(0.10f + 0.24f * Skill(e[def])) : wants(def, 400)))
			{
				if (const Move* r = Pick(film.ripostes, -1, d.evade, d.evadeLine))
				{
					Heat(d, 0.10f);
					Drive(d, def, 0.3f);
					d.attackTime[def] = 0;
					d.chain = 0;
					d.run = 1;
					d.burst = Burst(d, e[def]);
					d.grace = d.free = false;
					d.power = 1;
					d.hold = d.holdUntil = 0;
					Go(d, *r, Duel::SWING, def, static_cast<float>(r->first), 60, Tempo(d));
					d.counter = false;
					return CHANGED;
				}
			}
			if (now >= m.from + 3 && (npc(def) ? now > before && Roll(0.05f + 0.12f * Skill(e[def])) : wants(def, 300)))
			{
				Heat(d, 0.08f);
				return fresh(def, 150, false);
			}
			if (now >= m.from + 9 && (npc(att) ? now > before && Q_irand(0, 99) < 10 : wants(att, 250)))
			{
				return fresh(att, 170, false);
			}
			if (now >= m.last - 1)
			{
				return d.away[def] > 300 ? Exit(d, 120) : breathe();
			}
			return GOES_ON;
		}
		case Duel::BREAK:
		{
			const int loser = m.swap ? def : att, winner = 1 - loser;
			if (now >= m.first + 5 && now < m.touch + 9 && (npc(winner) ? now > before && Roll(0.05f + 0.16f * Skill(e[winner])) : wants(winner, 350)))
			{
				return fresh(winner, 150, true);
			}
			if (now >= m.last - 1)
			{
				return Exit(d, 120);
			}
			return GOES_ON;
		}
		case Duel::LOCK:
		{
			if (d.lockFrame < 0)
			{
				if (now < m.touch)
				{
					return GOES_ON;
				}
				d.lockFrame = m.from + (m.last - m.from) * 0.5f;
				d.startTime = level.time;
				d.blend = 1;
				VectorCopy(e[0]->currentOrigin, d.from[0]);
				VectorCopy(e[1]->currentOrigin, d.from[1]);
				d.lockSpark = 0;
				return GOES_ON;
			}
			// push: attack again and again, forward helps
			const float dt = Q_min(level.time - level.previousTime, 100) * 0.001f;
			float power[2];
			for (int k = 0; k < 2; k++)
			{
				if (npc(k))
				{
					power[k] = dt * (0.20f + 0.36f * Skill(e[k]) + 0.25f * sinf(level.time * 0.0031f + k * 2.0f) + Q_flrand(-0.3f, 0.5f));
				}
				else
				{
					power[k] = 0.13f * d.push[k] + (forward(k) ? 0.18f * dt : 0.0f);
				}
				d.push[k] = 0;
			}
			d.balance = Com_Clamp(-1.0f, 1.0f, d.balance + power[att] - power[def]);
			const float to = m.last + (d.balance + 1.0f) * 0.5f * (m.from - m.last) + 0.7f * sinf(level.time * 0.021f);
			d.lockFrame += (Com_Clamp(static_cast<float>(m.from), static_cast<float>(m.last), to) - d.lockFrame) * Q_min(1.0f, dt * 9.0f);
			Heat(d, 0.12f * dt);
			if (level.time > d.lockSpark)
			{
				d.lockSpark = level.time + Q_irand(110, 190);
				FilmContact c = {};
				c.attacker = att;
				c.strength = 6;
				for (const FilmContact& x : film.contacts)
				{
					if (x.frame <= static_cast<int>(d.lockFrame))
					{
						VectorCopy(x.pos, c.pos);
					}
				}
				Clash(d, c);
			}
			const int held = level.time - d.startTime;
			if (held > 500 && fabsf(d.balance) >= 1.0f || held > 2600)
			{
				// the loser's stance is broken
				const int loser = d.balance >= 0 ? def : att, winner = 1 - loser;
				const int ask = asked(900) == winner ? d.shove : -1;
				const int roll = ask >= 0 ? ask : Q_irand(0, 99) < 60 ? Q_irand(1, 2) : -1;
				if (roll >= 0 && Shove(d, roll, loser, 120))
				{
					return CHANGED;                                                // the kick, or the hilt in his face
				}
				return Broken(d, 0, loser == def ? 1 : 0, att, 130);
			}
			return GOES_ON;
		}
		case Duel::EXIT:
		{
			// the flourish belongs to him, but he may cut it short
			const float part = (now - m.first) / static_cast<float>(Q_max(1, m.last - m.first));
			for (int k = 0; k < 2; k++)
			{
				if (npc(k))
				{
					continue;
				}
				const usercmd_t& cmd = e[k]->client->usercmd;
				if (part > 0.4f && wants(k, 200) || part > 0.75f && (cmd.forwardmove || cmd.rightmove))
				{
					Finish(d, -1);
					return OVER;
				}
			}
			if (now >= m.last - 1)
			{
				Finish(d, -1);
				return OVER;
			}
			return GOES_ON;
		}
		case Duel::LAND:
			break;
		}
		// he is hit
		if (before < m.touch && now >= m.touch)
		{
			Struck(d, e[att], e[def]);
			SeeAnswer(e[att], e[def], m.line, HIT);
			Mood(e[def], e[att], Roll(0.5f));
			Drive(d, att, 0.5f);
			if (e[def]->health <= 0)
			{
				Finish(d, -1);
				return OVER;
			}
		}
		if (now > m.touch + 12 && (wants(att, 250) || npc(att) && now > before && Roll(ByMood(e[att], 0.08f, 0.02f, 0.04f, 0.0f, 0.12f))))
		{
			return fresh(att, 160, false);
		}
		if (now >= m.last - 1)
		{
			return Q_irand(0, 99) < 25 ? Exit(d, 120) : breathe();
		}
		return GOES_ON;
	}
