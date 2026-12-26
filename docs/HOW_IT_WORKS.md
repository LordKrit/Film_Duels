# How Film Duels works

## Rules it was built by
- Movie Duels' own skeleton stays: only frames are added at the end of `_humanoid`, `pal_f9` and `plag_face9`. Bones, their order and the old frames are unchanged.
- Film and rehearsal footage is reference for how bodies move. The strikes are designed, not replayed.
- A duel must not start every time.

## The strike system
- **Eight lines, one per direction key, each with its parry.** The blade travels towards the held key: forward = head; forward+right, right, back+right = high, middle, side to the right; back = down at the hip; back+left = leg; left, forward+left = middle, high to the left.
- **The pose at each touch is always the same per line and role.** So any line goes into any other one, struck by the same man or by the one who parried: 8 from guard, 128 transitions, 8 ways back to guard, 8 strikes that land. The game never searches for a pose.
- Both men play the same frame of two clips: `BOTH_STRIKES_ONE` (239693) and `BOTH_STRIKES_TWO` (251781), 12088 frames each at 30 a second. `ext_data/filmduel/strikes.fdl` says which frames are which strike.

### Forms belong to the skeleton
A form is the same set of strikes on the same time line, with its own body. All forms share the frames, the way over the floor, and the points where the blades meet. So one table is enough, any form can fight any other one, and any model can use any form.

| form | clips | who | body, taken from the footage and the measured professional clips |
|---|---|---|---|
| Juyo / Vaapad | `BOTH_STRIKES_ONE/TWO` | Mace, Sidious | as before |
| Makashi | `BOTH_MAKASHI_ONE/TWO` | Dooku | one hand, chest 40 to 55 degrees side on, narrow upright stance (hips 97 %), the free hand behind the hip, small chest turn |
| Djem So | `BOTH_DJEMSO_ONE/TWO` | Anakin, Vader | two hands, wind-up at the right shoulder with the chest 70 degrees round, leans into the strike |
| Soresu | `BOTH_SORESU_ONE/TWO` | Obi-Wan, Qui-Gon | two hands, short wind-ups close to the body, 30 to 36 degrees of chest; waits with the blade over the head and the left hand forward |
| Juyo, staff | `BOTH_MAULSTAFF_ONE/TWO` | Maul, any double-bladed saber | strikes from the right with the right hand's end, from the left with the other one; the chest swings from 60 degrees left to 50 right |
| Juyo, half a staff | `BOTH_MAULBROKEN_ONE/TWO` | Maul after the staff is cut | low and wide, one hand and two hands in turn |

`LearnForm` picks it: two lit blades = staff, `SABER_SINGLE_MAUL` = half a staff, then who he is (model or NPC name), then his saber style. `g_filmForm` 1 to 5 overrides it for the player. Models with a skeleton file of their own (`pal_f9`, `plag_face9`) have the first set only.

### The hard moves
19 scripted exchanges for both men, solved for all forms, at the end of the time line (`hard` and `event` lines in `strikes.fdl`, made by `tools/strikes/aggr.py`). Every one was read off a moment of the duels at full speed: the Phantom Menace film, and the 25 fps stunt tests of Dooku, Anakin and Obi-Wan. The tutorials only served for how strikes connect.

| move | from |
|---|---|
| breakouts of a blade lock: boot, fists, open hand, leg sweep, shoulder, staff in the face, head and heel | one or two for every character (`Breakout`) |
| kick, spinning kick, Force: he falls on his back, slides, and gets up over one knee | Maul and Obi-Wan at the hangar door, Dooku's kick |
| leap from above, turning leap, turning strike | Maul in the hangar, Anakin's charge |
| the guard beaten open, and the way back goes into the hole | Qui-Gon at the melting pit |
| the fight on the floor: he parries lying down and kicks the other one off | Maul on the catwalk |
| evasions `b` bends right back, `c` goes down and turns under it, `t` leaps away turning | Maul against both |
| the stance after the duel (`stance`), and alone when the other one is dead (`Solo`) | |

`HardStep` runs them: `event` says at which frame a blow lands, blades touch, a blade cuts, or he hits the ground. Up to 4 frames before a touch it is settled whether he parries; a leap that is not parried becomes the leap that cuts (same first frames), a turning strike becomes the normal strike that lands.

**Two against one:** the man in the middle kicks the second one to the floor (`Boot`), and while that one lies there and gets up on his own time line (`LeaveHim`), he goes on with the first.

Measured in the footage at full speed: in a burst the blades meet every 0.32 to 0.40 s (0.25 at the fastest). The strikes were already that fast; what was missing was the body: more ground with every driving strike (0.74 m instead of 0.56), bigger wind-ups, higher and deeper hips.

### Two against one
`Duel::hub` is the man who stands alone, `third` the one who waits. The pair fights as always; the third man plays circling and waiting pieces as if he were in a duel with the hub, a step further out (`ThirdStep`). After a touch, in a pause or during a blade lock, `Changes` hands over: either he comes in out of his guard, or the hub goes on into him straight out of the last touch. Turning takes 130 ms + 1.7 ms per degree (`Turn`).

**Both at once** (`TryTwin`): when the man with the staff strikes, the other end stands behind him. `twin touch line x y yaw` in `strikes.fdl` says for each of his strikes which strike of a second man meets that end, and where he has to stand. Calculated by `tools/c/twin.c` for 594 of the 596 touches.

### The staff breaks
`CutStaff`: when a guard behind a staff is broken (90 % by a heavy strike, else 45 to 70 %), the saber becomes its `brokenSaber1`, as in Movie Duels' own saber wear, and he goes on in the other form.

### `strikes.fdl`
`strike line from swap who first touch last` - `from` -1 is the guard, `swap` 1 when the man who parried strikes now.
Others: `out`, `land`, `dodge` (second number: the frame of the parry they replace), `press` (drives him back), `break`, `lock`, `circle`, `exit`, `evade` (kinds 0 duck, 1 lean back, 2 slip aside, 3 leap, 4 turn away), `riposte`, `knee`, `retreat`, `hold`, `shove` (0 Force push, 1 kick, 2 hilt), `recover`, `tumble`, `parry`, `answer`, `stepl` / `stepr` (the striker steps to his side), `sidel` / `sider` (the parrying man does), `strafe`, `contact`, and `p` = the way over the floor.

## In the game (`code/game/md_filmduel.cpp`)
- **Start** (`LookForClash`): out of a real clash, 35 % for the first, 15 more for each further one within 5 s, then about 6 s of normal fighting.
- **A strike** (`StrikeStep`): 4 frames before the touch it is settled whether he parries. A block tapped within 180 ms is perfect. Parried: whoever is ready goes on. Not parried: the clip that lands, with damage at the frame the blade reaches him.
- **Heat** 0..1 rises with counters and pressure, falls in pauses: faster, harder, longer.
- **Drive** -1..1: who has the upper hand. The loser gives ground.
- **Strength** 0 light, 1 medium, 2 heavy: damage 0.75 / 1 / 1.35, more cost to parry, a push back. Weight comes from a longer way of the blade, not from slowing down. Heavy counters use the normal clip: the `press` clips exist only for the man who struck last.
- **Broken stance:** guard worn down, counter parried perfectly, or lost blade lock. The next strike cannot be parried.

### The opponent
- **Moods** of 3.5 to 7.5 s: press, wait and counter, trick, recover, finish. `ByMood` gives the odds of everything he does. `styles` holds the taste of each man: Mace presses and counters, Sidious tricks and evades, Dooku waits and counters, Anakin presses with heavy strikes, Obi-Wan parries, Maul never stops and kicks.
- **Skill** 0..1 from the difficulty, or `g_filmSkill` 1..5.
- **Memory:** your lines, which strike follows which, whether you hold block, tap it or evade, and what worked for him.
- **Combinations:** four for each man, those that work are used more often. They start light and end heavy.
- **Held wind-up:** 70 to 260 ms with the blade behind him, mostly against players who parry or dodge by rhythm.

Share of the hits a test player with perfect timing lands, easy to hardest:

| the player | | | | |
|---|---|---|---|---|
| always the same strike | 87 % | 77 % | 66 % | 55 % |
| only holds block | 67 % | 71 % | 43 % | 32 % |
| varied | 88 % | 81 % | 73 % | 62 % |
| dodges everything | 93 % | 88 % | 78 % | 70 % |

Dodging is still too strong.

## The animation, in numbers
| | professional game clips | Film Duels |
|---|---|---|
| blade furthest away from the opponent in the wind-up | 166 degrees | 153 |
| 3 frames before the touch | 140 or more | 136 |
| turn in the last 3 frames | 175 | 114 |
| gap between the blades at the touch | 0 | 0.3 cm (95 %: 0.7) |

The turn stays below the professional value on purpose: the game blends stored frames in a straight line, and more than about 50 degrees from frame to frame would shrink the hand.

## Traps
- `rhang_tag_bone`, where the hilt hangs, is a child of `rradius`, not of `rhand`. Whoever turns the forearm turns the blade.
- The clips pack holds whole animation files. If another pack changes the same files, this one has to be rebuilt from it.
- RendMD draws at most 8 blades.
- A held wind-up restarts the same clip at the same frame with a slower rate.

## Weight (eleventh version)
- `forge.py` knows the mass of 15 body parts. From the way the centre of mass moves follows where the ground has to push: that point must lie on the soles that stand (`zmp`), the ground can only push up (`gz`), and with both feet off the ground the body falls (`fly`).
- `rt12.py` puts the centre of mass of the game's skeleton on the same way, because its proportions differ from the solved figure.
- `c/mass.c` measures it on the finished clips. Half of the time the point is within 3 to 5 cm of the feet, 95 % within 35 to 66 cm. The rest is in the fast steps and the leaps: not perfect yet.
- In the game `Pace` changes the speed of a running clip, `Bite` slows it for 26 to 90 ms at a touch, and a blade lock sways. `Duel::goTime` is when the move began; `startTime` moves with every change of speed, so blends must use `goTime`.

## Whole exchanges
`capture` finds both men, the blades and the camera in a take (YOLOv8-pose, own blade tracker, a fit with contacts and physics). `films.py` turns it into targets for `forge.py`, with a way in from the guard and a way out. In the solved set the joints are 2 to 6 cm from the capture (median), in all five forms about 4. The finished skeleton is 5 to 10 cm from the picture; the actors have other proportions. Weakest: Qui-Gon and Maul close together, where one hides the other.

`unwind.py`: a turn can be solved the wrong way about and then snaps round within three pictures. It finds those places and turns hips and chest the short way.

## Skeleton files
`_humanoid`, `pal_f9` and `plag_face9` lie in one folder and share one `animation.cfg`, but each `.gla` holds its own frames. A clip in the list is not proof that a character has it: `HasForm` reads the number of frames from the file itself (`FramesIn`). `strikes/face14.py` puts the forms into `pal_f9` on the same frame numbers. If somebody can never have a duel, the console says why once (`WhyNever`).

## Not tested yet
This version in the running game; how fair the held wind-ups feel; how often real clashes start a duel; evasions with a real player; tight maps and floor edges; other pairs (`g_filmCombat 2`).

## Versions
| | |
|---|---|
| 1 | the whole Mace and Sidious film duel as one pair of clips (`Mace vs Sidious.mp4`) |
| 2 | Form VII strikes, captured (`Form VII strikes.mp4`), replaced |
| 3 | eight designed strikes, each into every other (`New strikes.mp4`) |
| 4 | faster, dodge, broken stances, blade lock, heat, duels grow out of a clash (`Faster duel.mp4`) |
| 5 | evasions with answers, driving back, kick, hilt, push, knee |
| 6 | the opponent: moods, skill, memory, feints |
| 7 | side steps, circling, real footwork, heads on the opponent (`Rehearsal moves.mp4`) |
| 8 | swings from behind the back, light and heavy strikes, combinations, held wind-ups (`New swings.mp4`) |
| 9 | five forms on the skeleton, two against one, the staff and how it breaks (`New fight sets.mp4`) |
| 10 | kicks, fists, falls, leaps, a breakout for every character, stances after the duel (`Hard moves.mp4`) |
| 11 | weight in every move, nine whole exchanges out of the stunt tests and The Phantom Menace (`Weight and film exchanges.mp4`) |
