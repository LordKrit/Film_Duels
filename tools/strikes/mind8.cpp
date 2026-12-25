	// ---------------------------------------------------------------- the other man's head
	// What he knows about the man in front of him, what he is up to, and how good he is.
	struct Mind
	{
		int foe = -1;
		float lines[LINES] = {};             // how often the other one uses each line, the last ones count most
		float landed[LINES] = {};            // what got through to him, and what he parried
		float stopped[LINES] = {};
		int last = -1, same = 0;             // the same line again and again?
		float holds = 0.5f;                  // he just holds block
		float taps = 0.0f;                   // he taps it in time
		float evades = 0.0f;                 // he likes to get out of the way
		enum { PRESS, PATIENT, TRICK, RECOVER, FINISH } mood = PRESS;
		int until = 0;
		float after[LINES][LINES] = {};      // which strike the other one likes to throw after which
		int combo = -1, step = 0;            // the combination he is in the middle of
		float works[8] = {};                 // what his combinations brought him so far
	};
	Mind minds[MAX_GENTITIES];
	const char* const moodNames[] = { "press", "wait and counter", "trick", "recover", "finish" };

	Mind& MindOf(const gentity_t* man, const gentity_t* foe)
	{
		Mind& m = minds[man->s.number];
		if (foe && m.foe != foe->s.number)
		{
			m = Mind();
			m.foe = foe->s.number;
		}
		return m;
	}

	// 0..1. From the difficulty of the game and his rank, or from g_filmSkill 1-5
	float Skill(const gentity_t* man)
	{
		if (g_filmSkill->integer > 0)
		{
			return Com_Clamp(0.05f, 1.0f, (g_filmSkill->integer - 1) * 0.25f);
		}
		static constexpr float base[4] = { 0.15f, 0.38f, 0.62f, 0.85f };
		const int rank = man->NPC ? man->NPC->rank : RANK_LT;
		return Com_Clamp(0.05f, 1.0f, base[Com_Clampi(0, 3, g_spskill ? g_spskill->integer : 2)] + (rank >= RANK_COMMANDER ? 0.10f : rank < RANK_LT ? -0.12f : 0.0f));
	}

	bool Roll(const float chance)
	{
		return Q_flrand(0.0f, 1.0f) < chance;
	}

	// how much he saw that line coming: 0 not at all, 1 of course
	float Expects(const Mind& m, const int line)
	{
		float sum = 0;
		for (const float v : m.lines)
		{
			sum += v;
		}
		const float share = sum > 2.0f ? m.lines[line] / sum : 0.0f;
		// and he knows your combinations: this one always comes after that one
		float row = 0, learnt = 0;
		if (m.last >= 0)
		{
			for (const float v : m.after[m.last])
			{
				row += v;
			}
			learnt = row > 1.8f ? 0.9f * Q_max(0.0f, m.after[m.last][line] / row - 0.30f) : 0.0f;
		}
		return Com_Clamp(0.0f, 1.0f, 1.3f * Q_max(0.0f, share - 0.14f) + learnt + (line == m.last ? 0.17f * Q_min(m.same, 4) : 0.0f));
	}

	void SeeStrike(const gentity_t* striker, const gentity_t* watcher, const int line)
	{
		if (watcher->s.number == 0)
		{
			return;
		}
		Mind& m = MindOf(watcher, striker);
		for (float& v : m.lines)
		{
			v *= 0.88f;
		}
		m.lines[line] += 1.0f;
		if (m.last >= 0)
		{
			for (float& v : m.after[m.last])
			{
				v *= 0.82f;
			}
			m.after[m.last][line] += 1.0f;
		}
		m.same = line == m.last ? m.same + 1 : 0;
		m.last = line;
	}

	enum { HELD, TAPPED, EVADED, HIT };
	void SeeAnswer(const gentity_t* striker, const gentity_t* defender, const int line, const int how)
	{
		if (striker->s.number == 0)
		{
			return;
		}
		Mind& m = MindOf(striker, defender);
		m.holds += ((how == HELD ? 1.0f : 0.0f) - m.holds) * 0.18f;
		m.taps += ((how == TAPPED ? 1.0f : 0.0f) - m.taps) * 0.18f;
		m.evades += ((how == EVADED ? 1.0f : 0.0f) - m.evades) * 0.22f;
		m.landed[line] = m.landed[line] * 0.8f + (how == HIT ? 1.0f : 0.0f);
		m.stopped[line] = m.stopped[line] * 0.8f + (how == TAPPED || how == EVADED ? 1.0f : 0.0f);
		if (m.combo >= 0)
		{
			m.works[m.combo] = Com_Clamp(-1.0f, 2.0f, m.works[m.combo] + (how == HIT ? 0.5f : how == HELD ? 0.03f : -0.25f));
			if (how != HELD)
			{
				m.combo = -1;                                                  // it is over, one way or the other
			}
		}
	}

	// what he is up to for the next seconds
	void Mood(const gentity_t* man, const gentity_t* foe, const bool now)
	{
		if (man->s.number == 0)
		{
			return;
		}
		Mind& m = MindOf(man, foe);
		const int mine = man->client->ps.blockPoints, his = foe->client->ps.blockPoints;
		if (!now && level.time < m.until && !(mine < 30 && m.mood != Mind::RECOVER) && !(his < 28 && m.mood != Mind::FINISH && mine > 35))
		{
			return;
		}
		const int part = PartOf(man);
		const float s = Skill(man);
		float w[5] = { 0.38f, 0.30f, 0.25f, 0.0f, 0.0f };
		if (part == 0)
		{
			w[Mind::PRESS] = 0.50f; w[Mind::PATIENT] = 0.34f; w[Mind::TRICK] = 0.14f;   // Mace: weight from above, and he lives on what comes at him
		}
		else if (part == 1)
		{
			w[Mind::PRESS] = 0.36f; w[Mind::PATIENT] = 0.12f; w[Mind::TRICK] = 0.50f;   // Sidious: never where you strike, never what you expect
		}
		if (mine < 40)
		{
			w[Mind::RECOVER] = (0.4f + 1.4f * s) * (1.0f - mine / 60.0f);
		}
		if (his < 40)
		{
			w[Mind::FINISH] = (0.5f + 1.6f * s) * (1.0f - his / 60.0f);
		}
		// against one who only holds block, or only gets out of the way: tricks. Against one who only strikes: let him come
		w[Mind::TRICK] += s * (0.35f * Q_max(0.0f, m.holds - 0.6f) + 0.5f * Q_max(m.evades, m.taps));
		w[Mind::PATIENT] += s * 0.10f * Q_min(m.same, 4);
		float sum = 0;
		for (const float v : w)
		{
			sum += v;
		}
		float r = Q_flrand(0.0f, sum);
		int pick = 0;
		while (pick < 4 && r >= w[pick])
		{
			r -= w[pick++];
		}
		m.mood = static_cast<decltype(m.mood)>(pick);
		m.until = level.time + Q_irand(3500, 7500);
		if (g_filmDebug->integer)
		{
			gi.Printf("film duel: %s: %s (skill %.2f guard %d/%d, he holds %.2f taps %.2f evades %.2f, same line %d)\n", man->NPC_type ? man->NPC_type : "npc", moodNames[pick], s, mine, his, m.holds, m.taps, m.evades, m.same);
		}
	}

	// by what he is up to: press, patient, trick, recover, finish
	float ByMood(const gentity_t* man, const float a, const float b, const float c, const float r, const float f)
	{
		const float v[5] = { a, b, c, r, f };
		return v[minds[man->s.number].mood];
	}

	int Burst(const Duel& d, const gentity_t* man)
	{
		const int more = static_cast<int>(3 * d.heat);
		if (man->s.number == 0)
		{
			return Q_irand(6, 12) + more;
		}
		static constexpr int lo[5] = { 7, 3, 4, 2, 9 }, hi[5] = { 12, 6, 8, 4, 14 };
		const int m = minds[man->s.number].mood;
		return Q_irand(lo[m], hi[m]) + more;
	}

	// short combinations, each man has his own. The way one strike ends is the wind-up of the next
	struct Combo { int part, n, line[4]; };
	constexpr Combo combos[] = {
		{ 0, 3, { 1, 7, 0 } }, { 0, 4, { 7, 1, 6, 0 } }, { 0, 3, { 2, 7, 1 } }, { 0, 4, { 0, 3, 7, 0 } },       // Mace: from above, again and again, the last one straight down
		{ 1, 3, { 6, 2, 5 } }, { 1, 4, { 2, 5, 1, 6 } }, { 1, 3, { 3, 7, 2 } }, { 1, 4, { 5, 2, 6, 3 } } };     // Sidious: low and high in turn, round the guard

	int ComboLine(const gentity_t* man, const gentity_t* foe, const int from)
	{
		Mind& m = MindOf(man, foe);
		if (m.combo >= 0)
		{
			const Combo& c = combos[m.combo];
			if (m.step < c.n && c.line[m.step] != from)
			{
				return c.line[m.step++];
			}
			m.combo = -1;
			return -1;
		}
		if (!Roll(0.22f + 0.30f * Skill(man) + ByMood(man, 0.12f, -0.08f, 0.10f, -0.20f, 0.14f)))
		{
			return -1;
		}
		const int part = PartOf(man) == 1 ? 1 : PartOf(man) == 0 ? 0 : Q_irand(0, 1);
		float best = -9.0f;
		for (int i = 0; i < 8; i++)
		{
			const float v = m.works[i] + Q_flrand(0.0f, 1.0f);
			if (combos[i].part == part && combos[i].line[0] != from && v > best)
			{
				best = v;
				m.combo = i;
			}
		}
		if (m.combo < 0)
		{
			return -1;
		}
		m.step = 1;
		return combos[m.combo].line[0];
	}

	// 0 light, 1 medium, 2 heavy. A burst grows: light ones first, the hardest at its end
	int Strength(const Duel& d, const gentity_t* man, const gentity_t* foe)
	{
		const Mind& m = MindOf(man, foe);
		const float way = Com_Clamp(0.0f, 1.0f, d.chain / static_cast<float>(Q_max(3, d.burst)));
		const bool last = m.combo >= 0 && m.step >= combos[m.combo].n;
		const float heavy = 0.05f + 0.26f * way + (last ? 0.34f : 0.0f) + ByMood(man, 0.12f, 0.0f, -0.05f, -0.05f, 0.22f) + 0.15f * m.holds - 0.12f * m.evades;
		const float light = 0.46f - 0.34f * way - (last ? 0.3f : 0.0f) + ByMood(man, -0.04f, 0.04f, 0.14f, 0.10f, -0.06f) + 0.10f * m.taps;
		const float r = Q_flrand(0.0f, 1.0f);
		return r < heavy ? 2 : r < heavy + light ? 0 : 1;
	}

	// how long he keeps the blade behind him, in milliseconds. Against one who parries or jumps by rhythm he breaks the rhythm
	int Hold(const Duel& d, const int who, const int foe, const int power)
	{
		if (d.ent[who] == 0)
		{
			return 0;
		}
		const gentity_t* man = Ent(d.ent[who]);
		const Mind& m = MindOf(man, Ent(d.ent[foe]));
		const float s = Skill(man);
		if (Roll((power == 2 ? 0.30f : 0.0f) + s * (0.55f * m.taps + 0.65f * m.evades) + ByMood(man, 0.0f, 0.02f, 0.07f, 0.0f, 0.03f)))
		{
			return power == 2 ? Q_irand(70, 170) : Q_irand(90, 90 + static_cast<int>(170 * s));
		}
		return 0;
	}

	// the line he strikes next: his taste, the way his blade comes from, and what worked against this man
	int AnyLine(const int from, const gentity_t* man, const gentity_t* foe)
	{
		static constexpr int side[LINES] = { 0, -1, -1, -1, 1, 1, 1, 1 };
		static constexpr float taste[3][LINES] = { { 1.0f, .95f, .6f, .45f, .4f, .45f, .6f, .95f }, { .45f, .6f, 1.0f, .9f, .7f, .9f, 1.0f, .6f }, { .8f, .8f, .8f, .8f, .6f, .8f, .8f, .8f } };
		const int part = PartOf(man);
		const Mind* m = man->s.number != 0 && foe ? &MindOf(man, foe) : nullptr;
		const float s = m ? Skill(man) : 0.0f;
		float w[LINES], sum = 0;
		for (int i = 0; i < LINES; i++)
		{
			w[i] = taste[part == 0 || part == 1 ? part : 2][i];
			if (from >= 0 && side[i] == side[from])
			{
				w[i] *= 0.4f;
			}
			if (m)
			{
				w[i] *= (1.0f + 1.6f * s * Q_min(m->landed[i], 2.0f)) / (1.0f + 1.2f * s * Q_min(m->stopped[i], 2.0f));
			}
			if (i == from)
			{
				w[i] = 0;
			}
			sum += w[i];
		}
		float r = Q_flrand(0.0f, sum);
		for (int i = 0; i < LINES; i++)
		{
			r -= w[i];
			if (r <= 0 && w[i] > 0)
			{
				return i;
			}
		}
		return from == 0 ? 6 : 0;
	}
