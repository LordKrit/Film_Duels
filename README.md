# Film Duels

An experimental saber combat mod for **Movie Duels** (Jedi Academy, single player). Duels work like a stage rehearsal: every strike is aimed at a line, the other man answers it, and any strike flows into any other. First pair: Mace Windu against Palpatine / Darth Sidious.

State: eighth version, 25 December 2026. **Experimental.** This version was tested in simulated fights and renders, not yet in the running game.

Film: [`videos/New swings.mp4`](videos/New%20swings.mp4) (rendered with RendMD outside the game; the fight in it is played by the combat code).

## What it does
- **Eight strikes**, one for every direction key, each with its parry. Every strike goes straight into every other one, by either man.
- **Light and heavy strikes**, feints, perfect parries, counters, blade locks, broken stances.
- **Evasions:** duck, lean back, slip aside, leap, full turn, each with a strike out of it. Side step attacks and circling with A and D.
- **Kick, hilt and Force push** out of a clash.
- **An opponent with moods and a memory:** he learns your strikes and combinations, breaks your rhythm, and gets better with the difficulty.
- Duels grow out of a normal clash, by chance. The normal game stays as it is (`g_filmCombat 0`).

Keys, settings and console commands: [`install/READ ME.txt`](install/READ%20ME.txt). How it works inside: [`docs/HOW_IT_WORKS.md`](docs/HOW_IT_WORKS.md).

## Install
The clips pack `zzz_zz_zz_zz_zz_film_duels.pk3` (269,614,092 bytes) lies in `install/clips_pack` in three pieces, because GitHub takes no files over 100 MB. The installer puts them together. By hand: run `install/Put the clips pack together.bat`, or on Linux `cat zzz*.pk3.* > zzz_zz_zz_zz_zz_film_duels.pk3`.
SHA-256: `8b6bf28e8db0a9a110455a47aff25b6ec91eb7217b733dff4d13691f92bd0650`

**With the MD9-update-dec23 source tree** (the one this was made with): close the game, run `install/2 Install Film Duels.bat`. The two folders at its top have to fit your PC. It builds the game module with Visual Studio, keeps your old files in `GameData\backup-before-film-duels`, and installs. Start with `3 Play Film Duels.bat`, go back with `4 Remove Film Duels.bat`.

**With the public Movie Duels source** (Update 9, commit [`1f49843`](https://github.com/Jacesolaris/MovieDuels-SJE-SP-MP-master/commit/1f49843)):
1. `git apply source/patch/film_duels_for_update9_1f49843.patch`
2. Build `MovieDuels-gamex86_64` and put it into GameData in place of the old one.
3. Put the clips pack into `GameData\MD`.
4. Start the game with `+set helpusobi 1 +set g_filmCombat 1`.

Every file this patch touches was compiled against `1f49843` (with GCC). The finished module for that version was not built or played.

The clips pack holds complete animation files (`_humanoid`, `pal_f9`, `plag_face9`, `animation.cfg`) and replaces those of the game while it is installed. Other packs that change them have no effect meanwhile.

[RendMD](https://github.com/LordKrit/RendMD) is recommended for the look, not needed for the combat. The DLL in `install` is the build this version was made with.

## Folders
| folder | content |
|---|---|
| `install` | installer, clips pack in three pieces, player's guide, game code as zip, RendMD DLL |
| `source/code`, `source/shared` | the ten changed game files, complete, as in the MD9-update-dec23 tree (`cg_players.cpp` also holds the Face9 eyes and needs that tree's `cg_face.cpp`; for the public source use the patch). The combat is in `code/game/md_filmduel.cpp` |
| `source/patch` | the same as patches |
| `tools` | how the animation is made and tested, see [`tools/README.md`](tools/README.md) |
| `videos` | films of the versions |
| `docs` | how it works |

## Credits
- Film Duels: LordKrit.
- Movie Duels: the Movie Duels team; source by [Jacesolaris](https://github.com/Jacesolaris/MovieDuels-SJE-SP-MP-master), based on OpenJK. The game code is under the GPL v2 ([`LICENSE.txt`](LICENSE.txt)).
- The animation files in the clips pack contain Movie Duels' own animations; the Film Duels clips are added behind them.
- Reference for the movement: the film rehearsals of Revenge of the Sith, and Mike Starwalker's Form VII choreography tutorial. No footage of either is in this repository; in two older films the corner that showed it is covered.
- Not affiliated with Lucasfilm, Disney or Activision.
