# Film Duels

An experimental saber combat mod for **Movie Duels** (Jedi Academy, single player). Duels work like a stage rehearsal: every strike is aimed at a line, the other man answers it, and any strike flows into any other. Mace Windu against Darth Sidious, Dooku against Obi-Wan and Anakin, Maul with his staff against Qui-Gon and Obi-Wan, and any other pairing: the styles belong to the skeleton, not to a model.

State: eleventh version, 25 December 2026. **Experimental.** This version was tested in simulated fights and renders, not yet in the running game.

Films: [`videos/Weight and film exchanges.mp4`](videos/Weight%20and%20film%20exchanges.mp4) (eleventh version, plain figures), [`videos/Hard moves.mp4`](videos/Hard%20moves.mp4) (tenth), [`videos/New fight sets.mp4`](videos/New%20fight%20sets.mp4) (ninth) and [`videos/New swings.mp4`](videos/New%20swings.mp4) (rendered with RendMD). All were made outside the game; the fights are played by the combat code.

## What it does
- **Eight strikes**, one for every direction key, each with its parry. Every strike goes straight into every other one, by either man.
- **Five forms:** Juyo (Mace, Sidious), Makashi with one hand (Dooku), Djem So (Anakin, Luke), Soresu (Obi-Wan, Qui-Gon), Juyo with the staff (Maul and every double-bladed saber). Any form fights any other one, on any model with Movie Duels' normal skeleton.
- **Vader's own form** (31 December): one arm, tall and heavy, taken from the films shot by shot, made for his size in the game (113 %). Clips and installer in [`install/vader`](install/vader), tools in [`tools/vader`](tools/vader), the duel code for Build 18 with his form is `md_filmduel_build18.cpp`. The installer renews the clips of a Film Duels that already has his form.
- **Hard moves:** leaps, turning strikes, a guard beaten open, kicks, fists and the Force that put a man on the floor, the fight down there, and a breakout of the blade lock for every character.
- **Weight:** every move was solved again with the physics of the body in it: the centre of mass, the pressure under the soles, falling when both feet are up. Strikes gather slowly and come fast, blades stick for a moment when they meet.
- **Whole exchanges:** nine short fights from the stunt tests and The Phantom Menace, matched picture by picture, with every touch open to a way out.
- **After the duel** each one goes back into the stance of his form.
- **Two against one:** the second man goes round, comes in, and against a staff both can strike at once.
- **The staff breaks:** a worn-down guard can cost Maul half of it. He goes on with one blade and another form.
- **Light and heavy strikes**, feints, perfect parries, counters, blade locks, broken stances.
- **Evasions:** duck, lean back, slip aside, leap, full turn, each with a strike out of it. Side step attacks and circling with A and D.
- **Kick, hilt and Force push** out of a clash.
- **An opponent with moods and a memory:** he learns your strikes and combinations, breaks your rhythm, and gets better with the difficulty.
- Duels grow out of a normal clash, by chance. The normal game stays as it is (`g_filmCombat 0`).

Keys, settings and console commands: [`install/READ ME.txt`](install/READ%20ME.txt). How it works inside: [`docs/HOW_IT_WORKS.md`](docs/HOW_IT_WORKS.md).

## Install
For **Update 9 of 25 December** (upstream [`a57167c`](https://github.com/Jacesolaris/MovieDuels-SJE-SP-MP-master/commit/a57167c)).

The clips pack `zzz_zz_zz_zz_zz_film_duels.pk3` (362,469,043 bytes) lies in `install/clips_pack` in four pieces, because GitHub takes no files over 100 MB. The installer puts them together. By hand: run `install/Put the clips pack together.bat`, or on Linux `cat zzz*.pk3.* > zzz_zz_zz_zz_zz_film_duels.pk3`.
SHA-256: `124f105e586d5a249024f77d7c7ea0a572d1ce9ef726869ffa790e0ac738dc83`

A second pack, `zzz_zz_zz_zz_zz_film_duels_face.pk3` (150,520,341 bytes, two pieces), holds the same clips for characters with the face skeleton `pal_f9` of [Face9](https://github.com/LordKrit/Face9). It is only needed if such a character fights with a staff or in the one-handed form, for example a Maul on that skeleton. The installer handles both.
SHA-256: `5a1f3007f67ee5da9a5537dded280bb0046a07198958848b7a3f7f2e2dd0e869`

**With the installer** (Windows, Visual Studio 2022 with C++):
1. Get the Movie Duels source and put the patch into it: `git apply source/patch/film_duels_for_update9_a57167c.patch`. Skip this if your source already has Film Duels.
2. Configure it once with CMake. The installer expects a folder with `src` (the source) and `build` in it.
3. Set the two folders at the top of `install/2 Install Film Duels.bat`, close the game and run it. It builds the game module, keeps your old one in `GameData\backup-before-film-duels-dec25`, and installs.
4. Start with `3 Play Film Duels.bat`. `4 Remove Film Duels.bat` takes the clips out again.

**By hand:** patch the source, build `MovieDuels-gamex86_64`, put it into GameData in place of the old one, put both clips packs into `GameData\MD`, and start the game with `+set helpusobi 1 +set g_filmCombat 1`.

The patched module for `a57167c` was built completely with GCC (which needs one unrelated line of `bg_pmove.c` changed; Visual Studio does not). The same combat code builds with Visual Studio in the author's own Update 9 build.

The clips pack holds complete animation files (`_humanoid`, `pal_f9`, `plag_face9`, `animation.cfg`) and replaces those of the game while it is installed. Other packs that change them have no effect meanwhile.

[RendMD](https://github.com/LordKrit/RendMD) is recommended for the look, not needed for the combat. `Film Duels.bat` uses RendMD9 if it is in the game folder.

For the older source `1f49843` there is still `source/patch/older_film_duels_for_update9_1f49843.patch`.

## Folders
| folder | content |
|---|---|
| `install` | installer, clips pack in four pieces, player's guide, the combat code as zip |
| `source/code`, `source/shared` | the ten changed game files, complete, for `a57167c`. The combat is in `code/game/md_filmduel.cpp` |
| `source/patch` | the same as a patch |
| `tools` | how the animation is made and tested, see [`tools/README.md`](tools/README.md) |
| `videos` | films of the versions |
| `docs` | how it works |

## Credits
- Film Duels: LordKrit.
- Movie Duels: the Movie Duels team; source by [Jacesolaris](https://github.com/Jacesolaris/MovieDuels-SJE-SP-MP-master), based on OpenJK. The game code is under the GPL v2 ([`LICENSE.txt`](LICENSE.txt)).
- The animation files in the clips pack contain Movie Duels' own animations; the Film Duels clips are added behind them.
- Reference for the movement: the film rehearsals of Revenge of the Sith, Mike Starwalker's Form VII choreography tutorial, tutorials and stage fights of Obi-Wan against Maul and Anakin against Dooku, and the duel of The Phantom Menace. No footage of either is in this repository; in two older films the corner that showed it is covered.
- Not affiliated with Lucasfilm, Disney or Activision.
