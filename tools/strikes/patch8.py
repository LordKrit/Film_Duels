s=open('/tmp/md_filmduel.v3.cpp').read()
def rp(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]);s=s.replace(a,b)
rp("extern void CGCam_Shake(float intensity, int duration);\n","extern void CGCam_Shake(float intensity, int duration);\nextern void G_StartStasisEffect_FORCE_LEVEL_1(const gentity_t* ent, int me_flags = 0, int length = 1000, float time_scale = 0.0f, int spin_time = 0);\nextern void SabBeh_SaberShouldBeDisarmedBlocker(gentity_t* blocker, int saberNum);\nextern cvar_t* g_spskill;\n")
rp("		std::vector<Move> strikes, lands, outs;\n","""		std::vector<Move> strikes, lands, outs;
		std::vector<Move> dodges;                       // he springs back, the strike cuts air. from as in lands
		std::vector<Move> breaks;                       // swap: 0 the striker's stance is broken, 1 the other man's
		std::vector<Move> locks;                        // blades locked. touch: even, from: the striker wins, last: he loses
		std::vector<Move> circles;                      // they walk round each other and look for an opening
		std::vector<Move> exits;                        // a step back, each with his own flourish. from: which part is Mace
		std::vector<Move> evades;                       // under it, away from it, beside it, over it, a full turn. swap: which of them
		std::vector<Move> ripostes;                     // the answer out of it. from: the line he got away from
		std::vector<Move> presses;                      // strikes that drive the other man back
		std::vector<Move> knees;                        // the overhead cut that brings him down on one knee
		std::vector<Move> retreats;                     // swap: which part goes back. line 0 low and facing him, 1 with a full turn
		std::vector<Move> holds;                        // they wait and read each other. from: which part is Mace
		std::vector<Move> shoves;                       // line 0 Force push, 1 kick, 2 the hilt. swap: who gets it, touch: when
		std::vector<Move> recovers;                     // he catches himself, the other man comes after. swap: who was thrown
		std::vector<Move> steps[2], sides[2];           // the same strikes with a step to the left or right: by the striker, by the man who parries
		std::vector<Move> strafes;                      // round the other man
		std::vector<Move> guards, answers;              // other ways to parry, and the strikes out of them
		std::vector<Move> tumbles;                      // he catches himself with a flourish and the duel is over. from: which part is Mace
""")
a=s.index("		// single strikes\n		enum { SWING, OUT, LAND }");b=s.index("	};\n	Duel duels[MAX_DUELS];")
s=s[:a]+"""		int back[2] = { 0, 0 };              // last press of back, for the dodge
		int jump[2] = { 0, 0 };
		int push[2] = { 0, 0 };              // presses of attack in a blade lock
		// single strikes
		enum { SWING, OUT, LAND, DODGE, BREAK, LOCK, CIRCLE, EXIT, KNEE, SHOVE, GUARD } phase = SWING;
		const Move* move = nullptr;
		bool perfect = false, settled = false;
		bool counter = false;                // this strike answers a parry
		bool grace = false;                  // he had no time to see it coming: the first strike is parried
		bool free = false;                   // the other man stands open, nothing stops this strike
		int off = 0;                         // until then the man who struck into the air is off balance
		int offEnt = -1;
		int blend = 260, chain = 0, run = 1; // strikes since they met; strikes in a row by the same man
		int burst = 7;                       // strikes until they take a breath
		float rate = 1.0f;                   // no two strikes at the same tempo
		float heat = 0.0f;                   // 0..1: every counter and every push forward makes it faster and harder
		int dodgeTime = 0, lockTime = 0;
		float balance = 0, lockFrame = -1;   // blade lock: 1 the striker wins, -1 the other man
		int lockSpark = 0;
		float drive = 0;                     // -1..1: who drives the other man back. Above 0 it is ent[0]
		int shoveTime = 0;
		int shove = -1;                      // asked for by the player: 0 Force push, 1 kick, 2 hilt
		int shoveAsk = 0;
		int evade = -1, evadeLine = 0;
		int duck = 0, side = 0;              // last press of crouch / of a side key without attack
		int leap = 0;
		bool feinted = false, feintRolled = false;
		int waits = 0;
		int power = 1;                       // strength of this strike: 0 light, 1 medium, 2 heavy
		int hold = 0, holdUntil = 0;         // he keeps the blade behind him for so many milliseconds before he lets go
		int tired[2] = { 0, 0 };             // evasions in a row
"""+s[b:]
rp("	cvar_t* g_filmTempo = nullptr;\n","	cvar_t* g_filmTempo = nullptr;\n	cvar_t* g_filmStart = nullptr;\n	cvar_t* g_filmChance = nullptr;\n	cvar_t* g_filmRest = nullptr;\n	cvar_t* g_filmSkill = nullptr;\n	cvar_t* g_filmDebug = nullptr;\n	int clashCount[MAX_GENTITIES];\n	int clashTime[MAX_GENTITIES];\n	int seenFlash = 0;\n")
rp("""      // speed of the strikes
""","""      // speed of the strikes
		g_filmStart = gi.cvar("g_filmStart", "1", CVAR_ARCHIVE);      // 1 a duel grows out of a clash, by chance; 0 every attack starts one
		g_filmChance = gi.cvar("g_filmChance", "35", CVAR_ARCHIVE);   // % for the first clash, more with every further one
		g_filmRest = gi.cvar("g_filmRest", "6", CVAR_ARCHIVE);        // seconds of normal fighting after a duel
		g_filmSkill = gi.cvar("g_filmSkill", "0", CVAR_ARCHIVE);      // 0 by the difficulty of the game, 1 easy .. 5 master
		g_filmDebug = gi.cvar("g_filmDebug", "0", 0);                 // says what the other man is up to
""")
rp("(!Q_stricmp(n[0], \"strike\") ? film.strikes : !Q_stricmp(n[0], \"land\") ? film.lands : film.outs).push_back(m);","""const struct { const char* name; std::vector<Move>* list; } kinds[] = { { "strike", &film.strikes }, { "land", &film.lands },
						{ "out", &film.outs }, { "dodge", &film.dodges }, { "break", &film.breaks }, { "lock", &film.locks },
						{ "circle", &film.circles }, { "exit", &film.exits }, { "evade", &film.evades }, { "riposte", &film.ripostes },
						{ "press", &film.presses }, { "knee", &film.knees }, { "retreat", &film.retreats }, { "hold", &film.holds },
						{ "shove", &film.shoves }, { "recover", &film.recovers }, { "tumble", &film.tumbles }, { "parry", &film.guards }, { "answer", &film.answers },
						{ "stepl", &film.steps[0] }, { "stepr", &film.steps[1] }, { "sidel", &film.sides[0] }, { "sider", &film.sides[1] }, { "strafe", &film.strafes } };
					for (const auto& kind : kinds)
					{
						if (!Q_stricmp(n[0], kind.name))
						{
							kind.list->push_back(m);
						}
					}""")
rp("				d.ok = FindStrike(-1, b, 0) && FindOut(d.lands, b) && FindOut(d.outs, b);\n","				d.ok = FindStrike(-1, b, 0) && FindOut(d.lands, b) && FindOut(d.outs, b) && FindOut(d.dodges, b) && FindBreak(b, 0) && FindBreak(b, 1);\n")
rp("			if (!d.ok)\n			{\n				gi.Printf(S_COLOR_YELLOW \"Film duels: strikes.fdl is not complete","			d.ok = d.ok && !d.locks.empty() && !d.circles.empty() && !d.exits.empty() && !d.evades.empty() && !d.knees.empty() && !d.holds.empty();\n			for (int k = 0; k < 2 && d.ok; k++)\n			{\n				d.ok = Pick(d.retreats, -1, k) && Pick(d.shoves, 0, k) && Pick(d.shoves, 1, k) && Pick(d.shoves, 2, k) && Pick(d.recovers, -1, k) && Pick(d.tumbles, -1, k);\n			}\n			if (!d.ok)\n			{\n				gi.Printf(S_COLOR_YELLOW \"Film duels: strikes.fdl is not complete")
rp("	const Move* FindStrike(const int from,","""	// one of the pieces with this line (-1 any), swap and from (-2 any)
	const Move* Pick(const std::vector<Move>& list, const int line, const int swap, const int from = -2)
	{
		const Move* pick = nullptr;
		int seen = 0;
		for (const Move& m : list)
		{
			if ((line < 0 || m.line == line) && (swap < 0 || m.swap == swap) && (from == -2 || m.from == from) && !Q_irand(0, seen++))
			{
				pick = &m;
			}
		}
		return pick;
	}

	const Move* FindBreak(const int line, const int who)
	{
		for (const Move& m : decks[DECK_STRIKES].breaks)
		{
			if (m.line == line && m.swap == who)
			{
				return &m;
			}
		}
		return nullptr;
	}

	const Move* FindStrike(const int from,""")
rp("		return d.startFrame + (level.time","		if (d.lockFrame >= 0)\n		{\n			return d.lockFrame;\n		}\n		return d.startFrame + (level.time")
# hold a frame (blade lock)
rp("	void Place(gentity_t* ent, const vec3_t at","""	// stand in one pose between two frames: the blade lock moves with the balance, not with the time
	void HoldClip(gentity_t* ent, const int part, const float frame, const int deck)
	{
		const animation_t* a = Clip(ent, part, deck);
		if (!a)
		{
			return;
		}
		CGhoul2Info* g = &ent->ghoul2[ent->playerModel];
		const int first = a->firstFrame + static_cast<int>(frame);
		const int t = cg.time ? cg.time : level.time;
		for (const int bone : { ent->rootBone, ent->lowerLumbarBone, ent->motionBone })
		{
			if (bone != -1)
			{
				gi.G2API_SetBoneAnimIndex(g, bone, first, first + 2, BONE_ANIM_OVERRIDE_FREEZE, 0.02f, t, a->firstFrame + frame, 0);
			}
		}
	}

	void Place(gentity_t* ent, const vec3_t at""")
rp("(d.deck == DECK_FILM ? Q_irand(1400, 2600) : e->s.number == 0 ? 100 : Q_irand(300, 800));","(d.deck == DECK_FILM ? Q_irand(1400, 2600) : g_filmStart->integer ? static_cast<int>(1000 * g_filmRest->value * Q_flrand(0.7f, 1.3f)) : e->s.number == 0 ? 100 : Q_irand(300, 800));\n			clashCount[d.ent[k]] = 0;")
rp("CGCam_Shake(0.12f + 0.012f * c.strength, 140);","CGCam_Shake(0.12f + 0.012f * c.strength + 0.15f * d.heat, 140);")
# Go
rp("for (int* pair : { d.ent, d.attackTime, d.blockTime, d.buttons, d.away, d.key })","for (int* pair : { d.ent, d.attackTime, d.blockTime, d.buttons, d.away, d.key, d.back, d.jump, d.push })")
rp("			d.fast[0] = d.fast[1] = false;\n		}\n		d.deck = DECK_STRIKES;","			d.fast[0] = d.fast[1] = false;\n			d.drive = -d.drive;\n		}\n		d.deck = DECK_STRIKES;")
rp("		d.settled = d.perfect = false;\n","		d.settled = d.perfect = d.feinted = d.feintRolled = false;\n		d.lockFrame = -1;\n		if (phase != Duel::SWING && phase != Duel::LAND)\n		{\n			d.counter = false;\n		}\n		if (phase != Duel::LAND && phase != Duel::SWING)\n		{\n			d.free = false;\n		}\n")
rp("		return Q_min(0.94f + 0.03f * d.chain, 1.14f) * Q_flrand(0.93f, 1.09f);\n","		return (0.98f + 0.40f * d.heat) * Q_flrand(0.95f, 1.07f);\n")
rp("	bool StartStrike(gentity_t* attacker, gentity_t* defender)\n","	bool StartStrike(gentity_t* attacker, gentity_t* defender, const bool grace = false)\n")
rp("240, Q_flrand(0.95f, 1.06f));\n		return true;","""200, Q_flrand(0.95f, 1.06f));
		d->grace = grace;
		d->burst = Q_irand(6, 12);
		return true;""")
# parries
rp("			d.perfect = level.time - d.blockTime[def] < 230;\n","			d.perfect = level.time - d.blockTime[def] < 180;\n			if (d.grace)\n			{\n				return true;\n			}\n")
rp("		if (e->NPC && e->NPC->rank < RANK_LT)\n		{\n			chance -= 8;\n		}\n","""		if (e->NPC && e->NPC->rank < RANK_LT)
		{
			chance -= 8;
		}
		if (d.offEnt == d.ent[def] && level.time < d.off)
		{
			chance -= 35;                                                      // he has just struck into the air
		}
""")
rp("G_Damage(man, att, att, dir, at, g_filmDamage->integer,","G_Damage(man, att, att, dir, at, d.free ? g_filmDamage->integer * 3 / 2 : g_filmDamage->integer,")
# StrikeStep
a=s.index("	enum { OVER, GOES_ON, CHANGED };\n");b=s.index("	void Step(Duel& d)\n	{\n")
new=open('/tmp/fg/step8.cpp').read()
s=s[:a]+new+"\n"+s[b:]
# Step: breaking away
a=s.index("		if (!d.wholeFilm && (strikes ? d.phase != Duel::LAND");b=s.index("		// where both stand now, on the real floor")
s=s[:a]+"""		if (!d.wholeFilm && !strikes && level.time - d.startTime > 500)
		{
			for (int k = 0; k < 2; k++)
			{
				if (d.away[k] > 250 || d.jump[k] > 100)
				{
					Finish(d, -1);                                             // he breaks away
					return;
				}
			}
		}

"""+s[b:]
rp("			const bool fast = p.speed > 7.5f;\n","			const bool fast = p.speed * d.rate > 9.0f;\n")
rp("			if (e[k]->client->ps.legsAnim != film.anim[k] || e[k]->client->ps.torsoAnim != film.anim[k])\n			{\n				PlayClip(e[k], k, frame, 100, d.deck, d.rate);\n			}\n","			if (e[k]->client->ps.legsAnim != film.anim[k] || e[k]->client->ps.torsoAnim != film.anim[k])\n			{\n				PlayClip(e[k], k, frame, 100, d.deck, d.rate);\n			}\n			if (d.lockFrame >= 0)\n			{\n				HoldClip(e[k], k, frame, d.deck);\n			}\n")
# start: out of a clash
rp("			if (Strikes())\n			{\n				StartStrike(e, o);\n				continue;\n			}\n","			if (Strikes())\n			{\n				if (!g_filmStart->integer)\n				{\n					StartStrike(e, o);\n				}\n				continue;\n			}\n")
rp("	void SpawnStep()\n	{\n","""	// normal fighting, and two blades have just met: now and then a duel grows out of it
	void LookForClash()
	{
		if (g_saberFlashTime == seenFlash)
		{
			return;
		}
		seenFlash = g_saberFlashTime;
		if (!g_filmStart->integer || !Strikes() || level.time - g_saberFlashTime > 200)
		{
			return;
		}
		for (int i = 0; i < globals.num_entities; i++)
		{
			gentity_t* e = Ent(i);
			if (!e || !Fit(e) || DuelOf(e) || cooldown[i] > level.time || Distance(e->currentOrigin, g_saberFlashPos) > 80)
			{
				continue;
			}
			gentity_t* o = Opponent(e, REACH);
			if (!o || cooldown[o->s.number] > level.time || Distance(o->currentOrigin, g_saberFlashPos) > 80)
			{
				continue;
			}
			const int pe = PartOf(e), po = PartOf(o);
			if (g_filmCombat->integer < 2 && !(pe >= 0 && po >= 0 && pe != po))
			{
				continue;
			}
			if (level.time - clashTime[i] < 250)
			{
				return;                                                        // still the same clash
			}
			const int count = level.time - clashTime[i] < 5000 ? clashCount[i] + 1 : 1;
			clashCount[i] = clashCount[o->s.number] = count;
			clashTime[i] = clashTime[o->s.number] = level.time;
			if (Q_irand(0, 99) >= g_filmChance->integer + 15 * (count - 1))
			{
				return;
			}
			// who strikes first: the player if he is at it, else either of them
			gentity_t* first = Q_irand(0, 1) ? e : o;
			gentity_t* player = e->s.number == 0 ? e : o->s.number == 0 ? o : nullptr;
			if (player)
			{
				const bool at = player->client->usercmd.buttons & BUTTON_ATTACK;
				first = at ? player : player == e ? o : e;
			}
			StartStrike(first, first == e ? o : e, true);
			return;
		}
	}

	void SpawnStep()
	{
""")
rp("		memset(wasAttacking, 0, sizeof wasAttacking);\n","		memset(wasAttacking, 0, sizeof wasAttacking);\n		memset(clashCount, 0, sizeof clashCount);\n		for (Mind& m : minds)\n		{\n			m = Mind();\n		}\n		memset(clashTime, 0, sizeof clashTime);\n		seenFlash = g_saberFlashTime;\n")
rp("	SpawnStep();\n	for (Duel& d : duels)\n","	SpawnStep();\n	if (g_filmCombat->integer >= 1 && !in_camera)\n	{\n		LookForClash();\n	}\n	for (Duel& d : duels)\n")
rp("			Step(d);\n		}\n	}\n	if (g_filmCombat","			Step(d);\n			seenFlash = g_saberFlashTime;                                    // the clashes of the duels do not count\n		}\n	}\n	if (g_filmCombat")
rp("			d->key[k] = LineOf(*ucmd);\n","			d->key[k] = LineOf(*ucmd);\n			d->push[k]++;\n")
a=s.index("		d->away[k] = ucmd->forwardmove < -40");b=s.index("\n",a)
s=s[:a]+"""const bool back = ucmd->forwardmove < -40 && !(ucmd->buttons & BUTTON_ATTACK);
		if (back && !d->away[k])
		{
			d->back[k] = level.time;
		}
		d->away[k] = back ? d->away[k] + Q_max(1, ms) : 0;
		const bool up = ucmd->upmove > 10, wasUp = d->jump[k] != 0;
		if (up && !wasUp)
		{
			d->leap = level.time;
		}
		d->jump[k] = up ? d->jump[k] + Q_max(1, ms) : 0;
		if (ucmd->upmove < -10)
		{
			d->duck = level.time;
		}
		if (abs(ucmd->rightmove) > 40 && !(ucmd->buttons & BUTTON_ATTACK) && ucmd->forwardmove < 40)
		{
			d->side = level.time;
		}
		const int now = ucmd->buttons, was = d->buttons[k];
		const int ask = ucmd->generic_cmd == GENCMD_FORCE_THROW ? 0 : now & BUTTON_KICK && !(was & BUTTON_KICK) ? 1 : now & BUTTON_USE && !(was & BUTTON_USE) ? 2 : -1;
		if (ask >= 0)
		{
			d->shove = ask;
			d->shoveAsk = level.time;
		}"""+s[b:]
i=s.index("	// nothing asked for: any line but the last one");j=s.index("	// play this piece from \"frame\" on. striker");s=s[:i]+open('/tmp/fg/mind8.cpp').read()+"\n"+s[j:]
i=s.index("	bool Parries(Duel& d, const int def)");j=s.index("\n	}\n",i)+4;s=s[:i]+open('/tmp/fg/parries8.cpp').read()+s[j-0:]
rp("line = AnyLine(-1, attacker);","line = AnyLine(-1, attacker, defender);")
rp("		d->burst = Q_irand(6, 12);\n","		Mood(attacker, defender, true);\n		Mood(defender, attacker, true);\n		d->burst = Burst(*d, attacker);\n		SeeStrike(attacker, defender, line);\n")
rp("bool MD_FilmDuel_UseStrikes()\n","""gentity_t* MD_FilmDuel_Opponent(const gentity_t* ent)
{
	int part = 0;
	const Duel* d = DuelOf(ent, &part);
	return d ? Ent(d->ent[1 - part]) : nullptr;
}

bool MD_FilmDuel_UseStrikes()
""")
rp("d.free ? g_filmDamage->integer * 3 / 2 : g_filmDamage->integer, DAMAGE_NO","Q_max(1, static_cast<int>(g_filmDamage->integer * (d.free ? 1.5f : d.power == 2 ? 1.35f : d.power == 0 ? 0.75f : 1.0f))), DAMAGE_NO")
rp("d.away, d.key, d.back, d.jump, d.push })","d.away, d.key, d.back, d.jump, d.push, d.tired })")
open('md_filmduel.cpp','w').write(s)
