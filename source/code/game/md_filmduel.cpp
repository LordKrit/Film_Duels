/*
===========================================================================
Film duels, see md_filmduel.h (Krit, Dec 2026)
===========================================================================
*/

#include "../cgame/cg_local.h"
#include "g_local.h"
#include "b_local.h"
#include "g_functions.h"
#include "wp_saber.h"
#include "bg_local.h"
#include "../cgame/cg_media.h"
#include "md_filmduel.h"

#include <cmath>
#include <initializer_list>
#include <vector>
#include <string>

extern qboolean PM_HasAnimation(const gentity_t* ent, int animation);
extern qboolean PM_InKnockDown(const playerState_t* ps);
extern qboolean PM_InRoll(const playerState_t* ps);
extern qboolean PM_SaberInStart(int move);
extern qboolean PM_SaberInAttack(int move);
extern void SetClientViewAngle(gentity_t* ent, vec3_t angle);
extern void WP_BlockPointsDrain(const gentity_t* self, int fatigue);
extern void G_Stagger(gentity_t* hitEnt);
extern void PlayerStateToEntityState(playerState_t* ps, entityState_t* s);
extern void CGCam_Shake(float intensity, int duration);
extern void G_StartStasisEffect_FORCE_LEVEL_1(const gentity_t* ent, int me_flags = 0, int length = 1000, float time_scale = 0.0f, int spin_time = 0);
extern void SabBeh_SaberShouldBeDisarmedBlocker(gentity_t* blocker, int saberNum);
extern cvar_t* g_spskill;
extern cvar_t* g_SerenityJediEngineMode;
extern int g_saberFlashTime;
extern vec3_t g_saberFlashPos;
extern bool in_camera;
extern void ChangeWeapon(const gentity_t* ent, int new_weapon);

namespace
{
	constexpr float FILM_FPS = 30.0f;
	constexpr int BLEND_IN = 260;          // ms from where they stand to the first film pose
	constexpr int MAX_DUELS = 4;
	constexpr float REACH = 96.0f;         // an exchange starts within this distance

	struct FilmPoint { float x, y, yaw, speed; };
	struct FilmContact { int frame; int attacker; vec3_t pos; int strength; };
	struct FilmPhrase { int start, end, attacker; };
	// one piece of the strike set. line: where it goes, from: the line of the touch it starts at (-1 guard),
	// swap: the man who parried strikes now, part: which man of the clip strikes
	// (in a strike that lands, from is the frame at which the parry would have come)
	struct Move { int line, from, swap, part, first, touch, last; };
	constexpr int LINES = 8;                         // one for every direction key
	struct FilmData
	{
		bool tried = false, ok = false;
		int frames = 0;
		int anim[2] = { -1, -1 };
		std::vector<FilmPoint> path[2];
		std::vector<FilmContact> contacts;
		std::vector<FilmPhrase> phrases;
		std::vector<std::pair<int, int>> pushes;
		std::vector<Move> strikes, lands, outs;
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
	};
	enum { DECK_FILM, DECK_STRIKES, MAX_DECKS };
	const char* const deckFiles[MAX_DECKS] = { "rots_office", "strikes" };
	FilmData decks[MAX_DECKS];

	struct Duel
	{
		bool on = false;
		bool wholeFilm = false;
		int ent[2] = { -1, -1 };             // [0] plays Mace's part, [1] Sidious' part
		int startFrame = 0, startTime = 0, lastFrame = 0, endFrame = 0;
		int deck = DECK_FILM;
		int phrase = 0;
		int starter = 0;                     // part of the one who attacked first
		vec3_t stage = { 0, 0, 0 };
		float stageYaw = 0, scale = 1;
		vec3_t from[2] = {};
		bool fast[2] = { false, false };
		int attackTime[2] = { 0, 0 };        // last press of attack / block
		int blockTime[2] = { 0, 0 };
		int buttons[2] = { 0, 0 };
		int away[2] = { 0, 0 };              // wants to get out (back or jump)
		int key[2] = { -1, -1 };             // line asked for at the last press of attack, -1 none
		int back[2] = { 0, 0 };              // last press of back, for the dodge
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
	};
	Duel duels[MAX_DUELS];
	int cooldown[MAX_GENTITIES];
	bool wasAttacking[MAX_GENTITIES];
	int nextPhrase = 0;
	int lastTime = 0;

	struct Spawning { int step = 0; int time = 0; char type[2][64] = {}; vec3_t at = {}; float yaw = 0; } spawning;

	cvar_t* g_filmCombat = nullptr;
	cvar_t* g_filmChain = nullptr;
	cvar_t* g_filmCamera = nullptr;
	cvar_t* g_filmStrikes = nullptr;
	cvar_t* g_filmDamage = nullptr;
	cvar_t* g_filmTempo = nullptr;
	cvar_t* g_filmStart = nullptr;
	cvar_t* g_filmChance = nullptr;
	cvar_t* g_filmRest = nullptr;
	cvar_t* g_filmSkill = nullptr;
	cvar_t* g_filmDebug = nullptr;
	int clashCount[MAX_GENTITIES];
	int clashTime[MAX_GENTITIES];
	int seenFlash = 0;

	void Cvars()
	{
		if (g_filmCombat)
		{
			return;
		}
		g_filmCombat = gi.cvar("g_filmCombat", "0", 0);
		g_filmChain = gi.cvar("g_filmChain", "65", CVAR_ARCHIVE);     // % chance that an NPC goes on after a phrase
		g_filmCamera = gi.cvar("g_filmCamera", "1", CVAR_ARCHIVE);    // side view while you are in an exchange
		g_filmStrikes = gi.cvar("g_filmStrikes", "1", CVAR_ARCHIVE);  // 1 single strikes, you choose each one; 0 phrases of the film
		g_filmDamage = gi.cvar("g_filmDamage", "25", CVAR_ARCHIVE);   // a strike that nobody parried
		g_filmTempo = gi.cvar("g_filmTempo", "1", CVAR_ARCHIVE);      // speed of the strikes
		g_filmStart = gi.cvar("g_filmStart", "1", CVAR_ARCHIVE);      // 1 a duel grows out of a clash, by chance; 0 every attack starts one
		g_filmChance = gi.cvar("g_filmChance", "35", CVAR_ARCHIVE);   // % for the first clash, more with every further one
		g_filmRest = gi.cvar("g_filmRest", "6", CVAR_ARCHIVE);        // seconds of normal fighting after a duel
		g_filmSkill = gi.cvar("g_filmSkill", "0", CVAR_ARCHIVE);      // 0 by the difficulty of the game, 1 easy .. 5 master
		g_filmDebug = gi.cvar("g_filmDebug", "0", 0);                 // says what the other man is up to
	}

	int AnimId(const char* name)
	{
		for (int i = 0; animTable[i].name; i++)
		{
			if (!Q_stricmp(animTable[i].name, name))
			{
				return animTable[i].id;
			}
		}
		return -1;
	}

	bool LoadDeck(const int number)
	{
		FilmData& film = decks[number];
		if (film.tried)
		{
			return film.ok;
		}
		film.tried = true;
		char* buffer = nullptr;
		const int len = gi.FS_ReadFile(va("ext_data/filmduel/%s.fdl", deckFiles[number]), reinterpret_cast<void**>(&buffer));
		if (len <= 0 || !buffer)
		{
			gi.Printf(S_COLOR_YELLOW "Film duels: ext_data/filmduel/%s.fdl not found\n", deckFiles[number]);
			return false;
		}
		std::string text(buffer, len);
		gi.FS_FreeFile(buffer);
		size_t pos = 0;
		while (pos < text.size())
		{
			size_t e = text.find('\n', pos);
			if (e == std::string::npos)
			{
				e = text.size();
			}
			const std::string line = text.substr(pos, e - pos);
			pos = e + 1;
			int f = 0, a = 0, b = 0;
			FilmPoint p[2] = {};
			vec3_t v = {};
			char n[3][64] = {};
			if (sscanf(line.c_str(), "p %d %f %f %f %f %f %f %f %f", &f, &p[0].x, &p[0].y, &p[0].yaw, &p[0].speed,
				&p[1].x, &p[1].y, &p[1].yaw, &p[1].speed) == 9)
			{
				film.path[0].push_back(p[0]);
				film.path[1].push_back(p[1]);
			}
			else if (sscanf(line.c_str(), "contact %d %d %f %f %f %d", &f, &a, &v[0], &v[1], &v[2], &b) == 6)
			{
				FilmContact c = {};
				c.frame = f;
				c.attacker = a ? 1 : 0;
				VectorCopy(v, c.pos);
				c.strength = b;
				film.contacts.push_back(c);
			}
			else if (sscanf(line.c_str(), "phrase %d %d %d", &f, &a, &b) == 3)
			{
				film.phrases.push_back({ f, a, b ? 1 : 0 });
			}
			else if (Move m = {}; sscanf(line.c_str(), "%15s %d %d %d %d %d %d %d", n[0], &m.line, &m.from, &m.swap, &m.part, &m.first, &m.touch, &m.last) == 8)
			{
				if (m.line >= 0 && m.line < LINES && m.part >= 0 && m.part < 2 && m.first <= m.touch && m.touch <= m.last)
				{
					const struct { const char* name; std::vector<Move>* list; } kinds[] = { { "strike", &film.strikes }, { "land", &film.lands },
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
					}
				}
			}
			else if (sscanf(line.c_str(), "push %d %d", &f, &a) == 2)
			{
				film.pushes.push_back({ f, a ? 1 : 0 });
			}
			else if (sscanf(line.c_str(), "duel %63s %d %63s %63s", n[0], &f, n[1], n[2]) == 4)
			{
				film.frames = f;
				film.anim[0] = AnimId(n[1]);
				film.anim[1] = AnimId(n[2]);
			}
		}
		film.ok = film.anim[0] >= 0 && film.anim[1] >= 0 && film.frames > 0 && !(film.phrases.empty() && film.strikes.empty())
			&& static_cast<int>(film.path[0].size()) == film.frames;
		if (!film.ok)
		{
			gi.Printf(S_COLOR_YELLOW "Film duels: %s.fdl could not be used\n", deckFiles[number]);
		}
		return film.ok;
	}

	const Move* FindOut(const std::vector<Move>& list, const int line)
	{
		for (const Move& m : list)
		{
			if (m.line == line)
			{
				return &m;
			}
		}
		return nullptr;
	}

	// one of the pieces with this line (-1 any), swap and from (-2 any)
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

	const Move* FindStrike(const int from, const int line, const int swap)
	{
		for (const Move& m : decks[DECK_STRIKES].strikes)
		{
			if (m.from == from && m.line == line && m.swap == swap)
			{
				return &m;
			}
		}
		return nullptr;
	}

	bool Load()
	{
		if (LoadDeck(DECK_STRIKES))
		{
			// all or nothing: every line from guard and from every touch, for both men
			FilmData& d = decks[DECK_STRIKES];
			for (int b = 0; b < LINES && d.ok; b++)
			{
				d.ok = FindStrike(-1, b, 0) && FindOut(d.lands, b) && FindOut(d.outs, b) && FindOut(d.dodges, b) && FindBreak(b, 0) && FindBreak(b, 1);
				for (int a = 0; a < LINES && d.ok; a++)
				{
					d.ok = FindStrike(a, b, 0) && FindStrike(a, b, 1);
				}
			}
			d.ok = d.ok && !d.locks.empty() && !d.circles.empty() && !d.exits.empty() && !d.evades.empty() && !d.knees.empty() && !d.holds.empty();
			for (int k = 0; k < 2 && d.ok; k++)
			{
				d.ok = Pick(d.retreats, -1, k) && Pick(d.shoves, 0, k) && Pick(d.shoves, 1, k) && Pick(d.shoves, 2, k) && Pick(d.recovers, -1, k) && Pick(d.tumbles, -1, k);
			}
			if (!d.ok)
			{
				gi.Printf(S_COLOR_YELLOW "Film duels: strikes.fdl is not complete\n");
			}
		}
		return LoadDeck(DECK_FILM);
	}

	bool Strikes()
	{
		return g_filmStrikes->integer && decks[DECK_STRIKES].ok;
	}

	gentity_t* Ent(const int n)
	{
		return n >= 0 && n < ENTITYNUM_WORLD && g_entities[n].inuse && g_entities[n].client ? &g_entities[n] : nullptr;
	}

	Duel* DuelOf(const gentity_t* ent, int* part = nullptr)
	{
		if (!ent)
		{
			return nullptr;
		}
		for (Duel& d : duels)
		{
			for (int k = 0; d.on && k < 2; k++)
			{
				if (d.ent[k] == ent->s.number)
				{
					if (part)
					{
						*part = k;
					}
					return &d;
				}
			}
		}
		return nullptr;
	}

	const animation_t* Clip(const gentity_t* ent, const int part, const int deck = DECK_FILM)
	{
		const FilmData& film = decks[deck];
		const int set = ent->client->clientInfo.animFileIndex;
		if (set < 0 || set >= level.numKnownAnimFileSets || film.anim[part] < 0)
		{
			return nullptr;
		}
		const animation_t* a = &level.knownAnimFileSets[set].animations[film.anim[part]];
		return a->numFrames >= film.frames ? a : nullptr;
	}

	// 0 Mace, 1 Palpatine / Sidious, -1 anyone else: from the model he really uses
	int PartOf(const gentity_t* ent)
	{
		if (!ent->ghoul2.size() || ent->playerModel < 0 || ent->playerModel >= ent->ghoul2.size())
		{
			return -1;
		}
		char name[MAX_QPATH] = {};
		Q_strncpyz(name, ent->ghoul2[ent->playerModel].mFileName, sizeof name);
		Q_strlwr(name);
		if (strstr(name, "mace") || strstr(name, "windu"))
		{
			return 0;
		}
		if (strstr(name, "palpatine") || strstr(name, "sidious") || strstr(name, "emperor"))
		{
			return 1;
		}
		return -1;
	}

	bool Fit(const gentity_t* ent)
	{
		if (!ent || !ent->inuse || !ent->client || ent->health <= 0 || ent->playerModel < 0 || !ent->ghoul2.size())
		{
			return false;
		}
		const playerState_t& ps = ent->client->ps;
		if (ps.weapon != WP_SABER || !ent->client->ps.SaberActive() || ps.dualSabers || ps.saber[0].numBlades != 1
			|| ps.saberInFlight || ps.groundEntityNum == ENTITYNUM_NONE || ps.saberLockTime > level.time
			|| ps.m_iVehicleNum || ent->s.m_iVehicleNum)
		{
			return false;
		}
		if (PM_InKnockDown(&ps) || PM_InRoll(&ps))
		{
			return false;
		}
		if (Strikes() && (!Clip(ent, 0, DECK_STRIKES) || !Clip(ent, 1, DECK_STRIKES)))
		{
			return false;
		}
		return Clip(ent, 0) && Clip(ent, 1);
	}

	float ModelScale(const gentity_t* ent)
	{
		return ent->s.modelScale[2] > 0.1f ? ent->s.modelScale[2] : 1.0f;
	}

	void OnStage(const Duel& d, const float x, const float y, vec3_t out)
	{
		const float r = DEG2RAD(d.stageYaw), c = cosf(r), s = sinf(r);
		out[0] = d.stage[0] + (x * c - y * s) * d.scale;
		out[1] = d.stage[1] + (x * s + y * c) * d.scale;
		out[2] = d.stage[2];
	}

	float FilmFrame(const Duel& d)
	{
		if (d.lockFrame >= 0)
		{
			return d.lockFrame;
		}
		return d.startFrame + (level.time - d.startTime) * 0.001f * FILM_FPS * d.rate;
	}

	FilmPoint PathAt(const int part, const float frame, const int deck)
	{
		const FilmData& film = decks[deck];
		const std::vector<FilmPoint>& p = film.path[part];
		const int last = static_cast<int>(p.size()) - 1;
		const int i = Com_Clampi(0, last, static_cast<int>(frame));
		const int j = i < last ? i + 1 : last;
		const float t = Com_Clamp(0.0f, 1.0f, frame - i);
		FilmPoint o = p[i];
		o.x += (p[j].x - o.x) * t;
		o.y += (p[j].y - o.y) * t;
		o.yaw = LerpAngle(p[i].yaw, p[j].yaw, t);
		o.speed += (p[j].speed - o.speed) * t;
		return o;
	}

	void PlayClip(gentity_t* ent, const int part, const float frame, const int blend, const int deck, const float rate = 1.0f)
	{
		const FilmData& film = decks[deck];
		const animation_t* a = Clip(ent, part, deck);
		if (!a)
		{
			return;
		}
		CGhoul2Info* g = &ent->ghoul2[ent->playerModel];
		const int t = cg.time ? cg.time : level.time;
		const int first = a->firstFrame, end = a->firstFrame + film.frames;
		const float at = first + frame;
		const int flags = BONE_ANIM_OVERRIDE_FREEZE | (blend > 0 ? BONE_ANIM_BLEND : 0);
		gi.G2API_SetAnimIndex(g, 0);
		// 50 ms a frame is speed 1, the film runs at 30 frames a second. Not taken from animation.cfg, whose whole
		// milliseconds would drift against the steps over a long duel.
		const float speed = FILM_FPS / 20.0f * rate;
		for (const int bone : { ent->rootBone, ent->lowerLumbarBone, ent->motionBone })
		{
			if (bone != -1)
			{
				gi.G2API_SetBoneAnimIndex(g, bone, first, end, flags, speed, t, at, blend);
			}
		}
		playerState_t& ps = ent->client->ps;
		ps.torsoAnim = ps.legsAnim = film.anim[part];
		ps.torsoAnimTimer = ps.legsAnimTimer = static_cast<int>((film.frames - frame) * 1000 / FILM_FPS);
	}

	// stand in one pose between two frames: the blade lock moves with the balance, not with the time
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

	void Place(gentity_t* ent, const vec3_t at, const float yaw)
	{
		playerState_t& ps = ent->client->ps;
		VectorCopy(at, ps.origin);
		VectorCopy(at, ent->currentOrigin);
		VectorClear(ps.velocity);
		ps.groundEntityNum = ENTITYNUM_WORLD;
		vec3_t ang = { 0, AngleNormalize180(yaw), 0 };
		SetClientViewAngle(ent, ang);
		VectorCopy(ang, ent->currentAngles);
		ps.movementDir = 0;
		ps.speed = 0;
		VectorClear(ps.moveDir);
		if (ent->NPC)
		{
			ent->NPC->desiredYaw = ent->NPC->lockedDesiredYaw = ang[YAW];
			ent->NPC->desiredPitch = ent->NPC->lockedDesiredPitch = 0;
		}
		PlayerStateToEntityState(&ps, &ent->s);
		gi.linkentity(ent);
	}

	void Quiet(gentity_t* ent)
	{
		playerState_t& ps = ent->client->ps;
		ps.saberMove = ps.saberMoveNext = LS_READY;
		ps.saberBlocked = BLOCKED_NONE;
		ps.saberBlocking = BLK_NO;
		ps.weaponTime = 0;
		ps.weaponstate = WEAPON_READY;
	}

	void Finish(Duel& d, const int loser)
	{
		if (!d.on)
		{
			return;
		}
		d.on = false;
		for (int k = 0; k < 2; k++)
		{
			gentity_t* e = Ent(d.ent[k]);
			if (!e)
			{
				continue;
			}
			playerState_t& ps = e->client->ps;
			ps.communicatingflags &= ~(1 << CF_SABERLOCKING);
			ps.torsoAnimTimer = ps.legsAnimTimer = 0;
			Quiet(e);
			cooldown[d.ent[k]] = level.time + (d.deck == DECK_FILM ? Q_irand(1400, 2600) : g_filmStart->integer ? static_cast<int>(1000 * g_filmRest->value * Q_flrand(0.7f, 1.3f)) : e->s.number == 0 ? 100 : Q_irand(300, 800));
			clashCount[d.ent[k]] = 0;
			if (e->health > 0 && k == loser)
			{
				ps.blockPoints = Q_max(ps.blockPoints, 20);
				G_Stagger(e);
				G_AddEvent(e, EV_PAIN, 50);
			}
		}
	}

	// lay the floor plan of the clip over the two where they stand now
	void Stage(Duel& d, const float frame)
	{
		const gentity_t* one = Ent(d.ent[0]);
		const gentity_t* two = Ent(d.ent[1]);
		VectorCopy(one->currentOrigin, d.from[0]);
		VectorCopy(two->currentOrigin, d.from[1]);
		const FilmPoint a = PathAt(0, frame, d.deck), b = PathAt(1, frame, d.deck);
		vec3_t dir, m;
		VectorSubtract(two->currentOrigin, one->currentOrigin, dir);
		// the line between the two men in the clip, not where the first one looks
		d.stageYaw = AngleNormalize180(vectoyaw(dir) - RAD2DEG(atan2f(b.y - a.y, b.x - a.x)));
		VectorClear(d.stage);
		OnStage(d, (a.x + b.x) * 0.5f, (a.y + b.y) * 0.5f, m);
		for (int i = 0; i < 2; i++)
		{
			d.stage[i] = (one->currentOrigin[i] + two->currentOrigin[i]) * 0.5f - m[i];
		}
	}

	bool Start(gentity_t* mace, gentity_t* sid, const int startFrame, const int endFrame, const int starter, const bool whole, const int deck = DECK_FILM)
	{
		Duel* d = nullptr;
		for (Duel& x : duels)
		{
			if (!x.on)
			{
				d = &x;
				break;
			}
		}
		if (!d || !Clip(mace, 0, deck) || !Clip(sid, 1, deck))
		{
			return false;
		}
		*d = Duel();
		d->on = true;
		d->wholeFilm = whole;
		d->deck = deck;
		d->ent[0] = mace->s.number;
		d->ent[1] = sid->s.number;
		d->startFrame = d->lastFrame = startFrame;
		d->endFrame = endFrame;
		d->starter = starter;
		d->startTime = level.time;
		d->scale = (ModelScale(mace) + ModelScale(sid)) * 0.5f;
		Stage(*d, static_cast<float>(startFrame));
		for (int k = 0; k < 2; k++)
		{
			gentity_t* e = k ? sid : mace;
			Quiet(e);
			PlayClip(e, k, static_cast<float>(startFrame), BLEND_IN, deck);
		}
		return true;
	}

	void Clash(const Duel& d, const FilmContact& c)
	{
		vec3_t p;
		OnStage(d, c.pos[0], c.pos[1], p);
		const gentity_t* a = Ent(d.ent[0]);
		const gentity_t* b = Ent(d.ent[1]);
		p[2] = (a->currentOrigin[2] + b->currentOrigin[2]) * 0.5f + c.pos[2] * d.scale;
		const int mode = g_SerenityJediEngineMode ? g_SerenityJediEngineMode->integer : 0;
		G_PlayEffect(mode == 2 ? "saber/saber_block_AMD" : mode ? "saber/saber_block_MD" : "saber/saber_block", p);
		g_saberFlashTime = level.time - 50;
		VectorCopy(p, g_saberFlashPos);
		gentity_t* def = Ent(d.ent[1 - c.attacker]);
		G_Sound(def, G_SoundIndex(va("sound/weapons/saber/saberblock%d.mp3", Q_irand(1, 9))));
		if (c.strength >= 8 && (d.ent[0] == 0 || d.ent[1] == 0))
		{
			CGCam_Shake(0.12f + 0.012f * c.strength + 0.15f * d.heat, 140);
		}
	}

	// what a clash costs; false: his guard is broken
	bool Defend(Duel& d, const FilmContact& c)
	{
		const int def = 1 - c.attacker;
		const gentity_t* e = Ent(d.ent[def]);
		int cost = d.deck == DECK_STRIKES ? 3 + c.strength / 4 : 4 + c.strength / 3;
		if (e->s.number == 0)
		{
			if (level.time - d.blockTime[def] < 260)
			{
				cost = 1;                                                  // pressed block just in time
			}
			else if (d.buttons[def] & BUTTON_BLOCK)
			{
				cost = cost * 2 / 3;                                       // held
			}
			else
			{
				cost = cost * 3 / 2;
			}
		}
		else
		{
			cost = e->NPC && e->NPC->rank >= RANK_LT ? cost * 3 / 4 : cost;
		}
		if (d.ent[c.attacker] == 0 && level.time - d.attackTime[c.attacker] < 260)
		{
			cost += 5;                                                     // struck in time with the film
		}
		WP_BlockPointsDrain(e, cost);
		return e->client->ps.blockPoints > 3;
	}


	// ---------------------------------------------------------------- single strikes
	// Eight lines of attack, one for every direction key. Each comes with its parry, and from the touch of any
	// line both men can go on into any other one, the striker as well as the man who parried.

	// 0 forward (head), then round: 1 forward left, 2 left, 3 back left, 4 back, 5 back right, 6 right, 7 forward right
	int LineOf(const usercmd_t& cmd)
	{
		const int f = cmd.forwardmove > 20 ? 1 : cmd.forwardmove < -20 ? -1 : 0, r = cmd.rightmove > 20 ? 1 : cmd.rightmove < -20 ? -1 : 0;
		static constexpr int table[3][3] = { { 3, 4, 5 }, { 2, -1, 6 }, { 1, 0, 7 } };
		return table[f + 1][r + 1];
	}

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

	// play this piece from "frame" on. striker: which of the two (0 or 1, as they are now) strikes in it
	void Go(Duel& d, const Move& m, const int phase, const int striker, const float frame, const int blend, const float rate)
	{
		if (striker != m.part)
		{
			// the clip has the striker in the other part
			for (int* pair : { d.ent, d.attackTime, d.blockTime, d.buttons, d.away, d.key, d.back, d.jump, d.push, d.tired })
			{
				const int t = pair[0];
				pair[0] = pair[1];
				pair[1] = t;
			}
			d.fast[0] = d.fast[1] = false;
			d.drive = -d.drive;
		}
		d.deck = DECK_STRIKES;
		d.move = &m;
		d.phase = static_cast<decltype(d.phase)>(phase);
		d.starter = m.part;
		d.settled = d.perfect = d.feinted = d.feintRolled = false;
		d.lockFrame = -1;
		if (phase != Duel::SWING && phase != Duel::LAND)
		{
			d.counter = false;
		}
		if (phase != Duel::LAND && phase != Duel::SWING)
		{
			d.free = false;
		}
		d.rate = rate * Com_Clamp(0.5f, 1.5f, g_filmTempo->value);
		d.startTime = level.time;
		d.lastFrame = static_cast<int>(frame);
		d.endFrame = m.last;
		d.blend = blend;
		Stage(d, frame);
		// startFrame is a whole frame: put the rest into the start time
		d.startFrame = static_cast<int>(frame);
		const int rest = static_cast<int>((frame - d.startFrame) * 1000.0f / (FILM_FPS * d.rate));
		d.startTime -= rest;
		for (int k = 0; k < 2; k++)
		{
			PlayClip(Ent(d.ent[k]), k, frame, blend, d.deck, d.rate);
		}
	}

	float Tempo(const Duel& d)
	{
		// it heats up, and no two are alike
		return (0.98f + 0.40f * d.heat) * Q_flrand(0.95f, 1.07f);
	}

	bool StartStrike(gentity_t* attacker, gentity_t* defender, const bool grace = false)
	{
		int line = attacker->s.number == 0 ? LineOf(attacker->client->usercmd) : -1;
		if (line < 0)
		{
			line = AnyLine(-1, attacker, defender);
		}
		const Move* m = FindStrike(-1, line, 0);
		if (!m || !Start(m->part == 0 ? attacker : defender, m->part == 0 ? defender : attacker, m->first, m->last, m->part, false, DECK_STRIKES))
		{
			return false;
		}
		Duel* d = DuelOf(attacker);
		Go(*d, *m, Duel::SWING, m->part, static_cast<float>(m->first), 200, Q_flrand(0.95f, 1.06f));
		d->grace = grace;
		Mood(attacker, defender, true);
		Mood(defender, attacker, true);
		d->burst = Burst(*d, attacker);
		SeeStrike(attacker, defender, line);
		return true;
	}

	// does he get his blade there in time?
	bool Parries(Duel& d, const int def, const int line)
	{
		const gentity_t* e = Ent(d.ent[def]);
		const gentity_t* o = Ent(d.ent[1 - def]);
		if (e->s.number == 0)
		{
			d.perfect = level.time - d.blockTime[def] < 180;
			return d.grace || d.perfect || d.buttons[def] & BUTTON_BLOCK;
		}
		// a trained man parries nearly everything while his guard is good. Wear it down, surprise him, and strikes get through
		const Mind& m = MindOf(e, o);
		const float s = Skill(e), knew = Expects(m, line);
		const int guard = e->client->ps.blockPoints;
		float chance = 0.84f + 0.14f * s;
		if (guard < 55)
		{
			chance *= 0.45f + 0.55f * guard / 55.0f;
		}
		if (d.offEnt == d.ent[def] && level.time < d.off)
		{
			// he has just struck into the air. Against one who does nothing else but get out of the way he no longer
			// puts all his weight into it, and is back sooner
			chance -= (0.38f - 0.30f * s) * (1.0f - 0.85f * s * Q_min(1.0f, 1.8f * m.evades));
		}
		if (d.feinted)
		{
			chance -= 0.34f * (1.0f - 0.65f * s);                              // that is not what he was ready for
		}
		chance += 0.10f * knew - (d.power == 2 ? 0.08f * (1.0f - 0.5f * s) : d.power == 0 ? -0.02f : 0.0f);
		float perfect = 0.05f + 0.17f * s + (0.20f + 0.48f * s) * knew + ByMood(e, 0.0f, 0.13f, 0.03f, -0.03f, 0.0f) - 0.10f * d.heat * (1.0f - s)
			+ (d.power == 2 ? 0.06f + 0.06f * s : d.power == 0 ? -0.04f : 0.0f);   // a heavy one is seen from afar, a light one hardly
		if (d.tired[def] > 1)
		{
			chance -= 0.05f * d.tired[def];                                // always on the run: his feet are not where they should be
		}
		if (d.feinted)
		{
			perfect *= 0.25f;
		}
		d.perfect = Roll(perfect);
		return d.perfect || Roll(chance);
	}

	void Struck(const Duel& d, gentity_t* att, gentity_t* man)
	{
		vec3_t dir, at;
		VectorSubtract(man->currentOrigin, att->currentOrigin, dir);
		dir[2] = 0;
		VectorNormalize(dir);
		VectorMA(man->currentOrigin, -8, dir, at);
		static constexpr float height[LINES] = { 30, 24, 14, 2, 0, 2, 8, 26 };
		at[2] += height[d.move->line];
		G_PlayEffect("saber/saber_bodyhit", at);
		G_Sound(man, G_SoundIndex(va("sound/weapons/saber/saberhit%d.mp3", Q_irand(1, 3))));
		if (d.ent[0] == 0 || d.ent[1] == 0)
		{
			CGCam_Shake(0.22f, 180);
		}
		if (g_filmDamage->integer > 0)
		{
			G_Damage(man, att, att, dir, at, Q_max(1, static_cast<int>(g_filmDamage->integer * (d.free ? 1.5f : d.power == 2 ? 1.35f : d.power == 0 ? 0.75f : 1.0f))), DAMAGE_NO_KNOCKBACK | DAMAGE_NO_ARMOR, MOD_SABER, HL_CHEST);
		}
	}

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

	void Step(Duel& d)
	{
		const FilmData& film = decks[d.deck];
		const bool strikes = d.deck != DECK_FILM;
		gentity_t* e[2] = { Ent(d.ent[0]), Ent(d.ent[1]) };
		if (!e[0] || !e[1] || e[0]->health <= 0 || e[1]->health <= 0 || level.time < d.startTime
			|| (in_camera && !d.wholeFilm))
		{
			Finish(d, -1);
			return;
		}
		for (int k = 0; k < 2; k++)
		{
			// knocked over, gripped, his saber gone: the fight goes on without the film
			const playerState_t& ps = e[k]->client->ps;
			if (PM_InKnockDown(&ps) || !e[k]->client->ps.SaberActive() || ps.weapon != WP_SABER || ps.saberInFlight || !Clip(e[k], k, d.deck))
			{
				Finish(d, -1);
				return;
			}
		}
		const float frame = FilmFrame(d);
		const int now = Q_min(static_cast<int>(frame), film.frames - 1);

		for (const FilmContact& c : film.contacts)
		{
			if (c.frame > d.lastFrame && c.frame <= now)
			{
				if (strikes)
				{
					continue;                                                   // a strike has its own touch
				}
				Clash(d, c);
				if (!d.wholeFilm && !Defend(d, c))
				{
					Finish(d, 1 - c.attacker);
					return;
				}
			}
		}
		for (const std::pair<int, int>& p : film.pushes)
		{
			if (p.first > d.lastFrame && p.first <= now)
			{
				G_Sound(e[p.second], G_SoundIndex("sound/weapons/force/push.wav"));
			}
		}
		const int before = d.lastFrame;
		d.lastFrame = now;
		if (strikes && StrikeStep(d, e, before, now) != GOES_ON)
		{
			return;                                                             // over, or other men and frames from the next one on
		}

		// a phrase is over: go on, or step apart?
		if (!strikes && !d.wholeFilm && now >= d.endFrame)
		{
			bool go = false;
			for (int k = 0; k < 2; k++)
			{
				if (d.ent[k] == 0 && (d.buttons[k] & BUTTON_ATTACK || level.time - d.attackTime[k] < 700))
				{
					go = true;
				}
			}
			if (d.ent[0] != 0 && d.ent[1] != 0 || !go && d.starter >= 0 && d.ent[d.starter] != 0)
			{
				go = Q_irand(0, 99) < g_filmChain->integer;
			}
			const int n = d.phrase + 1;
			nextPhrase = n % static_cast<int>(film.phrases.size());
			if (!go || n >= static_cast<int>(film.phrases.size()) || film.phrases[n].start != film.phrases[d.phrase].end)
			{
				Finish(d, -1);
				return;
			}
			d.phrase = n;
			d.endFrame = film.phrases[n].end;
			d.starter = film.phrases[n].attacker;
		}
		if (d.wholeFilm && now >= d.endFrame - 1)
		{
			Finish(d, -1);
			return;
		}
		if (!d.wholeFilm && !strikes && level.time - d.startTime > 500)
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

		// where both stand now, on the real floor and not through walls
		vec3_t to[2];
		float yaw[2];
		const float in = Com_Clamp(0.0f, 1.0f, (level.time - d.startTime) / static_cast<float>(d.blend));
		const float ease = in * in * (3.0f - 2.0f * in);
		for (int k = 0; k < 2; k++)
		{
			const FilmPoint p = PathAt(k, frame, d.deck);
			OnStage(d, p.x, p.y, to[k]);
			for (int i = 0; i < 2; i++)
			{
				to[k][i] = d.from[k][i] + (to[k][i] - d.from[k][i]) * ease;
			}
			to[k][2] = e[k]->currentOrigin[2];
			yaw[k] = p.yaw + d.stageYaw;
			// a swing you can hear and see
			const bool fast = p.speed * d.rate > 9.0f;
			if (fast && !d.fast[k])
			{
				G_SoundOnEnt(e[k], CHAN_WEAPON, va("sound/weapons/saber/saberhup%d.wav", Q_irand(1, 9)));
			}
			d.fast[k] = fast;
			e[k]->client->ps.saberMove = fast ? LS_A_R2L : LS_READY;          // the blade's trail; no damage is traced
		}
		vec3_t shift = { 0, 0, 0 };
		constexpr int mask = CONTENTS_SOLID | CONTENTS_PLAYERCLIP | CONTENTS_MONSTERCLIP;
		const vec3_t mins = { -14, -14, -8 }, maxs = { 14, 14, 30 };
		for (int k = 0; k < 2; k++)
		{
			trace_t tr;
			vec3_t a, b;
			VectorCopy(e[k]->currentOrigin, a);
			VectorAdd(to[k], shift, b);
			a[2] += 6;
			b[2] += 6;
			gi.trace(&tr, a, mins, maxs, b, e[k]->s.number, mask, G2_NOCOLLIDE, 0);
			if (!tr.startsolid && !tr.allsolid && tr.fraction < 1.0f)
			{
				// a wall: the whole stage gives way, so that the two keep their distance
				shift[0] += tr.endpos[0] - b[0];
				shift[1] += tr.endpos[1] - b[1];
			}
		}
		d.stage[0] += shift[0];
		d.stage[1] += shift[1];
		for (int k = 0; k < 2; k++)
		{
			trace_t tr;
			vec3_t a, b;
			VectorAdd(to[k], shift, a);
			VectorCopy(a, b);
			a[2] += 20;
			b[2] -= 40;
			const vec3_t fmins = { -12, -12, -24 }, fmaxs = { 12, 12, 8 };
			gi.trace(&tr, a, fmins, fmaxs, b, e[k]->s.number, mask, G2_NOCOLLIDE, 0);
			if (tr.fraction >= 1.0f)
			{
				Finish(d, -1);                                                 // the edge of a floor
				return;
			}
			vec3_t at = { a[0], a[1], tr.startsolid ? e[k]->currentOrigin[2] : tr.endpos[2] };
			// something else changed his animation: put him back into the film
			if (e[k]->client->ps.legsAnim != film.anim[k] || e[k]->client->ps.torsoAnim != film.anim[k])
			{
				PlayClip(e[k], k, frame, 100, d.deck, d.rate);
			}
			if (d.lockFrame >= 0)
			{
				HoldClip(e[k], k, frame, d.deck);
			}
			e[k]->client->ps.torsoAnimTimer = e[k]->client->ps.legsAnimTimer = 1000;
			Place(e[k], at, yaw[k]);
			if (d.ent[k] == 0 && g_filmCamera->integer)
			{
				e[k]->client->ps.communicatingflags |= 1 << CF_SABERLOCKING;   // the saber lock's side camera
			}
		}
	}

	gentity_t* Opponent(gentity_t* ent, const float reach)
	{
		gentity_t* best = nullptr;
		float bestDist = reach;
		vec3_t fwd;
		vec3_t ang = { 0, ent->client->ps.viewangles[YAW], 0 };
		AngleVectors(ang, fwd, nullptr, nullptr);
		for (int i = 0; i < globals.num_entities; i++)
		{
			gentity_t* o = Ent(i);
			if (!o || o == ent || o->health <= 0 || DuelOf(o))
			{
				continue;
			}
			if (ent->s.number != 0 && ent->enemy != o)
			{
				continue;
			}
			if (ent->s.number == 0 && o->client->playerTeam == ent->client->playerTeam && o->enemy != ent)
			{
				continue;                                                      // not at a friend
			}
			vec3_t d;
			VectorSubtract(o->currentOrigin, ent->currentOrigin, d);
			if (fabsf(d[2]) > 24)
			{
				continue;
			}
			d[2] = 0;
			const float l = VectorNormalize(d);
			if (l < bestDist && DotProduct(d, fwd) > 0.4f && Fit(o))
			{
				best = o;
				bestDist = l;
			}
		}
		return best;
	}

	void LookForExchanges()
	{
		const FilmData& film = decks[DECK_FILM];
		for (int i = 0; i < globals.num_entities; i++)
		{
			gentity_t* e = Ent(i);
			if (!e || e->health <= 0 || e->client->ps.weapon != WP_SABER)
			{
				continue;
			}
			const bool attacking = PM_SaberInStart(e->client->ps.saberMove) || PM_SaberInAttack(e->client->ps.saberMove);
			const bool fresh = attacking && !wasAttacking[i];
			wasAttacking[i] = attacking;
			if (!fresh || cooldown[i] > level.time || DuelOf(e) || !Fit(e))
			{
				continue;
			}
			gentity_t* o = Opponent(e, REACH);
			if (!o || cooldown[o->s.number] > level.time)
			{
				continue;
			}
			const int pe = PartOf(e), po = PartOf(o);
			const bool pair = pe >= 0 && po >= 0 && pe != po;
			if (!pair && g_filmCombat->integer < 2)
			{
				continue;
			}
			if (Strikes())
			{
				if (!g_filmStart->integer)
				{
					StartStrike(e, o);
				}
				continue;
			}
			// the next phrase of the film in which his part attacks first
			const int count = static_cast<int>(film.phrases.size());
			int n = nextPhrase % count;
			int part = pe;
			if (!pair)
			{
				part = pe >= 0 ? pe : po >= 0 ? 1 - po : film.phrases[n].attacker;
			}
			for (int t = 0; t < count && film.phrases[n].attacker != part; t++)
			{
				n = (n + 1) % count;
			}
			const FilmPhrase& ph = film.phrases[n];
			gentity_t* mace = part == 0 ? e : o;
			gentity_t* sid = part == 0 ? o : e;
			if (Start(mace, sid, ph.start, ph.end, part, false))
			{
				Duel* d = DuelOf(e);
				d->phrase = n;
				d->attackTime[part] = level.time;
			}
		}
	}

	// normal fighting, and two blades have just met: now and then a duel grows out of it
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
		if (!spawning.step || level.time < spawning.time)
		{
			return;
		}
		gentity_t* found[2] = { nullptr, nullptr };
		for (int i = 1; i < globals.num_entities; i++)
		{
			gentity_t* o = Ent(i);
			if (o && o->targetname && o->NPC)
			{
				if (!Q_stricmp(o->targetname, "filmduel_mace"))
				{
					found[0] = o;
				}
				else if (!Q_stricmp(o->targetname, "filmduel_sidious"))
				{
					found[1] = o;
				}
			}
		}
		if (spawning.step == 1)
		{
			gi.SendConsoleCommand(va("npc spawn %s filmduel_mace\n", spawning.type[0]));
			spawning.step = 2;
			spawning.time = level.time + 400;
			return;
		}
		if (spawning.step == 2)
		{
			if (!found[0])
			{
				gi.Printf(S_COLOR_YELLOW "Film duel: %s did not appear. Look at free floor, and turn cheats on (helpusobi 1)\n", spawning.type[0]);
				spawning.step = 0;
				return;
			}
			VectorCopy(found[0]->currentOrigin, spawning.at);
			vec3_t ang = { 0, g_entities[0].client->ps.viewangles[YAW], 0 }, right, to;
			AngleVectors(ang, nullptr, right, nullptr);
			spawning.yaw = ang[YAW];
			VectorMA(spawning.at, -56, right, to);
			trace_t tr;
			gi.trace(&tr, spawning.at, found[0]->mins, found[0]->maxs, to, found[0]->s.number, MASK_SOLID, G2_NOCOLLIDE, 0);
			G_SetOrigin(found[0], tr.endpos);
			VectorCopy(tr.endpos, found[0]->client->ps.origin);
			gi.linkentity(found[0]);
			gi.SendConsoleCommand(va("npc spawn %s filmduel_sidious\n", spawning.type[1]));
			spawning.step = 3;
			spawning.time = level.time + 500;
			return;
		}
		spawning.step = 0;
		if (!found[0] || !found[1])
		{
			gi.Printf(S_COLOR_YELLOW "Film duel: %s did not appear\n", spawning.type[1]);
			return;
		}
		for (gentity_t* o : found)
		{
			ChangeWeapon(o, WP_SABER);
			o->client->ps.weapon = WP_SABER;
			o->client->ps.weaponstate = WEAPON_READY;
			o->client->ps.SaberActivate();
		}
		if (!Start(found[0], found[1], 0, decks[DECK_FILM].frames, -1, true))
		{
			gi.Printf(S_COLOR_YELLOW "Film duel: these two cannot play it (they need the _humanoid skeleton and the film clips)\n");
		}
	}
}

bool MD_FilmDuel_Active(const gentity_t* ent)
{
	return DuelOf(ent) != nullptr;
}

gentity_t* MD_FilmDuel_Opponent(const gentity_t* ent)
{
	int part = 0;
	const Duel* d = DuelOf(ent, &part);
	return d ? Ent(d->ent[1 - part]) : nullptr;
}

bool MD_FilmDuel_UseStrikes()
{
	Cvars();
	return g_filmCombat->integer >= 1;
}

bool MD_FilmDuel_IsStrikeAnim(const int anim)
{
	return anim >= BOTH_S2_S1_T__MACE && anim <= BOTH_R2_BL_S1_PAL;
}

void MD_FilmDuel_Frame()
{
	Cvars();
	if (level.time < lastTime)
	{
		// another map or a loaded game
		for (Duel& d : duels)
		{
			d.on = false;
		}
		memset(cooldown, 0, sizeof cooldown);
		memset(wasAttacking, 0, sizeof wasAttacking);
		memset(clashCount, 0, sizeof clashCount);
		for (Mind& m : minds)
		{
			m = Mind();
		}
		memset(clashTime, 0, sizeof clashTime);
		seenFlash = g_saberFlashTime;
		spawning.step = 0;
	}
	lastTime = level.time;
	bool any = spawning.step != 0;
	for (const Duel& d : duels)
	{
		any = any || d.on;
	}
	if (!any && (g_filmCombat->integer < 1 || in_camera))
	{
		return;
	}
	if (!Load())
	{
		return;
	}
	SpawnStep();
	if (g_filmCombat->integer >= 1 && !in_camera)
	{
		LookForClash();
	}
	for (Duel& d : duels)
	{
		if (d.on)
		{
			Step(d);
			seenFlash = g_saberFlashTime;                                    // the clashes of the duels do not count
		}
	}
	if (g_filmCombat->integer >= 1 && !in_camera)
	{
		LookForExchanges();
	}
}

bool MD_FilmDuel_ClientThink(gentity_t* ent, usercmd_t* ucmd)
{
	int k = 0;
	Duel* d = DuelOf(ent, &k);
	if (!d)
	{
		return false;
	}
	if (ent->s.number == 0)
	{
		if (ucmd->buttons & BUTTON_ATTACK && !(d->buttons[k] & BUTTON_ATTACK))
		{
			d->attackTime[k] = level.time;
			d->key[k] = LineOf(*ucmd);
			d->push[k]++;
		}
		if (ucmd->buttons & BUTTON_BLOCK && !(d->buttons[k] & BUTTON_BLOCK))
		{
			d->blockTime[k] = level.time;
		}
		const int ms = Com_Clampi(0, 100, ucmd->serverTime - ent->client->ps.commandTime);
const bool back = ucmd->forwardmove < -40 && !(ucmd->buttons & BUTTON_ATTACK);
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
		}
		d->buttons[k] = ucmd->buttons;
	}
	ent->client->usercmd = *ucmd;
	ent->client->ps.commandTime = ucmd->serverTime;
	// where he looks belongs to the film as well: the mouse must not wind up meanwhile
	vec3_t ang;
	VectorCopy(ent->client->ps.viewangles, ang);
	SetClientViewAngle(ent, ang);
	return true;
}

void Svcmd_FilmDuel_f()
{
	Cvars();
	const char* what = gi.argc() > 1 ? gi.argv(1) : "";
	if (!Q_stricmp(what, "stop"))
	{
		for (Duel& d : duels)
		{
			Finish(d, -1);
		}
		return;
	}
	if (!Load())
	{
		return;
	}
	if (!Q_stricmp(what, "spawn"))
	{
		Q_strncpyz(spawning.type[0], gi.argc() > 2 ? gi.argv(2) : "md_windu_robed", sizeof spawning.type[0]);
		Q_strncpyz(spawning.type[1], gi.argc() > 3 ? gi.argv(3) : "md_palpatine", sizeof spawning.type[1]);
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
		return;
	}
	gentity_t* self = &g_entities[0];
	if (!Fit(self) || DuelOf(self))
	{
		gi.Printf("Film duel: stand on the ground with one lit saber\n");
		return;
	}
	gentity_t* o = Opponent(self, 400.0f);
	if (!o)
	{
		gi.Printf("Film duel: nobody with a lit saber in front of you. 'filmduel spawn' shows Mace against Sidious\n");
		return;
	}
	const bool iAmSidious = PartOf(self) == 1 || (PartOf(self) < 0 && PartOf(o) == 0);
	Start(iAmSidious ? o : self, iAmSidious ? self : o, 0, decks[DECK_FILM].frames, -1, true);
}
