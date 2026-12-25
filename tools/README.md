# Tools

How the clips are made, checked and tested. These are working tools: they were run on Linux with fixed folders (`/tmp/fg`, `/tmp/duel`, `/tmp/vp`, `/tmp/simt`, `/tmp/hx9`), which have to be adapted. They also need files that are not here: Movie Duels' animation files as the base, the two models, and the RendMD test program's data.

| folder | content |
|---|---|
| `strikes` | `canon.py` (the moment of each touch), `forge.py` (solves the motion of both men, JAX), `run10.sh` (runs everything), `bl.py` (do the blades meet?), and the parts that generate `md_filmduel.cpp` (`patch8.py`, `step8.cpp`, `mind8.cpp`, `parries8.cpp`; 6 and 7 are the versions before) |
| `c` | C tools: `refine` (elbows, breath), `check` (table of quality checks), `pro` (swings against professional clips), smaller viewers |
| `w` | onto the game's skeleton (`rt.py`), hits (`land10.py`, `through10.py`, `clear10.py`), export (`export.py`), films (`demo8.py`, `enc8.py`) |
| `test` | the compiled combat code in a test program (`sim.cpp`, `mk.sh`, `sim.sh`, `brain8.sh`), `h2.cpp` renders outside the game |
| `form7`, `*.py`, `w_v1` | reading body positions from reference footage (numbers only, no pictures) |
| `out` | the tables the game reads: `strikes.fdl`, `rots_office.fdl` |

Order: `forge.py` -> `rt.py` -> `c/refine` -> `bl.py` -> `land10.py`, `through10.py`, `clear10.py` -> `export.py` -> `mk.sh`, `sim.sh`.
