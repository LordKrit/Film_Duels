/*
===========================================================================
Film duels (Krit, Dec 2026, experimental): two fighters play choreography
captured from film footage, in step with each other, so that the blades meet.

g_filmCombat 0  off (default)
             1  Mace Windu against Palpatine / Sidious: an attack at close
                range starts an exchange from the film; both also use the
                film's cuts as their own single strikes (medium style)
             2  the same for any two fighters with one saber each

Console: filmduel            the whole duel, you against your opponent
         filmduel spawn      Mace and Sidious fight it out in front of you
         filmduel stop
g_filmStrikes 1  (default) you choose every strike: direction key + attack.
              Each strike comes with the answer to it, captured together.
              Parried: the blades meet. Not parried: he is hit.
              0  whole phrases of the film instead
g_filmDamage  what a strike does that nobody parried (30)
The choreography is data: ext_data/filmduel/<name>.fdl
===========================================================================
*/
#pragma once

struct gentity_s;
struct usercmd_s;

void MD_FilmDuel_Frame();                                      // once per game frame, before the entities think
bool MD_FilmDuel_Active(const gentity_s* ent);                 // is he in one now?
gentity_s* MD_FilmDuel_Opponent(const gentity_s* ent);          // the man he fights in it
bool MD_FilmDuel_ClientThink(gentity_s* ent, usercmd_s* ucmd);  // true: the duel moves him, skip his normal think
bool MD_FilmDuel_UseStrikes();                                 // film cuts in the _MACE and _PAL animation sets
bool MD_FilmDuel_IsStrikeAnim(int anim);
void Svcmd_FilmDuel_f();
