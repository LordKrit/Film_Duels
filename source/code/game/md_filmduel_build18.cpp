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
extern void WP_SetSaber(gentity_t* ent, int saberNum, const char* saber_name);
extern void WP_RemoveSaber(gentity_t* ent, int saberNum);
extern void WP_SetSaberEntModelSkin(const gentity_t* ent, gentity_t* saberent);
extern qboolean WP_SaberStyleValidForSaber(const gentity_t* ent, int saberAnimLevel);
extern qboolean WP_UseFirstValidSaberStyle(const gentity_t* ent, int* saberAnimLevel);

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
	// the man with the staff strikes in front of him, and the other end stops the one behind him: which strike of the
	// second man (out of the guard) meets it there, and where he has to stand for it
	struct Twin { int touch, line; float x, y, yaw; };
	constexpr int LINES = 8;                         // one for every direction key
	// Kicks, fists, leaps and falls. Read off the duels of the films and the stunt tests at full speed
	enum { LK_KICK, LK_FISTS, LK_HAND, LK_SWEEP, LK_RAM, LK_STAFF, LK_HEAD,             // out of a blade lock
		HM_KICK, HM_HEEL, HM_FORCE, HM_LEAP, HM_LEAPCUT, HM_TURNL, HM_TURNR, HM_AIRL, HM_AIRR, HM_OPENL, HM_OPENR, HM_FLOOR,
		FX_CHARGE, FX_TURN, FX_PRESS, FX_WHEEL, FX_RIVALS, FX_CLOSE, FX_STAIRS, FX_CORE, FX_RAIL, MAX_HARD };      // whole exchanges, picture by picture out of the stunt tests and the film
	const char* const hardNames[MAX_HARD] = { "lock: the boot", "lock: fists", "lock: the open hand", "lock: under the blades, his leg away", "lock: the shoulder", "lock: the staff in his face", "lock: head and heel",
		"kick", "spinning kick", "Force, off his feet", "leap", "leap, it cuts", "turning strike, left", "turning strike, right", "turning leap, left", "turning leap, right", "guard beaten open, left", "guard beaten open, right", "on the floor",
		"exchange: Anakin charges", "exchange: Dooku turns him round", "exchange: Dooku presses, blades down", "exchange: the leaping turn", "exchange: high and low", "exchange: over their heads", "exchange: Maul and Obi-Wan", "exchange: Maul and Qui-Gon", "exchange: Qui-Gon at the edge" };
	enum { EV_BLOW, EV_TOUCH, EV_CUT, EV_FLOOR, EV_FORCE };
	struct HardEvent { int frame, type, part, line; };     // part: who does it. line: where a touch goes (exchanges only)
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
		std::vector<Twin> twins;
		std::vector<Move> hards;                        // the hard moves. line: which, from: when the man on the floor gets up, swap: who does it, touch: first blow
		std::vector<Move> stances;                      // after the duel each waits in the stance of his form. from: which part is Mace, touch..last: goes round
		std::vector<HardEvent> events;
		std::vector<Move> tumbles;                      // he catches himself with a flourish and the duel is over. from: which part is Mace
	};
	enum { DECK_FILM, DECK_STRIKES, MAX_DECKS };
	const char* const deckFiles[MAX_DECKS] = { "rots_office", "strikes" };
	FilmData decks[MAX_DECKS];

	// The form belongs to the skeleton: every form is the same set of strikes and parries on the same time line, with its own body.
	// So any form can fight any other one, and any model can use any form.
	enum { FORM_VII, FORM_MAKASHI, FORM_DJEMSO, FORM_SORESU, FORM_STAFF, FORM_BROKEN, FORM_VADER, MAX_FORMS };
	const char* const formNames[MAX_FORMS] = { "Juyo / Vaapad", "Makashi", "Djem So", "Soresu", "Juyo, double-bladed", "Juyo, broken staff", "Vader" };
	const char* const formAnims[MAX_FORMS][2] = { { "BOTH_STRIKES_ONE", "BOTH_STRIKES_TWO" }, { "BOTH_MAKASHI_ONE", "BOTH_MAKASHI_TWO" },
		{ "BOTH_DJEMSO_ONE", "BOTH_DJEMSO_TWO" }, { "BOTH_SORESU_ONE", "BOTH_SORESU_TWO" }, { "BOTH_MAULSTAFF_ONE", "BOTH_MAULSTAFF_TWO" },
		{ "BOTH_MAULBROKEN_ONE", "BOTH_MAULBROKEN_TWO" }, { "BOTH_VADER_ONE", "BOTH_VADER_TWO" } };
	int formAnim[MAX_FORMS][2] = {};
	int formNow[MAX_GENTITIES] = {};

	// who he is, for the way he thinks in a fight
	enum { ANYONE, MACE, SIDIOUS, DOOKU, ANAKIN, OBIWAN, QUIGON, MAUL, VADER, LUKE, MAX_PEOPLE };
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
		{ .60f, .06f, .34f, { .6f, .8f, 1.0f, 1.0f, .9f, 1.0f, 1.0f, .8f }, 1.07f, 0, .06f, 0, .10f, .45f, .06f },          // Maul: always on the move, hardly a pause, and he kicks
		{ .50f, .44f, .05f, { 1.0f, .95f, .8f, .45f, .4f, .45f, .8f, .9f }, .88f, .20f, -.14f, .06f, -.06f, .8f, -.05f },     // Vader: he stands, he waits, and every blow is heavy. No ducking, no kicks: the Force
		{ .52f, .24f, .18f, { 1.0f, .95f, .8f, .5f, .45f, .5f, .8f, .95f }, 1.03f, .06f, .04f, -.02f, .03f, .2f, .03f } };   // Luke: both hands, quick and open, and he lets himself be drawn

	struct Duel
	{
		bool on = false;
		bool wholeFilm = false;
		int ent[2] = { -1, -1 };             // [0] plays Mace's part, [1] Sidious' part
		int startFrame = 0, startTime = 0, goTime = 0, lastFrame = 0, endFrame = 0;     // goTime: when this move began. startTime moves when its speed changes
		int exchangeTime = 0;             // not before this another whole exchange out of the films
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
		enum { SWING, OUT, LAND, DODGE, BREAK, LOCK, CIRCLE, EXIT, KNEE, SHOVE, GUARD, HARD, STANCE } phase = SWING;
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
		int biteUntil = 0;                   // blade on blade, boot on body: the clip almost stands for a few hundredths, so that it is felt
		float biteRate = 1.0f;
		bool bitten = false;
		int pace = 0;                        // 0 not yet, 1 he gathers himself, 2 it flies
		int hold = 0, holdUntil = 0;         // he keeps the blade behind him for so many milliseconds before he lets go
		int tired[2] = { 0, 0 };             // evasions in a row
		// two against one. hub is the man who stands alone, third the one who waits for his opening
		int hub = -1, third = -1;
		const Move* wait = nullptr;          // what the third man plays meanwhile, as if he were in a duel of his own with the hub
		int waitPart = 0, waitStart = 0, waitFirst = 0, waitBlend = 200;
		float waitRate = 1.0f, waitYaw = 0, waitRing = 1.0f;
		vec3_t waitFrom = { 0, 0, 0 };
		float waitFromYaw = 0;
		const Move* twin = nullptr;          // he strikes together with his friend, into the other end of the staff
		int twinStart = 0;
		float twinFrame = 0, twinRate = 1.0f, twinYaw = 0;
		vec3_t twinStage = { 0, 0, 0 };
		bool twinHit = false;
		int twinBlend = 260;
		float twinTurn = 1000;
		const Move* twinWith = nullptr;
		int twinTime = 0;                    // not every time
		int turns = 0;                       // touches since the hub last changed his man
		int thirdAsk = 0;                    // the player waits and has pressed attack
		int thirdAway = 0;
		int lookTime = 0;
		float fromYaw[2] = { 0, 0 }, turnBy[2] = { 0, 0 };
		int turnTime = 0;                    // how long he takes to turn to the other man
		bool cut = false;                    // on the floor: he does not get his blade up in time
		bool boot = false;                   // the man in the middle gets the second one out of the way
		int bootTime = 0, hardTime = 0;
		Move rest = {};                      // what is left of his fall for the man who lies on the floor while the others go on
		int stanceUntil = 0;
	};
	Duel duels[MAX_DUELS];
	int cooldown[MAX_GENTITIES];
	bool wasAttacking[MAX_GENTITIES];
	int nextPhrase = 0;
	int lastTime = 0;

	// three at most: the first one stands alone, the other two go for him
	struct Spawning { int step = 0; int time = 0; int count = 0; bool film = false; char type[3][64] = {}; vec3_t at = {}; float yaw = 0; } spawning;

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
	cvar_t* g_filmForm = nullptr;
	cvar_t* g_filmTwo = nullptr;
	cvar_t* g_filmStaffBreak = nullptr;
	cvar_t* g_filmAggression = nullptr;
	cvar_t* g_filmFalls = nullptr;
	cvar_t* g_filmWeight = nullptr;
	cvar_t* g_filmExchange = nullptr;
	int clashCount[MAX_GENTITIES];
	int clashTime[MAX_GENTITIES];
	int saidTime[MAX_GENTITIES] = {};                                            // told the player why he cannot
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
		g_filmForm = gi.cvar("g_filmForm", "0", CVAR_ARCHIVE);        // your form: 0 by character and saber, 1 Juyo, 2 Makashi, 3 Djem So, 4 Soresu, 5 broken staff, 6 Vader
		g_filmTwo = gi.cvar("g_filmTwo", "1", CVAR_ARCHIVE);          // two against one: a second man may join
		g_filmAggression = gi.cvar("g_filmAggression", "1", CVAR_ARCHIVE); // 0 patient, 1 as in the films, 2 without mercy
		g_filmWeight = gi.cvar("g_filmWeight", "1", CVAR_ARCHIVE);     // how much the blades stick at a touch and the swing gathers itself: 0 off, 2 a lot
		g_filmExchange = gi.cvar("g_filmExchange", "1", CVAR_ARCHIVE);     // whole exchanges out of the film and the stunt tests: 0 never, 1 now and then, 2 often
		g_filmFalls = gi.cvar("g_filmFalls", "1", CVAR_ARCHIVE);     // 1 kicks, fists and the Force can put a man on the floor
		g_filmStaffBreak = gi.cvar("g_filmStaffBreak", "1", CVAR_ARCHIVE); // 1 a staff can be cut in two when the guard behind it breaks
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
			else if (int l = 0; sscanf(line.c_str(), "event %d %d %d %d", &f, &a, &b, &l) >= 3)
			{
				film.events.push_back({ f, a, b ? 1 : 0, Com_Clampi(0, LINES - 1, l) });
			}
			else if (Move h = {}; sscanf(line.c_str(), "hard %d %d %d %d %d %d %d", &h.line, &h.from, &h.swap, &h.part, &h.first, &h.touch, &h.last) == 7)
			{
				if (h.line >= 0 && h.line < MAX_HARD && h.part >= 0 && h.part < 2 && h.first <= h.touch && h.touch <= h.last)
				{
					film.hards.push_back(h);
				}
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
					if (!Q_stricmp(n[0], "stance"))
					{
						film.stances.push_back(m);
					}
					for (const auto& kind : kinds)
					{
						if (!Q_stricmp(n[0], kind.name))
						{
							kind.list->push_back(m);
						}
					}
				}
			}
			else if (Twin t = {}; sscanf(line.c_str(), "twin %d %d %f %f %f", &t.touch, &t.line, &t.x, &t.y, &t.yaw) == 5)
			{
				if (t.line >= 0 && t.line < LINES)
				{
					film.twins.push_back(t);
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
			for (int k = 0; k < MAX_FORMS; k++)
			{
				formAnim[k][0] = AnimId(formAnims[k][0]);
				formAnim[k][1] = AnimId(formAnims[k][1]);
			}
			for (int k = 0; k < MAX_HARD && d.ok; k++)
			{
				d.ok = Pick(d.hards, k, -1) != nullptr;
			}
			d.ok = d.ok && !d.stances.empty();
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
			if (d.on && d.third == ent->s.number)
			{
				if (part)
				{
					*part = 2;                                                 // he waits for his opening
				}
				return &d;
			}
		}
		return nullptr;
	}

	// who is he? By his model, and by the name of the NPC. -1 on the skeletons that do not carry the forms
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
			{ "emperor", SIDIOUS }, { "dooku", DOOKU }, { "tyranus", DOOKU }, { "anakin", ANAKIN }, { "md_ani", ANAKIN }, { "vader", VADER }, { "luke", LUKE }, { "obiwan", OBIWAN },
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
		return !ps.dualSabers && ps.saber[0].numBlades == 2 && ps.saber[0].blade[0].active && ps.saber[0].blade[1].active;
	}

	// how many frames a skeleton file holds. animation.cfg only says how many there should be: the face skeleton
	// (pal_f9) lives in the same folder as _humanoid and shares its animation.cfg, but it is a file of its own
	int FramesIn(const char* gla)
	{
		struct Known { char name[MAX_QPATH]; int frames; };
		static std::vector<Known> known;
		for (const Known& k : known)
		{
			if (!Q_stricmp(k.name, gla))
			{
				return k.frames;
			}
		}
		Known k = {};
		Q_strncpyz(k.name, gla, sizeof k.name);
		fileHandle_t f = 0;
		int head[20] = {};                                                       // ident, version, name[64], scale, number of frames
		static_assert(sizeof head == 80, "the head of a .gla");
		if (gi.FS_FOpenFile(va("%s.gla", gla), &f, FS_READ) > static_cast<int>(sizeof head) && f)
		{
			if (gi.FS_Read(head, sizeof head, f) == static_cast<int>(sizeof head))
			{
				k.frames = head[19];
			}
		}
		if (f)
		{
			gi.FS_FCloseFile(f);
		}
		known.push_back(k);
		return k.frames;
	}

	const char* SkeletonOf(const gentity_t* ent)
	{
		const char* gla = ent->ghoul2.size() && ent->playerModel >= 0 && ent->playerModel < ent->ghoul2.size()
			? gi.G2API_GetGLAName(&const_cast<gentity_t*>(ent)->ghoul2[ent->playerModel]) : nullptr;
		return gla ? gla : "";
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
			// a few models bring a skeleton file of their own: the forms must be in that file too, not only in the list
			const char* gla = SkeletonOf(ent);
			if (gla[0] && !strstr(gla, "_humanoid/_humanoid"))
			{
				for (const int a : formAnim[form])
				{
					const animation_t& clip = level.knownAnimFileSets[set].animations[a];
					if (clip.firstFrame + clip.numFrames > FramesIn(gla))
					{
						return false;
					}
				}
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
			static constexpr int choice[6] = { FORM_VII, FORM_MAKASHI, FORM_DJEMSO, FORM_SORESU, FORM_BROKEN, FORM_VADER };
			form = choice[Com_Clampi(1, 6, g_filmForm->integer) - 1];
		}
		else if (ps.saber[0].type == SABER_SINGLE_MAUL || ps.saber[0].numBlades == 2)   // half a staff, or a staff with one blade lit
		{
			form = FORM_BROKEN;
		}
		else
		{
			static constexpr int by[MAX_PEOPLE] = { -1, FORM_VII, FORM_VII, FORM_MAKASHI, FORM_DJEMSO, FORM_SORESU, FORM_SORESU, FORM_BROKEN, FORM_VADER, FORM_DJEMSO };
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
		if (form == FORM_VADER && !HasForm(ent, form))
		{
			form = FORM_DJEMSO;                                                    // a skeleton without his own moves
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
		if (ps.weapon != WP_SABER || !ent->client->ps.SaberActive() || ps.dualSabers || ps.saber[0].numBlades < 1 || ps.saber[0].numBlades > 2
			|| ps.saberInFlight || ps.groundEntityNum == ENTITYNUM_NONE || ps.saberLockTime > level.time
			|| ps.m_iVehicleNum || ent->s.m_iVehicleNum)
		{
			return false;
		}
		if (PM_InKnockDown(&ps) || PM_InRoll(&ps))
		{
			return false;
		}
		LearnForm(ent);
		if (Staff(ent))
		{
			return Strikes() && formNow[ent->s.number] == FORM_STAFF;
		}
		if (Strikes() && (!Clip(ent, 0, DECK_STRIKES) || !Clip(ent, 1, DECK_STRIKES)))
		{
			return false;
		}
		return Strikes() || Clip(ent, 0) && Clip(ent, 1);                         // the filmed duel itself is only needed for its own mode
	}

	// why he cannot: nullptr if he can, or if it is only for the moment (in the air, on the floor, blade off)
	const char* WhyNever(const gentity_t* ent)
	{
		if (!ent || !ent->client || !ent->inuse || ent->health <= 0 || ent->client->ps.weapon != WP_SABER || !ent->client->ps.SaberActive() || Fit(ent))
		{
			return nullptr;
		}
		const playerState_t& ps = ent->client->ps;
		if (ps.dualSabers)
		{
			return "two sabers, there are no moves for that yet";
		}
		if (ps.saber[0].numBlades < 1 || ps.saber[0].numBlades > 2)
		{
			return "his saber has more than two blades";
		}
		if (Staff(ent) && !HasForm(ent, FORM_STAFF))
		{
			return "his skeleton file has no moves for the staff. Is zzz_zz_zz_zz_zz_film_duels_face.pk3 in the MD folder?";
		}
		if (!Clip(ent, 0, DECK_STRIKES) || !Clip(ent, 1, DECK_STRIKES) || !Strikes() && (!Clip(ent, 0) || !Clip(ent, 1)))
		{
			return "his skeleton has no film duel moves";
		}
		return nullptr;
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
		ps.torsoAnim = ps.legsAnim = AnimOf(ent, part, deck);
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

	// the third man is on his own again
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
		d.wait = d.twin = nullptr;
	}

	// the other one is dead: his own flourish, and then he stands in the stance of his form until something happens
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
		LetGo(d);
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

	// lay the floor plan of the clip over the two where they stand now
	void Stage(Duel& d, const float frame)
	{
		const gentity_t* one = Ent(d.ent[0]);
		const gentity_t* two = Ent(d.ent[1]);
		VectorCopy(one->currentOrigin, d.from[0]);
		VectorCopy(two->currentOrigin, d.from[1]);
		d.fromYaw[0] = one->client->ps.viewangles[YAW];
		d.fromYaw[1] = two->client->ps.viewangles[YAW];
		d.turnTime = 0;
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
		d->startTime = d->goTime = level.time;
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
		float works[64] = {};                 // what his combinations brought him so far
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
		const float s = Skill(man);
		const Style& style = styles[personNow[man->s.number]];
		float w[5] = { style.press, style.patient, style.trick, 0.0f, 0.0f };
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

	// how hard they go at each other
	float Fury()
	{
		return Com_Clamp(0.0f, 2.0f, g_filmAggression->value);
	}

	int Burst(const Duel& d, const gentity_t* man)
	{
		const int more = static_cast<int>(3 * d.heat + 2.0f * Fury());
		if (man->s.number == 0)
		{
			return Q_irand(6, 12) + more;
		}
		static constexpr int lo[5] = { 7, 3, 4, 2, 9 }, hi[5] = { 12, 6, 8, 4, 14 };
		const int m = minds[man->s.number].mood;
		return Q_irand(lo[m], hi[m]) + more;
	}

	// short combinations, each man has his own. The way one strike ends is the wind-up of the next
	struct Combo { int who, n, line[4]; };
	constexpr Combo combos[] = {
		{ MACE, 3, { 1, 7, 0 } }, { MACE, 4, { 7, 1, 6, 0 } }, { MACE, 3, { 2, 7, 1 } }, { MACE, 4, { 0, 3, 7, 0 } },            // from above, again and again, the last one straight down
		{ SIDIOUS, 3, { 6, 2, 5 } }, { SIDIOUS, 4, { 2, 5, 1, 6 } }, { SIDIOUS, 3, { 3, 7, 2 } }, { SIDIOUS, 4, { 5, 2, 6, 3 } },  // low and high in turn, round the guard
		{ DOOKU, 3, { 2, 6, 0 } }, { DOOKU, 4, { 6, 3, 1, 6 } }, { DOOKU, 3, { 7, 2, 5 } }, { DOOKU, 3, { 1, 6, 4 } },             // from side to side out of the wrist, then through the middle
		{ ANAKIN, 3, { 1, 7, 0 } }, { ANAKIN, 4, { 7, 1, 7, 0 } }, { ANAKIN, 4, { 0, 6, 1, 0 } }, { ANAKIN, 3, { 2, 1, 0 } },      // right, left, and down on him
		{ OBIWAN, 3, { 1, 6, 2 } }, { OBIWAN, 3, { 6, 1, 0 } }, { OBIWAN, 3, { 2, 7, 3 } }, { OBIWAN, 3, { 7, 3, 0 } },
		{ QUIGON, 3, { 0, 6, 1 } }, { QUIGON, 3, { 2, 6, 0 } }, { QUIGON, 4, { 1, 6, 2, 0 } }, { QUIGON, 3, { 7, 2, 0 } },
		// read off the duels at full speed: Anakin's charge at Dooku and Dooku's answer, Qui-Gon round the melting pit, Maul between the two of them
		{ ANAKIN, 4, { 0, 4, 7, 0 } }, { ANAKIN, 4, { 0, 3, 1, 5 } }, { DOOKU, 4, { 7, 4, 0, 5 } }, { DOOKU, 4, { 5, 1, 4, 7 } }, { QUIGON, 4, { 0, 7, 4, 1 } }, { QUIGON, 4, { 1, 5, 0, 4 } },
		{ OBIWAN, 4, { 5, 1, 4, 0 } }, { MAUL, 4, { 1, 5, 7, 3 } }, { MAUL, 4, { 4, 0, 5, 1 } },
		{ MAUL, 4, { 2, 6, 3, 7 } }, { MAUL, 4, { 6, 2, 5, 1 } }, { MAUL, 4, { 3, 5, 1, 6 } }, { MAUL, 3, { 5, 3, 0 } },           // one end after the other, high and low
		// Empire, Kenobi and SC 38: over the shoulder, across, and then the hammer from above
		{ VADER, 3, { 1, 7, 0 } }, { VADER, 3, { 2, 1, 0 } }, { VADER, 3, { 6, 0, 1 } }, { VADER, 4, { 1, 6, 1, 0 } },
		{ LUKE, 3, { 1, 7, 0 } }, { LUKE, 3, { 0, 6, 2 } }, { LUKE, 4, { 2, 7, 1, 0 } }, { LUKE, 4, { 0, 7, 0, 1 } } };
	constexpr int COMBOS = sizeof combos / sizeof combos[0];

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
		const int who = personNow[man->s.number] ? personNow[man->s.number] : Q_irand(1, MAX_PEOPLE - 1);
		float best = -9.0f;
		for (int i = 0; i < COMBOS; i++)
		{
			const float v = m.works[i] + Q_flrand(0.0f, 1.0f);
			if (combos[i].who == who && combos[i].line[0] != from && v > best)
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
		const float heavy = 0.05f + 0.26f * way + (last ? 0.34f : 0.0f) + ByMood(man, 0.12f, 0.0f, -0.05f, -0.05f, 0.22f) + 0.15f * m.holds - 0.12f * m.evades + styles[personNow[man->s.number]].heavy;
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
		const Mind* m = man->s.number != 0 && foe ? &MindOf(man, foe) : nullptr;
		const float s = m ? Skill(man) : 0.0f;
		float w[LINES], sum = 0;
		for (int i = 0; i < LINES; i++)
		{
			w[i] = styles[personNow[man->s.number]].taste[i];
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

	// he does not snap round: the further he has to turn, the longer it takes
	void Turn(Duel& d)
	{
		float most = 0;
		for (int k = 0; k < 2; k++)
		{
			const float to = PathAt(k, FilmFrame(d), d.deck).yaw + d.stageYaw;
			d.turnBy[k] = AngleNormalize180(d.fromYaw[k] - to);
			most = Q_max(most, fabsf(d.turnBy[k]));
		}
		d.turnTime = most > 12.0f ? static_cast<int>(130 + 1.7f * most) : 0;
	}

	// both at once: the one in front parries, the one behind strikes into the other end of the staff
	void TryTwin(Duel& d)
	{
		gentity_t* t = Ent(d.third);
		const gentity_t* hub = Ent(d.hub);
		if (!t || !hub || !d.wait || t->health <= 0 || formNow[d.hub] != FORM_STAFF || level.time < d.twinTime)
		{
			return;
		}
		const bool asks = t->s.number == 0 && d.thirdAsk && level.time - d.thirdAsk < 900;
		if (!asks && (t->s.number == 0 || !Roll(0.75f)))
		{
			return;
		}
		const float left = (d.move->touch - d.startFrame) / (FILM_FPS * d.rate) - (level.time - d.startTime) * 0.001f;
		if (left < 0.22f || left > 0.75f)
		{
			return;
		}
		const FilmData& film = decks[DECK_STRIKES];
		for (const Twin& w : film.twins)
		{
			if (w.touch != d.move->touch)
			{
				continue;
			}
			const Move* m = FindStrike(-1, w.line, 0);
			if (!m)
			{
				return;
			}
			vec3_t stage, at;
			OnStage(d, w.x, w.y, stage);
			const float yaw = d.stageYaw + w.yaw, r = DEG2RAD(yaw), c = cosf(r), s = sinf(r);
			const FilmPoint p = PathAt(m->part, static_cast<float>(m->touch), DECK_STRIKES);
			at[0] = stage[0] + (p.x * c - p.y * s) * d.scale;
			at[1] = stage[1] + (p.x * s + p.y * c) * d.scale;
			at[2] = t->currentOrigin[2];
			if (Distance(at, t->currentOrigin) > 78.0f)
			{
				return;                                                        // he does not get there in time
			}
			const float from = Q_max(static_cast<float>(m->first), m->touch - left * FILM_FPS * 1.12f);
			d.twin = m;
			d.twinWith = d.move;
			d.twinHit = false;
			d.twinStart = level.time;
			d.twinFrame = from;
			d.twinRate = (m->touch - from) / (left * FILM_FPS);
			d.twinYaw = yaw;
			d.twinTurn = 1000;
			VectorCopy(stage, d.twinStage);
			d.waitPart = m->part;
			VectorCopy(t->currentOrigin, d.waitFrom);
			d.waitFromYaw = t->client->ps.viewangles[YAW];
			d.thirdAsk = 0;
			d.twinTime = level.time + Q_irand(900, 2600);
			d.twinBlend = Q_max(260, static_cast<int>(left * 850.0f));
			PlayClip(t, d.waitPart, from, 150, DECK_STRIKES, d.twinRate);
			G_SoundOnEnt(t, CHAN_WEAPON, va("sound/weapons/saber/saberhup%d.wav", Q_irand(1, 9)));
			if (g_filmDebug->integer)
			{
				gi.Printf("film duel: both at once\n");
			}
			return;
		}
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
		for (const int n : d.ent)
		{
			if (const gentity_t* man = Ent(n))
			{
				LearnForm(man);                                                // his staff may have been cut meanwhile
			}
		}
		d.move = &m;
		d.phase = static_cast<decltype(d.phase)>(phase);
		d.starter = m.part;
		d.settled = d.perfect = d.feinted = d.feintRolled = d.bitten = false;
		d.biteUntil = d.pace = 0;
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
		d.startTime = d.goTime = level.time;
		d.lastFrame = static_cast<int>(frame);
		d.endFrame = m.last;
		d.blend = blend;
		Stage(d, frame);
		// startFrame is a whole frame: put the rest into the start time
		d.startFrame = static_cast<int>(frame);
		const int rest = static_cast<int>((frame - d.startFrame) * 1000.0f / (FILM_FPS * d.rate));
		d.startTime -= rest;
		Turn(d);
		if (phase == Duel::SWING && d.third >= 0 && !d.twin && d.ent[m.part] == d.hub)
		{
			TryTwin(d);
		}
		for (int k = 0; k < 2; k++)
		{
			PlayClip(Ent(d.ent[k]), k, frame, blend, d.deck, d.rate);
		}
	}

	// the same clip goes on from here at another speed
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
	{
		// it heats up, and no two are alike
		const float own = styles[personNow[Com_Clampi(0, MAX_GENTITIES - 1, d.ent[d.starter])]].tempo;
		return own * (0.96f + 0.03f * Fury() + 0.40f * d.heat) * Q_flrand(0.95f, 1.07f);
	}

	// ---------------------------------------------------------------- the hard moves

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
		d.hardTime = level.time + Q_irand(1200, 3200);
		if (id >= FX_CHARGE)
		{
			d.exchangeTime = level.time + Q_irand(8000, 15000);
		}
		d.cut = false;
		d.attackTime[who] = 0;
		d.twinWith = nullptr;
		if (g_filmDebug->integer)
		{
			gi.Printf("film duel: %s\n", hardNames[id]);
		}
		Go(d, *m, Duel::HARD, striker, static_cast<float>(m->first), blend, rate);
		d.counter = d.free = false;
		d.power = 2;
		d.hold = d.holdUntil = 0;
		return true;
	}

	// how he gets out of a blade lock
	int Breakout(const gentity_t* man, const gentity_t* foe)
	{
		if (personNow[foe->s.number] == VADER)
		{
			return LK_RAM;                                                     // nobody sweeps him off his feet: the shoulder moves him a step, and he stands
		}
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
		case LUKE: return Roll(0.55f) ? LK_RAM : LK_KICK;
		case VADER: return Roll(0.65f) ? LK_HAND : LK_RAM;                    // his free hand, or his shoulder
		default: break;
		}
		switch (form)
		{
		case FORM_MAKASHI: return Roll(0.6f) ? LK_HAND : LK_KICK;
		case FORM_DJEMSO: return Roll(0.6f) ? LK_FISTS : LK_RAM;
		case FORM_SORESU: return Roll(0.5f) ? LK_SWEEP : LK_RAM;
		case FORM_BROKEN: return Roll(0.6f) ? LK_HEAD : LK_KICK;
		case FORM_VADER: return Roll(0.65f) ? LK_HAND : LK_RAM;
		default: return Q_irand(0, 1) ? LK_RAM : LK_KICK;
		}
	}

	// which exchange fits these two: the staff has its own, and nobody else can play them
	int AnyExchange(const gentity_t* man, const gentity_t* foe)
	{
		if (g_filmExchange->value <= 0)
		{
			return -1;
		}
		const int a = formNow[man->s.number], b = formNow[foe->s.number], who = personNow[man->s.number], other = personNow[foe->s.number];
		if (who == VADER || other == VADER)
		{
			return -1;                                                         // those exchanges belong to people who jump and spin
		}
		float w[MAX_HARD - FX_CHARGE] = {};
		if (a == FORM_STAFF && b != FORM_STAFF)
		{
			w[FX_STAIRS - FX_CHARGE] = other == OBIWAN ? 4.0f : 2.0f;
			w[FX_CORE - FX_CHARGE] = other == QUIGON ? 4.0f : 2.0f;
			w[FX_RAIL - FX_CHARGE] = other == QUIGON ? 4.0f : 2.0f;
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
	int HardAttack(const Duel& d, const gentity_t* man)
	{
		static constexpr float likes[MAX_PEOPLE][7] = { { 2, 2, 1, 3, 1, 1, 0 }, { 2, 1, 0, 4, 1, 0, 1 }, { 3, 3, 3, 2, 0, 1, 3 }, { 0, 3, 0, 3, 1, 3, 2 },
			{ 4, 2, 2, 5, 2, 1, 0 }, { 3, 3, 3, 2, 2, 1, 0 }, { 1, 3, 0, 3, 1, 0, 1 }, { 2, 5, 6, 3, 3, 4, 1 }, { 0, 0, 0, 5, 0, 0, 4 }, { 3, 1, 1, 4, 2, 0, 1 } };   // leap, turn, turn in the air, beat the guard open, kick, heel, Force
		// a whole exchange has its own clock: it lasts for seconds, and then there is a while without one
		if (d.third < 0 && level.time > d.exchangeTime && level.time > d.shoveTime - 2500 && Roll(0.30f * g_filmExchange->value))
		{
			if (const int id = AnyExchange(man, Ent(d.ent[d.ent[0] == man->s.number ? 1 : 0])); id >= 0)
			{
				return id;
			}
		}
		if (level.time < d.hardTime || !Roll(ByMood(man, 0.50f, 0.20f, 0.48f, 0.03f, 0.62f) * (0.4f + 0.6f * Fury())))
		{
			return -1;
		}
		const float* w = likes[personNow[man->s.number]];
		const bool stands = personNow[d.ent[d.ent[0] == man->s.number ? 1 : 0]] == VADER;          // no kick and no push puts him on his back
		float sum = 0;
		for (int i = 0; i < 7; i++)
		{
			sum += i >= 4 && (stands || !g_filmFalls->integer) || i == 6 && man->client->ps.forcePower < 40 ? 0.0f : w[i];
		}
		float x = Q_flrand(0.0f, sum);
		for (int i = 0; i < 7; i++)
		{
			x -= i >= 4 && (stands || !g_filmFalls->integer) || i == 6 && man->client->ps.forcePower < 40 ? 0.0f : w[i];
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
		if (formNow[d.ent[k]] == FORM_VADER && ((level.time - d.leap < 380 && d.leap) || (level.time - d.duck < 380 && d.duck)))
		{
			return side < 0 ? Q_irand(HM_OPENL, HM_OPENR) : side ? HM_OPENR : HM_OPENL;    // he does not leap or spin: he beats the guard open
		}
		if (level.time - d.leap < 380 && d.leap)
		{
			return side < 0 ? HM_LEAP : side ? HM_AIRR : HM_AIRL;
		}
		if (level.time - d.duck < 380 && d.duck)
		{
			return side < 0 ? Q_irand(HM_TURNL, HM_TURNR) : side ? HM_TURNR : HM_TURNL;
		}
		if (d.buttons[k] & BUTTON_BLOCK && level.time > d.hardTime)
		{
			if (cmd.forwardmove > 40 && d.third < 0)
			{
				if (const int id = AnyExchange(Ent(d.ent[k]), Ent(d.ent[1 - k])); id >= 0)
				{
					return id;
				}
			}
			return side < 0 ? Q_irand(HM_OPENL, HM_OPENR) : side ? HM_OPENR : HM_OPENL;
		}
		return -1;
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
		float perfect = 0.05f + 0.17f * s + (0.20f + 0.48f * s) * knew + ByMood(e, 0.0f, 0.13f, 0.03f, -0.03f, 0.0f) - 0.10f * d.heat * (1.0f - s) + styles[personNow[e->s.number]].parry
			+ (d.power == 2 ? 0.06f + 0.06f * s : d.power == 0 ? -0.04f : 0.0f);   // a heavy one is seen from afar, a light one hardly
		if (d.tired[def] > 1)
		{
			chance -= 0.05f * d.tired[def];                                // always on the run: his feet are not where they should be
		}
		if (d.third >= 0 && d.ent[def] == d.hub)
		{
			// alone against two he is at his best, or it would be over at once
			chance += 0.05f + 0.05f * s;
			perfect += 0.05f + 0.06f * s;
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
	bool CutStaff(gentity_t* man, bool heavy);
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
		if (who && CutStaff(man, d.power == 2) && g_filmDebug->integer)
		{
			gi.Printf("film duel: the staff is cut\n");
		}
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

	// ---------------------------------------------------------------- two against one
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

	// is it time for the other one? from: the line of the last touch, -1 out of the guard
	bool Changes(Duel& d, gentity_t* e[2], const int from, const int att, const bool must)
	{
		gentity_t* t = Ent(d.third);
		if (!t || !d.wait || d.twin || t->health <= 0)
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
			const float chance = player ? 0.05f : (watched ? 0.18f : 0.28f) + 0.14f * Q_min(d.turns, 4) + (gap > 70.0f ? 0.10f : -0.10f);
			if (d.turns < 1 || !Roll(chance))
			{
				return false;
			}
		}
		Relay(d);
		e[1 - h] = t;
		MindOf(hub, t);
		MindOf(t, hub);
		if (from < 0 && t->s.number != 0 && Roll(0.5f))
		{
			// he comes in with all he has
			if (const int id = HardAttack(d, t); id >= 0 && id != HM_FORCE && Hard(d, id, 1 - h, 1 - h, 180))
			{
				d.grace = hub->s.number == 0;
				return true;
			}
		}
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
		d.power = 1;
		d.hold = d.holdUntil = 0;
		d.counter = false;
		if (g_filmDebug->integer)
		{
			gi.Printf("film duel: the other one now (%.0f degrees round)\n", gap);
		}
		return true;
	}

	// the man in the middle turns to the one who waits and kicks him off his feet, and is back with the first one before he is up again (Maul against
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
		const bool vader = personNow[d.hub] == VADER;
		if (personNow[t->s.number] == VADER || vader && hub->client->ps.forcePower < 40)
		{
			return false;
		}
		d.bootTime = level.time + Q_irand(7000, 13000);
		Relay(d);
		const int h = d.ent[0] == d.hub ? 0 : 1;
		e[1 - h] = t;
		d.boot = true;
		const int id = vader || personNow[d.hub] == DOOKU && hub->client->ps.forcePower >= 40 && Roll(0.4f) ? HM_FORCE : Roll(0.5f) ? HM_HEEL : HM_KICK;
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
	bool Walk(gentity_t* t, vec3_t to, const float yaw)
	{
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
			return false;
		}
		to[2] = tr.startsolid ? t->currentOrigin[2] : tr.endpos[2];
		Place(t, to, yaw);
		return true;
	}

	void StepSolo(Solo& x)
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
		if (!foe)
		{
			LetGo(d);
			return;
		}
		const float mine = YawTo(hub, t);
		const float gap = AngleNormalize180(mine - YawTo(hub, foe));
		if (d.twin)
		{
			float f = d.twinFrame + (level.time - d.twinStart) * 0.001f * FILM_FPS * d.twinRate;
			if (!d.twinHit && f >= d.twin->touch)
			{
				d.twinHit = true;
				if (d.move == d.twinWith || d.phase == Duel::GUARD || d.phase == Duel::OUT || d.phase == Duel::SWING)
				{
					FilmContact k = {};
					for (const FilmContact& x : film.contacts)
					{
						if (x.frame == d.twin->touch)
						{
							k = x;
						}
					}
					const float r = DEG2RAD(d.twinYaw), c = cosf(r), s = sinf(r);
					vec3_t p = { d.twinStage[0] + (k.pos[0] * c - k.pos[1] * s) * d.scale, d.twinStage[1] + (k.pos[0] * s + k.pos[1] * c) * d.scale,
						t->currentOrigin[2] + k.pos[2] * d.scale };
					const int mode = g_SerenityJediEngineMode ? g_SerenityJediEngineMode->integer : 0;
					G_PlayEffect(mode == 2 ? "saber/saber_block_AMD" : mode ? "saber/saber_block_MD" : "saber/saber_block", p);
					G_Sound(t, G_SoundIndex(va("sound/weapons/saber/saberblock%d.mp3", Q_irand(1, 9))));
					WP_BlockPointsDrain(hub, 3);
				}
				// back into the guard from where he is
				if (const Move* o = FindOut(film.outs, d.twin->line))
				{
					const FilmPoint p = PathAt(o->part, static_cast<float>(o->first), DECK_STRIKES);
					d.twin = o;
					d.twinStart = level.time;
					d.twinFrame = f = static_cast<float>(o->first);
					d.twinRate = 1.1f;
					d.twinBlend = 200;
					d.twinTurn = 1000;
					d.twinYaw = t->client->ps.viewangles[YAW] - p.yaw;
					const float r = DEG2RAD(d.twinYaw), c = cosf(r), s = sinf(r);
					d.twinStage[0] = t->currentOrigin[0] - (p.x * c - p.y * s) * d.scale;
					d.twinStage[1] = t->currentOrigin[1] - (p.x * s + p.y * c) * d.scale;
					d.waitPart = o->part;
					VectorCopy(t->currentOrigin, d.waitFrom);
					d.waitFromYaw = t->client->ps.viewangles[YAW];
					PlayClip(t, d.waitPart, f, 50, DECK_STRIKES, d.twinRate);
				}
			}
			if (f >= d.twin->last - 1)
			{
				d.twin = nullptr;
				d.wait = nullptr;
			}
			else
			{
				const FilmPoint p = PathAt(d.waitPart, f, DECK_STRIKES);
				const float r = DEG2RAD(d.twinYaw), c = cosf(r), s = sinf(r), in = Com_Clamp(0.0f, 1.0f, (level.time - d.twinStart) / static_cast<float>(d.twinBlend)), ease = in * in * (3.0f - 2.0f * in);
				vec3_t to = { d.twinStage[0] + (p.x * c - p.y * s) * d.scale, d.twinStage[1] + (p.x * s + p.y * c) * d.scale, t->currentOrigin[2] };
				for (int i = 0; i < 2; i++)
				{
					to[i] = d.waitFrom[i] + (to[i] - d.waitFrom[i]) * ease;
				}
				for (const int n : d.ent)                                      // round them, not through them
				{
					vec3_t apart;
					VectorSubtract(to, Ent(n)->currentOrigin, apart);
					apart[2] = 0;
					if (const float l = VectorNormalize(apart); l < 38.0f)
					{
						VectorMA(to, 38.0f - l, apart, to);
					}
				}
				if (const int anim = AnimOf(t, d.waitPart, DECK_STRIKES); t->client->ps.legsAnim != anim || t->client->ps.torsoAnim != anim)
				{
					PlayClip(t, d.waitPart, f, 100, DECK_STRIKES, d.twinRate);
				}
				t->client->ps.torsoAnimTimer = t->client->ps.legsAnimTimer = 1000;
				t->client->ps.saberMove = d.twinHit ? LS_READY : LS_A_R2L;
				if (d.twinTurn > 900.0f)
				{
					d.twinTurn = AngleNormalize180(d.waitFromYaw - p.yaw - d.twinYaw);
				}
				Walk(t, to, p.yaw + d.twinYaw + d.twinTurn * (1.0f - ease));
				return;
			}
		}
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
			else if (off < (formNow[d.hub] == FORM_STAFF ? 118.0f : 95.0f))
			{
				dir = side > 0 ? 1 : 0;
			}
			else if (off > (formNow[d.hub] == FORM_STAFF ? 178.0f : 155.0f))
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
		if (const int anim = AnimOf(t, d.waitPart, DECK_STRIKES); t->client->ps.legsAnim != anim || t->client->ps.torsoAnim != anim)
		{
			PlayClip(t, d.waitPart, frame, 100, DECK_STRIKES, d.waitRate);
		}
		t->client->ps.torsoAnimTimer = t->client->ps.legsAnimTimer = 1000;
		t->client->ps.saberMove = LS_READY;
		if (!Walk(t, to, yaw))
		{
			LetGo(d);                                                          // the edge of a floor
			return;
		}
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
					gi.Printf("film duel: two against one\n");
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

	// a whole exchange, as it was fought in front of the camera. He leads it (m.swap); every touch can be the last one
	template<class Fresh, class Breathe>
	int Exchange(Duel& d, gentity_t* e[2], const int before, const int now, const Fresh& fresh, const Breathe& breathe)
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
		return now >= m.last - 1 ? breathe() : GOES_ON;
	}

	// a kick, a fist, a leap: what happens on the way
	template<class Fresh, class Breathe>
	int HardStep(Duel& d, gentity_t* e[2], const int before, const int now, const Fresh& fresh, const Breathe& breathe)
	{
		const FilmData& film = decks[DECK_STRIKES];
		const Move& m = *d.move;
		const int id = m.line, he = m.swap, other = 1 - he, line = HardLine(id);
		if (id >= FX_CHARGE)
		{
			return Exchange(d, e, before, now, fresh, breathe);
		}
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
				Bite(d, id == LK_FISTS ? 45 : 70);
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
					Bite(d, 70);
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
	{
		const FilmData& film = decks[DECK_STRIKES];
		const Move& m = *d.move;
		const int att = m.part, def = 1 - att;
		if (d.biteUntil && level.time >= d.biteUntil)
		{
			d.biteUntil = 0;
			Pace(d, d.biteRate);
		}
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
			const bool mine = to >= 0 && (npc(who) ? Roll(ByMood(e[who], 0.14f, 0.18f, 0.34f, 0.12f, 0.14f) + styles[personNow[e[who]->s.number]].step)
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
			if (!counter && (power == 2 || (npc(who) ? power == 1 && Roll(ByMood(e[who], 0.75f, 0.25f, 0.35f, 0.10f, 0.90f) + 0.2f * mine + 0.18f * (Fury() - 0.2f)) : power == 1 && (forward(who) || mine > 0.0f || Q_irand(0, 99) < 45))))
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
			if (!open)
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
			if (d.third >= 0 && Changes(d, e, -1, att, Roll(0.6f)))
			{
				return static_cast<int>(CHANGED);
			}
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
				if (npc(k) && level.time > d.shoveTime && e[k]->client->ps.forcePower >= 20 && Roll(styles[personNow[e[k]->s.number]].force * ByMood(e[k], 0.06f, 0.05f, 0.20f, 0.30f, 0.08f))
					&& (g_filmFalls->integer && e[k]->client->ps.forcePower >= 40 && personNow[e[1 - k]->s.number] != VADER && Roll(0.5f) ? Hard(d, HM_FORCE, k, k, 120) : Shove(d, 0, 1 - k, 110)))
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
				if (npc(k) && Roll(ByMood(e[k], 0.50f, 0.08f, 0.30f, 0.0f, 0.65f) * (0.7f + 0.5f * Fury())))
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
		// out of the pause: with a step in, or turning if he holds left or right. It puts the other man on the floor
		const auto kickHim = [&](const int k, const bool apart)
		{
			if (apart && g_filmFalls->integer && d.shove != 2 && (d.shove || e[k]->client->ps.forcePower >= 40))
			{
				return Hard(d, d.shove == 0 ? HM_FORCE : abs(e[k]->client->usercmd.rightmove) > 40 ? HM_HEEL : HM_KICK, k, k, 130);
			}
			return Shove(d, d.shove, 1 - k, 120);
		};
		const auto leaping = [&d](const int k) { return d.ent[k] == 0 && (d.buttons[k] & BUTTON_ATTACK || d.attackTime[k] && level.time - d.attackTime[k] < 400); };
		if ((d.jump[0] > 140 && !leaping(0) || d.jump[1] > 140 && !leaping(1)) && !(d.phase == Duel::DODGE && (d.evade == 3 || d.evade == 7)))
		{
			if (d.phase == Duel::OUT || d.phase == Duel::CIRCLE || d.phase == Duel::EXIT || d.phase == Duel::DODGE || d.phase == Duel::STANCE)
			{
				Finish(d, -1);                                                     // away with a jump
				return OVER;
			}
		}

		switch (d.phase)
		{
		case Duel::SWING:
		{
			// weight in the swing: slow while he gathers himself, then faster than before. The harder the strike, the more of it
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
			if (d.hold > 0 && !d.twin && !d.settled && now >= m.touch - 5)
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
				else if (d.blockTime[att] > d.goTime && level.time - d.blockTime[att] < 200)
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
						const float base = ByMood(e[def], 0.07f, 0.08f, 0.17f, 0.24f, 0.05f) + styles[personNow[e[def]->s.number]].evade;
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
						kind = Q_irand(0, 1) ? 0 : 6;                                  // down, or down and round
					}
					else if (fresh_(d.leap))
					{
						kind = Q_irand(0, 1) ? 3 : 7;
					}
					else if (fresh_(d.back[def]))
					{
						kind = fresh_(d.side) ? 4 : Q_irand(0, 99) < 35 ? -1 : Q_irand(0, 1) ? 1 : 5;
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
					if (!o && (kind == 0 || kind == 6))
					{
						o = Pick(film.evades, m.line, 6 - kind);
					}
					if (!o && kind != -1 && kind != 1 && kind != 4 && kind != 5)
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
				if (const Move* g = Pick(film.guards, m.line, -1); g && formNow[e[def]->s.number] != FORM_VADER && !(m.line == 0 && guard < 60) && Roll((g->swap ? 0.09f : 0.15f) + (npc(def) ? styles[personNow[e[def]->s.number]].evade : 0.0f)))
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
			if (d.bitten && d.biteUntil)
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
			if (!d.twin && g_filmWeight->value > 0)
			{
				Bite(d, d.power == 2 ? 75 : d.power == 1 ? 48 : 26);
				return GOES_ON;
			}
			}
			// out of the clash: a kick, the hilt, the Force
			if (const int k = asked(400); k >= 0 && !(d.third >= 0 && d.ent[k] == d.hub && d.shove == 1 && e[k]->client->usercmd.forwardmove < -20)
				&& (d.shove == 1 && g_filmFalls->integer && (d.heat > 0.4f || Q_irand(0, 1)) ? Hard(d, LK_KICK, k, att, 110) : Shove(d, d.shove, 1 - k, 110)))
			{
				return CHANGED;
			}
			if (npc(att) && level.time > d.shoveTime && d.chain > 2
				&& Roll((0.5f + 0.7f * Skill(e[att])) * (ByMood(e[att], 0.03f, 0.02f, 0.06f, 0.05f, 0.03f) + 0.03f * d.heat + styles[personNow[e[att]->s.number]].kick + 0.10f * Q_max(0.0f, MindOf(e[att], e[def]).holds - 0.55f)))
				&& Shove(d, PartOf(e[att]) == 1 || personNow[e[att]->s.number] == MAUL ? 1 : Q_irand(1, 2), def, 110))
			{
				return CHANGED;
			}
			// blades lock when both press on
			if ((m.line == 0 || m.line == 1 || m.line == 7) && d.heat > 0.35f - 0.12f * Fury() && level.time > d.lockTime)
			{
				const bool press = (npc(att) || wants(att, 400) || d.buttons[att] & BUTTON_ATTACK) && (npc(def) || d.buttons[def] & BUTTON_BLOCK || wants(def, 300));
				if (press && Q_irand(0, 99) < 42 + static_cast<int>(30 * d.heat + 10 * Fury()))
				{
					const Move& l = film.locks[0];
					d.lockTime = level.time + 7000;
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
			d.turns++;
			if (d.third >= 0)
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
			const bool breath = d.chain >= d.burst;
			const float mine = att == 0 ? d.drive : -d.drive;
			if (npc(att) ? !breath && Roll(g_filmChain->value / 65.0f * ByMood(e[att], 0.84f, 0.50f, 0.64f, 0.25f, 0.92f) + 0.06f * Fury() + 0.12f * d.heat + 0.18f * mine - 0.05f * d.run) : wants(att, 450))
			{
				return next(att, npc(att) ? -1 : d.key[att], 60);
			}
			if (npc(def) && !breath && Roll(ByMood(e[def], 0.72f, 0.66f, 0.55f, 0.15f, 0.80f) + 0.08f * Fury() + 0.10f * d.heat - (npc(att) ? 0.0f : 0.12f * (1.0f - Skill(e[def])))))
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
			if (const int k = asked(250); k >= 0 && kickHim(k, now - m.first > 6))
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
				if (const int k = asked(250); k >= 0 && kickHim(k, true))
				{
					return CHANGED;
				}
				for (const int k : { 0, 1 })
				{
					if (wants(k, 200) || npc(k) && now > before && Roll(ByMood(e[k], 0.055f, 0.008f, 0.030f, 0.0f, 0.075f) * (0.6f + 0.7f * Fury())))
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
				if (npc(who) && d.waits < 2 && Roll(ByMood(e[who], 0.05f, 0.75f, 0.35f, 0.85f, 0.0f) * (1.15f - 0.30f * Fury())))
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
				d.turnTime = 0;
				d.startTime = d.goTime = level.time;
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
			const float to = m.last + (d.balance + 1.0f) * 0.5f * (m.from - m.last) + 0.6f * sinf(level.time * 0.021f)
				+ g_filmWeight->value * (3.6f * sinf(level.time * 0.0031f) + 2.2f * sinf(level.time * 0.0083f + 1.0f));      // neither of them stands still: they lean in, give, and lean in again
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
			const int held = level.time - d.goTime;
			if (d.third >= 0 && held > 550 && g_filmFalls->integer)
			{
				// the other one is coming: the man in the middle has to get out of it now
				const int h = d.ent[0] == d.hub ? 0 : 1;
				if ((npc(h) || asked(900) == h) && level.time > d.hardTime && Roll(npc(h) ? 0.12f : 1.0f) && Hard(d, Breakout(e[h], e[1 - h]), h, att, 120, 1.08f))
				{
					return CHANGED;
				}
			}
			if (d.third >= 0 && held > 1100 && Changes(d, e, -1, att, true))
			{
				return CHANGED;                                                    // nobody can hold a lock while the other one comes for him
			}
			if (held > 500 && fabsf(d.balance) >= 1.0f || held > 2600)
			{
				// the loser's stance is broken
				const int loser = d.balance >= 0 ? def : att, winner = 1 - loser;
				const int ask = asked(900) == winner ? d.shove : -1;
				if (g_filmFalls->integer && (ask == 1 || ask < 0 && Roll(0.85f)) && Hard(d, Breakout(e[winner], e[loser]), winner, att, 120, 1.04f))
				{
					return CHANGED;                                                // everybody has his own way out
				}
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
		case Duel::LAND:
			break;
		}
		// he is hit
		if (before < m.touch && now >= m.touch)
		{
			Struck(d, e[att], e[def]);
			Bite(d, d.power == 2 ? 90 : 60);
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
		if (d.third >= 0 && strikes)
		{
			const int o = d.ent[0] == d.hub ? 1 : 0;
			gentity_t* hub = Ent(d.hub);
			if (const gentity_t* fallen = e[o]; hub && hub->health > 0 && (!fallen || fallen->health <= 0 || PM_InKnockDown(&fallen->client->ps) || !e[o]->client->ps.SaberActive() || fallen->client->ps.saberInFlight))
			{
				const gentity_t* t = Ent(d.third);
				if (t && t->health > 0 && !PM_InKnockDown(&t->client->ps) && t->client->ps.SaberActive() && !t->client->ps.saberInFlight)
				{
					Relay(d);
					LetGo(d);
					e[0] = Ent(d.ent[0]);
					e[1] = Ent(d.ent[1]);
					const Move* c = Pick(decks[DECK_STRIKES].circles, -1, -1);
					Go(d, *c, Duel::CIRCLE, c->part, static_cast<float>(c->first), 200, 1.1f);
					return;
				}
			}
		}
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
			if (d.on && d.third >= 0)
			{
				ThirdStep(d);
			}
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
		if (!d.wholeFilm && !strikes && level.time - d.goTime > 500)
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
		const float in = Com_Clamp(0.0f, 1.0f, (level.time - d.goTime) / static_cast<float>(d.blend));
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
			if (const int since = level.time - d.goTime; d.turnTime > 0 && since < d.turnTime)
			{
				const float t = Com_Clamp(0.0f, 1.0f, since / static_cast<float>(d.turnTime));
				yaw[k] += d.turnBy[k] * (1.0f - t * t * (3.0f - 2.0f * t));                // the hips go round first, the blade follows
			}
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
			if (const int anim = AnimOf(e[k], k, d.deck); e[k]->client->ps.legsAnim != anim || e[k]->client->ps.torsoAnim != anim)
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
		LookForThird(d);
		if (d.third >= 0)
		{
			ThirdStep(d);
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
			const bool pair = pe >= 0 && po >= 0 && pe != po, known = personNow[i] && personNow[o->s.number];
			if (!(pair || known && Strikes()) && g_filmCombat->integer < 2)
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
			if (e && e->client && Distance(e->currentOrigin, g_saberFlashPos) < 80 && (saidTime[i] > level.time || !saidTime[i] || level.time - saidTime[i] > 120000))
			{
				// say it once if somebody fights here who can never have a duel, or nobody finds out why nothing happens
				if (const char* why = WhyNever(e))
				{
					saidTime[i] = level.time;
					gi.Printf(S_COLOR_YELLOW "Film duel: not with %s: %s (%s)\n", e->NPC_type ? e->NPC_type : i ? "him" : "you", why, SkeletonOf(e));
				}
			}
			if (!e || !Fit(e) || DuelOf(e) || cooldown[i] > level.time || Distance(e->currentOrigin, g_saberFlashPos) > 80)
			{
				continue;
			}
			gentity_t* o = Opponent(e, REACH);
			if (!o || cooldown[o->s.number] > level.time || Distance(o->currentOrigin, g_saberFlashPos) > 80)
			{
				continue;
			}
			if (g_filmCombat->integer < 2 && !(personNow[i] && personNow[o->s.number]))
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
				gi.Printf(S_COLOR_YELLOW "Film duel: %s did not appear. Look at free floor, and turn cheats on (helpusobi 1)\n", spawning.type[was]);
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
				gi.SendConsoleCommand(va("npc spawn %s filmduel_%d\n", spawning.type[next], next));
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
				gi.Printf(S_COLOR_YELLOW "Film duel: these two cannot play it (they need the _humanoid skeleton and the film clips)\n");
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
			gi.Printf(S_COLOR_YELLOW "Film duel: they cannot fight like this (a lit saber each, on the ground, and the _humanoid skeleton)\n");
			for (int k = 0; k < spawning.count; k++)
			{
				if (const char* why = WhyNever(found[k]))
				{
					gi.Printf(S_COLOR_YELLOW "  %s: %s (%s)\n", spawning.type[k], why, SkeletonOf(found[k]));
				}
			}
			return;
		}
		for (int k = 0; k < spawning.count; k++)
		{
			gi.Printf("Film duel: %s: %s\n", spawning.type[k], formNames[formNow[found[k]->s.number]]);
		}
		if (spawning.count > 2)
		{
			Duel* d = DuelOf(found[0]);
			d->hub = found[0]->s.number;
			d->third = found[2]->s.number;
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
	return !d ? nullptr : part == 2 ? Ent(d->hub) : Ent(d->ent[1 - part]);
}

bool MD_FilmDuel_UseStrikes()
{
	Cvars();
	return g_filmCombat->integer >= 1;
}

bool MD_FilmDuel_IsStrikeAnim(const int anim)
{
	return anim >= BOTH_S2_S1_T__FILM_MACE && anim <= BOTH_R2_BL_S1_FILM_PAL;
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
		memset(saidTime, 0, sizeof saidTime);
		for (Solo& x : solos)
		{
			x.ent = -1;
		}
		seenFlash = g_saberFlashTime;
		spawning.step = 0;
	}
	lastTime = level.time;
	bool any = spawning.step != 0;
	for (const Duel& d : duels)
	{
		any = any || d.on;
	}
	for (const Solo& x : solos)
	{
		any = any || x.ent >= 0;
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
	for (Solo& x : solos)
	{
		if (x.ent >= 0)
		{
			StepSolo(x);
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
	if (k == 2)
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
	const bool fight = !Q_stricmp(what, "fight");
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
			gi.Printf("filmduel fight <one> <against> [and]   names: mace sidious dooku anakin obiwan quigon maul, me, or any NPC\n");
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
	gentity_t* self = &g_entities[0];
	if (!Fit(self) || DuelOf(self))
	{
		gi.Printf("Film duel: stand on the ground with one lit saber\n");
		return;
	}
	gentity_t* o = Opponent(self, 400.0f);
	if (!o)
	{
		gi.Printf("Film duel: nobody with a lit saber in front of you. 'filmduel spawn' shows Mace against Sidious, 'filmduel fight maul quigon obiwan' two against one\n");
		return;
	}
	const bool iAmSidious = PartOf(self) == 1 || (PartOf(self) < 0 && PartOf(o) == 0);
	Start(iAmSidious ? o : self, iAmSidious ? self : o, 0, decks[DECK_FILM].frames, -1, true);
}
