import re
f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
def ra(a,b):
    global s
    assert s.count(a)>0,a[:110];s=s.replace(a,b)
# ---------------------------------------------------------------- forms
r("extern void ChangeWeapon(const gentity_t* ent, int new_weapon);","extern void ChangeWeapon(const gentity_t* ent, int new_weapon);\nextern void WP_SetSaber(gentity_t* ent, int saberNum, const char* saber_name);\nextern void WP_RemoveSaber(gentity_t* ent, int saberNum);\nextern void WP_SetSaberEntModelSkin(const gentity_t* ent, gentity_t* saberent);\nextern qboolean WP_SaberStyleValidForSaber(const gentity_t* ent, int saberAnimLevel);\nextern qboolean WP_UseFirstValidSaberStyle(const gentity_t* ent, int* saberAnimLevel);")
r("	struct Duel\n	{\n","""	// The form belongs to the skeleton: every form is the same set of strikes and parries on the same time line, with its own body.
	// So any form can fight any other one, and any model can use any form.
	enum { FORM_VII, FORM_MAKASHI, FORM_DJEMSO, FORM_SORESU, FORM_STAFF, FORM_BROKEN, MAX_FORMS };
	const char* const formNames[MAX_FORMS] = { "Juyo / Vaapad", "Makashi", "Djem So", "Soresu", "Juyo, double-bladed", "Juyo, broken staff" };
	const char* const formAnims[MAX_FORMS][2] = { { "BOTH_STRIKES_ONE", "BOTH_STRIKES_TWO" }, { "BOTH_MAKASHI_ONE", "BOTH_MAKASHI_TWO" },
		{ "BOTH_DJEMSO_ONE", "BOTH_DJEMSO_TWO" }, { "BOTH_SORESU_ONE", "BOTH_SORESU_TWO" }, { "BOTH_MAULSTAFF_ONE", "BOTH_MAULSTAFF_TWO" },
		{ "BOTH_MAULBROKEN_ONE", "BOTH_MAULBROKEN_TWO" } };
	int formAnim[MAX_FORMS][2] = {};
	int formNow[MAX_GENTITIES] = {};

	// who he is, for the way he thinks in a fight
	enum { ANYONE, MACE, SIDIOUS, DOOKU, ANAKIN, OBIWAN, QUIGON, MAUL, MAX_PEOPLE };
	int personNow[MAX_GENTITIES] = {};
	struct Style
	{
		float press, patient, trick;         // what he likes to do
		float taste[LINES];                  // his lines
		float tempo, heavy, evade, parry, step, force, kick;
	};
	constexpr Style styles[MAX_PEOPLE] = {
		{ .38f, .30f, .25f, { .8f, .8f, .8f, .8f, .6f, .8f, .8f, .8f }, 1.0f, 0, 0, 0, 0, .3f, 0 },
		{ .50f, .34f, .14f, { 1.0f, .95f, .6f, .45f, .4f, .45f, .6f, .95f }, 1.0f, 0, 0, .02f, 0, .3f, 0 },               // Mace: weight from above, and he lives on what comes at him
		{ .36f, .12f, .50f, { .45f, .6f, 1.0f, .9f, .7f, .9f, 1.0f, .6f }, 1.0f, 0, .06f, 0, .08f, 1.0f, .02f },             // Sidious: never where you strike, never what you expect
		{ .27f, .44f, .30f, { .5f, .7f, 1.0f, .7f, .7f, .7f, 1.0f, .7f }, 1.03f, -.15f, 0, .06f, .10f, .7f, .01f },          // Dooku: a fencer. Small, exact, and he waits for your mistake
		{ .64f, .12f, .20f, { 1.0f, 1.0f, .7f, .4f, .3f, .4f, .7f, 1.0f }, 1.02f, .15f, -.03f, -.02f, 0, .15f, .02f },       // Anakin: forward, and every strike with his whole weight
		{ .24f, .60f, .15f, { .7f, .85f, .9f, .6f, .5f, .6f, .9f, .85f }, .99f, -.05f, .02f, .08f, .04f, .25f, .01f },       // Obi-Wan: a wall. He lets you tire yourself out
		{ .46f, .38f, .13f, { 1.0f, .9f, .8f, .5f, .4f, .5f, .8f, .9f }, .98f, .05f, 0, .03f, .02f, .35f, 0 },               // Qui-Gon: calm, broad strikes
		{ .60f, .06f, .34f, { .6f, .8f, 1.0f, 1.0f, .9f, 1.0f, 1.0f, .8f }, 1.07f, 0, .06f, 0, .10f, .45f, .06f } };         // Maul: always on the move, hardly a pause, and he kicks

	struct Duel
	{
""")
r("		int tired[2] = { 0, 0 };             // evasions in a row\n","""		int tired[2] = { 0, 0 };             // evasions in a row
		// two against one. hub is the man who stands alone, third the one who waits for his opening
		int hub = -1, third = -1;
		const Move* wait = nullptr;          // what the third man plays meanwhile, as if he were in a duel of his own with the hub
		int waitPart = 0, waitStart = 0, waitFirst = 0, waitBlend = 200;
		float waitRate = 1.0f, waitYaw = 0, waitRing = 1.0f;
		vec3_t waitFrom = { 0, 0, 0 };
		float waitFromYaw = 0;
		int turns = 0;                       // touches since the hub last changed his man
		int thirdAsk = 0;                    // the player waits and has pressed attack
		int thirdAway = 0;
		int lookTime = 0;
		float fromYaw[2] = { 0, 0 };
		int turnTime = 0;                    // how long he takes to turn to the other man
""")
r("	cvar_t* g_filmDebug = nullptr;\n","	cvar_t* g_filmDebug = nullptr;\n	cvar_t* g_filmForm = nullptr;\n	cvar_t* g_filmTwo = nullptr;\n	cvar_t* g_filmStaffBreak = nullptr;\n")
r("	int AnimId(const char* name)\n","	// AnimId below; the rest of the cvars\n	int AnimId(const char* name)\n")
r("""// says what the other man is up to
	}""","""// says what the other man is up to
		g_filmForm = gi.cvar("g_filmForm", "0", CVAR_ARCHIVE);        // your form: 0 by character and saber, 1 Juyo, 2 Makashi, 3 Djem So, 4 Soresu, 5 broken staff
		g_filmTwo = gi.cvar("g_filmTwo", "1", CVAR_ARCHIVE);          // two against one: a second man may join
		g_filmStaffBreak = gi.cvar("g_filmStaffBreak", "1", CVAR_ARCHIVE); // 1 a staff can be cut in two when the guard behind it breaks
	}""")
r("				if (d.ent[k] == ent->s.number)\n				{\n					if (part)\n					{\n						*part = k;\n					}\n					return &d;\n				}\n			}\n",
"""				if (d.ent[k] == ent->s.number)
				{
					if (part)
					{
						*part = k;
					}
					return &d;
				}
			}
			if (d.on && d.third == ent->s.number)
			{
				if (part)
				{
					*part = 2;                                                 // he waits for his opening
				}
				return &d;
			}
""")
i=s.index("	const animation_t* Clip(const gentity_t* ent, const int part, const int deck = DECK_FILM)");j=s.index("	// 0 Mace, 1 Palpatine / Sidious, -1 anyone else")
s=s[:i]+'''	// who is he? By his model, and by the name of the NPC. -1 on the skeletons that do not carry the forms
	int WhoIs(const gentity_t* ent)
	{
		char name[MAX_QPATH * 2] = {};
		if (ent->ghoul2.size() && ent->playerModel >= 0 && ent->playerModel < ent->ghoul2.size())
		{
			Q_strncpyz(name, ent->ghoul2[ent->playerModel].mFileName, sizeof name);
		}
		if (ent->NPC_type)
		{
			Q_strcat(name, sizeof name, " ");
			Q_strcat(name, sizeof name, ent->NPC_type);
		}
		Q_strlwr(name);
		static constexpr struct { const char* part; int who; } known[] = { { "mace", MACE }, { "windu", MACE }, { "palpatine", SIDIOUS }, { "sidious", SIDIOUS },
			{ "emperor", SIDIOUS }, { "dooku", DOOKU }, { "tyranus", DOOKU }, { "anakin", ANAKIN }, { "md_ani", ANAKIN }, { "vader", ANAKIN }, { "obiwan", OBIWAN },
			{ "md_obi", OBIWAN }, { "kenobi", OBIWAN }, { "quigon", QUIGON }, { "md_qui_", QUIGON }, { "md_qui2", QUIGON }, { "maul", MAUL }, { "savage", MAUL } };
		for (const auto& k : known)
		{
			if (strstr(name, k.part))
			{
				return k.who;
			}
		}
		return ANYONE;
	}

	bool Staff(const gentity_t* ent)
	{
		const playerState_t& ps = ent->client->ps;
		return !ps.dualSabers && ps.saber[0].numBlades == 2;
	}

	bool HasForm(const gentity_t* ent, const int form)
	{
		const int set = ent->client->clientInfo.animFileIndex;
		if (set < 0 || set >= level.numKnownAnimFileSets)
		{
			return false;
		}
		for (const int a : formAnim[form])
		{
			if (a < 0 || level.knownAnimFileSets[set].animations[a].numFrames < decks[DECK_STRIKES].frames)
			{
				return false;
			}
		}
		if (form != FORM_VII)
		{
			// a few models bring a skeleton file of their own. Those have the clips of the first set, not the forms
			const char* gla = ent->ghoul2.size() ? gi.G2API_GetGLAName(&const_cast<gentity_t*>(ent)->ghoul2[ent->playerModel]) : nullptr;
			if (gla && !strstr(gla, "_humanoid/_humanoid"))
			{
				return false;
			}
		}
		return true;
	}

	// the form he fights in: what he holds, who he is, and the style he has chosen
	void LearnForm(const gentity_t* ent)
	{
		const int n = ent->s.number;
		personNow[n] = WhoIs(ent);
		int form = FORM_VII;
		const playerState_t& ps = ent->client->ps;
		if (Staff(ent))
		{
			form = FORM_STAFF;
		}
		else if (n == 0 && g_filmForm && g_filmForm->integer > 0)
		{
			static constexpr int choice[5] = { FORM_VII, FORM_MAKASHI, FORM_DJEMSO, FORM_SORESU, FORM_BROKEN };
			form = choice[Com_Clampi(1, 5, g_filmForm->integer) - 1];
		}
		else if (ps.saber[0].type == SABER_SINGLE_MAUL)
		{
			form = FORM_BROKEN;
		}
		else
		{
			static constexpr int by[MAX_PEOPLE] = { -1, FORM_VII, FORM_VII, FORM_MAKASHI, FORM_DJEMSO, FORM_SORESU, FORM_SORESU, FORM_BROKEN };
			form = by[personNow[n]];
			if (form < 0)
			{
				// anyone else: by his saber style
				switch (ps.saberAnimLevel)
				{
				case SS_TAVION: form = FORM_MAKASHI; break;
				case SS_FAST: case SS_MEDIUM: form = FORM_SORESU; break;
				case SS_STRONG: case SS_DESANN: form = FORM_DJEMSO; break;
				default: form = FORM_VII; break;
				}
			}
		}
		formNow[n] = HasForm(ent, form) ? form : FORM_VII;
	}

	int AnimOf(const gentity_t* ent, const int part, const int deck)
	{
		return deck == DECK_STRIKES ? formAnim[formNow[ent->s.number]][part] : decks[deck].anim[part];
	}

	const animation_t* Clip(const gentity_t* ent, const int part, const int deck = DECK_FILM)
	{
		const FilmData& film = decks[deck];
		const int set = ent->client->clientInfo.animFileIndex, anim = AnimOf(ent, part, deck);
		if (set < 0 || set >= level.numKnownAnimFileSets || anim < 0)
		{
			return nullptr;
		}
		const animation_t* a = &level.knownAnimFileSets[set].animations[anim];
		return a->numFrames >= film.frames ? a : nullptr;
	}

'''+s[j:]
r("ps.dualSabers || ps.saber[0].numBlades != 1","ps.dualSabers || ps.saber[0].numBlades < 1 || ps.saber[0].numBlades > 2")
r("		if (Strikes() && (!Clip(ent, 0, DECK_STRIKES) || !Clip(ent, 1, DECK_STRIKES)))\n		{\n			return false;\n		}\n		return Clip(ent, 0) && Clip(ent, 1);","""		LearnForm(ent);
		if (Staff(ent))
		{
			return Strikes() && formNow[ent->s.number] == FORM_STAFF;
		}
		if (Strikes() && (!Clip(ent, 0, DECK_STRIKES) || !Clip(ent, 1, DECK_STRIKES)))
		{
			return false;
		}
		return Clip(ent, 0) && Clip(ent, 1);""")
r("			d.ok = d.ok && !d.locks.empty()","""			for (int k = 0; k < MAX_FORMS; k++)
			{
				formAnim[k][0] = AnimId(formAnims[k][0]);
				formAnim[k][1] = AnimId(formAnims[k][1]);
			}
			d.ok = d.ok && !d.locks.empty()""")
r("		ps.torsoAnim = ps.legsAnim = film.anim[part];","		ps.torsoAnim = ps.legsAnim = AnimOf(ent, part, deck);")
r("			if (e[k]->client->ps.legsAnim != film.anim[k] || e[k]->client->ps.torsoAnim != film.anim[k])","			if (const int anim = AnimOf(e[k], k, d.deck); e[k]->client->ps.legsAnim != anim || e[k]->client->ps.torsoAnim != anim)")
# ---------------------------------------------------------------- the way he fights
r("""		const int part = PartOf(man);
		const float s = Skill(man);
		float w[5] = { 0.38f, 0.30f, 0.25f, 0.0f, 0.0f };
""","""		const float s = Skill(man);
		const Style& style = styles[personNow[man->s.number]];
		float w[5] = { style.press, style.patient, style.trick, 0.0f, 0.0f };
""")
i=s.index("		if (part == 0)\n		{\n			w[Mind::PRESS]");j=s.index("		if (mine < 40)",i);s=s[:i]+s[j:]
i=s.index("	struct Combo { int part, n, line[4]; };");j=s.index("	int ComboLine(",i)
s=s[:i]+'''	struct Combo { int who, n, line[4]; };
	constexpr Combo combos[] = {
		{ MACE, 3, { 1, 7, 0 } }, { MACE, 4, { 7, 1, 6, 0 } }, { MACE, 3, { 2, 7, 1 } }, { MACE, 4, { 0, 3, 7, 0 } },            // from above, again and again, the last one straight down
		{ SIDIOUS, 3, { 6, 2, 5 } }, { SIDIOUS, 4, { 2, 5, 1, 6 } }, { SIDIOUS, 3, { 3, 7, 2 } }, { SIDIOUS, 4, { 5, 2, 6, 3 } },  // low and high in turn, round the guard
		{ DOOKU, 3, { 2, 6, 0 } }, { DOOKU, 4, { 6, 3, 1, 6 } }, { DOOKU, 3, { 7, 2, 5 } }, { DOOKU, 3, { 1, 6, 4 } },             // from side to side out of the wrist, then through the middle
		{ ANAKIN, 3, { 1, 7, 0 } }, { ANAKIN, 4, { 7, 1, 7, 0 } }, { ANAKIN, 4, { 0, 6, 1, 0 } }, { ANAKIN, 3, { 2, 1, 0 } },      // right, left, and down on him
		{ OBIWAN, 3, { 1, 6, 2 } }, { OBIWAN, 3, { 6, 1, 0 } }, { OBIWAN, 3, { 2, 7, 3 } }, { OBIWAN, 3, { 7, 3, 0 } },
		{ QUIGON, 3, { 0, 6, 1 } }, { QUIGON, 3, { 2, 6, 0 } }, { QUIGON, 4, { 1, 6, 2, 0 } }, { QUIGON, 3, { 7, 2, 0 } },
		{ MAUL, 4, { 2, 6, 3, 7 } }, { MAUL, 4, { 6, 2, 5, 1 } }, { MAUL, 4, { 3, 5, 1, 6 } }, { MAUL, 3, { 5, 3, 0 } } };         // one end after the other, high and low
	constexpr int COMBOS = sizeof combos / sizeof combos[0];

'''+s[j:]
r("float works[8] = {};","float works[32] = {};")
r("		const int part = PartOf(man) == 1 ? 1 : PartOf(man) == 0 ? 0 : Q_irand(0, 1);\n","		const int who = personNow[man->s.number] ? personNow[man->s.number] : Q_irand(1, MAX_PEOPLE - 1);\n")
r("for (int i = 0; i < 8; i++)\n		{\n			const float v = m.works[i]","for (int i = 0; i < COMBOS; i++)\n		{\n			const float v = m.works[i]")
r("combos[i].part == part","combos[i].who == who")
r("+ 0.15f * m.holds - 0.12f * m.evades;","+ 0.15f * m.holds - 0.12f * m.evades + styles[personNow[man->s.number]].heavy;")
r("		static constexpr float taste[3][LINES] = { { 1.0f, .95f, .6f, .45f, .4f, .45f, .6f, .95f }, { .45f, .6f, 1.0f, .9f, .7f, .9f, 1.0f, .6f }, { .8f, .8f, .8f, .8f, .6f, .8f, .8f, .8f } };\n		const int part = PartOf(man);\n","")
r("w[i] = taste[part == 0 || part == 1 ? part : 2][i];","w[i] = styles[personNow[man->s.number]].taste[i];")
r("		return (0.98f + 0.40f * d.heat) * Q_flrand(0.95f, 1.07f);","		const float own = styles[personNow[Com_Clampi(0, MAX_GENTITIES - 1, d.ent[d.starter])]].tempo;\n		return own * (0.98f + 0.40f * d.heat) * Q_flrand(0.95f, 1.07f);")
r("- 0.10f * d.heat * (1.0f - s)\n","- 0.10f * d.heat * (1.0f - s) + styles[personNow[e->s.number]].parry\n")
r("+ (PartOf(e[who]) == 1 ? 0.08f : 0.0f))","+ styles[personNow[e[who]->s.number]].step)")
r("Roll((PartOf(e[k]) == 1 ? 1.0f : 0.3f) * ByMood","Roll(styles[personNow[e[k]->s.number]].force * ByMood")
r("0.24f, 0.05f) + (PartOf(e[def]) == 1 ? 0.06f : 0.0f);","0.24f, 0.05f) + styles[personNow[e[def]->s.number]].evade;")
r("+ (npc(def) && PartOf(e[def]) == 1 ? 0.06f : 0.0f)))","+ (npc(def) ? styles[personNow[e[def]->s.number]].evade : 0.0f)))")
r("+ 0.03f * d.heat + 0.10f * Q_max(0.0f, MindOf(e[att], e[def]).holds - 0.55f)))","+ 0.03f * d.heat + styles[personNow[e[att]->s.number]].kick + 0.10f * Q_max(0.0f, MindOf(e[att], e[def]).holds - 0.55f)))")
r("Shove(d, PartOf(e[att]) == 1 ? 1 : Q_irand(1, 2), def, 110)","Shove(d, PartOf(e[att]) == 1 || personNow[e[att]->s.number] == MAUL ? 1 : Q_irand(1, 2), def, 110)")
# ---------------------------------------------------------------- who may fight whom
r("			const bool pair = pe >= 0 && po >= 0 && pe != po;\n","			const bool pair = pe >= 0 && po >= 0 && pe != po, known = personNow[i] && personNow[o->s.number];\n")
r("			if (!pair && g_filmCombat->integer < 2)\n","			if (!(pair || known && Strikes()) && g_filmCombat->integer < 2)\n")
r("			const int pe = PartOf(e), po = PartOf(o);\n			if (g_filmCombat->integer < 2 && !(pe >= 0 && po >= 0 && pe != po))\n","			if (g_filmCombat->integer < 2 && !(personNow[i] && personNow[o->s.number]))\n")
open(f,'w',encoding='utf-8').write(s)
