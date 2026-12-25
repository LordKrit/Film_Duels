f='/tmp/b9/code/game/md_filmduel.cpp';s=open(f,encoding='utf-8').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]);s=s.replace(a,b)
r("	struct Spawning { int step = 0; int time = 0; char type[2][64] = {}; vec3_t at = {}; float yaw = 0; } spawning;","	// three at most: the first one stands alone, the other two go for him\n	struct Spawning { int step = 0; int time = 0; int count = 0; bool film = false; char type[3][64] = {}; vec3_t at = {}; float yaw = 0; } spawning;")
i=s.index("	void SpawnStep()\n");j=s.index("bool MD_FilmDuel_Active(const gentity_t* ent)")
s=s[:i]+'''	void SpawnStep()
	{
		if (!spawning.step || level.time < spawning.time)
		{
			return;
		}
		gentity_t* found[3] = { nullptr, nullptr, nullptr };
		for (int k = 0; k < spawning.count; k++)
		{
			found[k] = Q_stricmp(spawning.type[k], "me") ? nullptr : Ent(0);
			for (int i = 1; i < globals.num_entities && !found[k]; i++)
			{
				gentity_t* o = Ent(i);
				if (o && o->targetname && o->NPC && !Q_stricmp(o->targetname, va("filmduel_%d", k)))
				{
					found[k] = o;
				}
			}
		}
		// one after the other: the last one first to his place, then the next one appears where he stood
		const int next = spawning.step - 1, was = next - 1;
		if (was >= 0 && was < spawning.count)
		{
			gentity_t* o = found[was];
			if (!o)
			{
				gi.Printf(S_COLOR_YELLOW "Film duel: %s did not appear. Look at free floor, and turn cheats on (helpusobi 1)\\n", spawning.type[was]);
				spawning.step = 0;
				return;
			}
			if (o->s.number != 0)
			{
				if (VectorCompare(spawning.at, vec3_origin))
				{
					VectorCopy(o->currentOrigin, spawning.at);
				}
				// the lone man to the left, the first one to his right, the second one further back
				static constexpr float side[3] = { -40, 40, 10 }, on[3] = { 0, 0, 85 };
				const vec3_t ang = { 0, spawning.yaw, 0 };
				vec3_t fwd, right, to;
				AngleVectors(ang, fwd, right, nullptr);
				VectorMA(spawning.at, spawning.count == 2 && was == 0 && spawning.film ? -56 : side[was], right, to);
				VectorMA(to, on[was], fwd, to);
				trace_t tr;
				gi.trace(&tr, spawning.at, o->mins, o->maxs, to, o->s.number, MASK_SOLID, G2_NOCOLLIDE, 0);
				G_SetOrigin(o, tr.endpos);
				VectorCopy(tr.endpos, o->client->ps.origin);
				gi.linkentity(o);
			}
		}
		if (next < spawning.count)
		{
			if (!found[next])
			{
				gi.SendConsoleCommand(va("npc spawn %s filmduel_%d\\n", spawning.type[next], next));
			}
			spawning.step++;
			spawning.time = level.time + (found[next] ? 0 : 450);
			return;
		}
		spawning.step = 0;
		for (int k = 0; k < spawning.count; k++)
		{
			gentity_t* o = found[k];
			if (!o)
			{
				return;
			}
			if (o->s.number != 0)
			{
				ChangeWeapon(o, WP_SABER);
				o->client->ps.weapon = WP_SABER;
				o->client->ps.weaponstate = WEAPON_READY;
				o->client->ps.SaberActivate();
				o->enemy = k ? found[0] : found[1];
				o->client->enemyTeam = o->enemy->client->playerTeam;
			}
		}
		if (spawning.film)
		{
			if (!Start(found[0], found[1], 0, decks[DECK_FILM].frames, -1, true))
			{
				gi.Printf(S_COLOR_YELLOW "Film duel: these two cannot play it (they need the _humanoid skeleton and the film clips)\\n");
			}
			return;
		}
		bool ok = true;
		for (int k = 0; k < spawning.count; k++)
		{
			ok = Fit(found[k]) && ok;
		}
		if (!ok || !Strikes() || !StartStrike(found[1], found[0], true))
		{
			gi.Printf(S_COLOR_YELLOW "Film duel: they cannot fight like this (a lit saber each, on the ground, and the _humanoid skeleton)\\n");
			return;
		}
		for (int k = 0; k < spawning.count; k++)
		{
			gi.Printf("Film duel: %s: %s\\n", spawning.type[k], formNames[formNow[found[k]->s.number]]);
		}
		if (spawning.count > 2)
		{
			Duel* d = DuelOf(found[0]);
			d->hub = found[0]->s.number;
			d->third = found[2]->s.number;
		}
	}
}

'''+s[j:]
i=s.index("	if (!Q_stricmp(what, \"spawn\"))");j=s.index("	gentity_t* self = &g_entities[0];",i)
s=s[:i]+'''	const bool fight = !Q_stricmp(what, "fight");
	if (fight || !Q_stricmp(what, "spawn"))
	{
		// spawn: the film duel, Mace against Sidious. fight A B [C]: A alone against B and C, "me" is you
		static constexpr struct { const char* name; const char* type; const char* early; } names[] = { { "mace", "md_windu_robed", nullptr }, { "sidious", "md_palpatine", nullptr },
			{ "palpatine", "md_palpatine", nullptr }, { "dooku", "md_dooku", nullptr }, { "anakin", "md_ani_ep3", nullptr }, { "obiwan", "md_obi_ep3", "md_obi_ep1" },
			{ "quigon", "md_quigon", nullptr }, { "maul", "md_maul", nullptr } };
		spawning.film = !fight;
		spawning.count = fight ? Com_Clampi(2, 3, gi.argc() - 2) : 2;
		if (fight && gi.argc() < 4)
		{
			gi.Printf("filmduel fight <one> <against> [and]   names: mace sidious dooku anakin obiwan quigon maul, me, or any NPC\\n");
			return;
		}
		bool early = false;
		for (int k = 2; k < gi.argc(); k++)
		{
			early = early || !Q_stricmp(gi.argv(k), "maul") || !Q_stricmp(gi.argv(k), "quigon");
		}
		for (int k = 0; k < spawning.count; k++)
		{
			const char* type = gi.argc() > 2 + k ? gi.argv(2 + k) : k ? "sidious" : "mace";
			for (const auto& n : names)
			{
				if (!Q_stricmp(type, n.name))
				{
					type = early && n.early ? n.early : n.type;
					break;
				}
			}
			Q_strncpyz(spawning.type[k], type, sizeof spawning.type[k]);
		}
		for (int i = 1; i < globals.num_entities; i++)
		{
			gentity_t* o = Ent(i);
			if (o && o->NPC && o->targetname && !Q_stricmpn(o->targetname, "filmduel_", 9))
			{
				o->targetname = nullptr;                                         // those of the last time keep fighting
			}
		}
		spawning.step = 1;
		spawning.time = level.time;
		spawning.yaw = g_entities[0].client->ps.viewangles[YAW];
		VectorClear(spawning.at);
		return;
	}
'''+s[j:]
r("'filmduel spawn' shows Mace against Sidious\\n","'filmduel spawn' shows Mace against Sidious, 'filmduel fight maul quigon obiwan' two against one\\n")
r("bool MD_FilmDuel_UseStrikes()\n{\n	Cvars();\n	return g_filmCombat->integer >= 1;","bool MD_FilmDuel_UseStrikes()\n{\n	Cvars();\n	return g_filmCombat->integer >= 1;")
open(f,'w',encoding='utf-8').write(s)
h='/tmp/b9/code/game/md_filmduel.h';t=open(h,encoding='utf-8').read()
a="g_filmCombat 0  off (default)\n             1  Mace Windu against Palpatine / Sidious: an attack at close\n                range starts an exchange from the film; both also use the\n                film's cuts as their own single strikes (medium style)\n             2  the same for any two fighters with one saber each\n"
assert a in t
t=t.replace(a,"""g_filmCombat 0  off (default)
             1  fighters who have a form of their own: Mace, Sidious, Dooku,
                Anakin, Vader, Obi-Wan, Qui-Gon, Maul, whatever their model
             2  the same for anybody with one saber or a staff; their form
                comes from their saber style
Forms (they belong to the skeleton, not to a character; all of them share one
time line and the places where the blades meet, so any form fights any other):
  Juyo / Vaapad, Makashi (one hand), Djem So, Soresu, Juyo with the staff,
  Juyo with half a staff. g_filmForm 1-5 chooses yours, 0 by character.
g_filmTwo 1   a second man may join against one: he goes round, looks for his
              opening, and the man in the middle fights them in turn
g_filmStaffBreak 1  a staff can be cut in two when the guard behind it breaks
""")
t=t.replace("         filmduel spawn      Mace and Sidious fight it out in front of you\n","         filmduel spawn      Mace and Sidious fight it out in front of you\n         filmduel fight maul quigon obiwan   the first one alone against the others\n                             (mace sidious dooku anakin obiwan quigon maul, me, any NPC)\n")
open(h,'w',encoding='utf-8').write(t)
