# Tools

How the clips are made, checked and tested. These are working tools: they were run on Linux with fixed folders (`/tmp/fg`, `/tmp/duel`, `/tmp/vp`, `/tmp/simt`, `/tmp/hx9`), which have to be adapted. They also need files that are not here: Movie Duels' animation files as the base, the two models, and the RendMD test program's data.

| folder | content |
|---|---|
| `strikes` | `canon.py` (the moment of each touch), `forge.py` (solves the motion of both men, JAX), `aggr.py` (the hard moves: key poses for both men, and what happens when), `forms.py` (the five forms: grip, stance, wind-ups, waiting poses), `lane.sh` and `post.sh` (run a form), `run10.sh` (runs everything), `bl.py` (do the blades meet?), and the parts that generate `md_filmduel.cpp` (`patch8.py`, `step8.cpp`, `mind8.cpp`, `parries8.cpp`; 6 and 7 are the versions before) |
| `c` | C tools: `cross` (every form against every other one), `twin` (the second man at the other end of the staff), `fvn` (films with plain figures), `refine` (elbows, breath), `check` (table of quality checks), `pro` (swings against professional clips), smaller viewers |
| `w` | onto the game's skeleton (`rt.py`), hits (`land10.py`, `through10.py`, `clear10.py`), export (`export.py`), films (`demo8.py`, `enc8.py`) |
| `test` | the compiled combat code in a test program (`sim.cpp`, `mk.sh`, `sim.sh`, `brain8.sh`), `h2.cpp` renders outside the game |
| `mocap` | bodies and blades out of footage: poses (`cap3.py`), blade tracker with two ends for a staff (`bl3.c`), touches from sound and distance (`cont.py`), both men in space (`fit2.py`), the numbers of a style (`style.py`) |
| `capture` | both men, blades and camera out of a single shot, picture by picture: `det.py`, `ident.py`, `fit3.py`, checks `cmp.py` (side by side), `err.py` (centimetres). The footage is not here |
| `form7`, `*.py`, `w_v1` | reading body positions from reference footage (numbers only, no pictures) |
| `out` | the tables the game reads: `strikes.fdl`, `rots_office.fdl` |

Order for the forms: `forge.py PROGRAM SET ITER FORM BASESET` (`lane15.sh`, `lane16.sh`) -> `rt12.py` -> `c/refine` -> `c/ej3` -> `c/mass` -> `c/cross` -> `export14.py` -> `c/twin` -> `mk2.sh`, `sim2.sh` -> `demo9.py`, `scene.py`. The files `strikes/patch11.py` to `patch22.py` show how the combat code grew; the finished code is in `source`.

Order: `forge.py` -> `rt.py` -> `c/refine` -> `bl.py` -> `land10.py`, `through10.py`, `clear10.py` -> `export.py` -> `mk.sh`, `sim.sh`.
