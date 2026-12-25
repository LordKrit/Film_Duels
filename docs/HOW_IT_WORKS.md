# How Film Duels works

## Rules it was built by
- Movie Duels' own skeleton stays: only frames are added at the end of `_humanoid`, `pal_f9` and `plag_face9`. Bones, their order and the old frames are unchanged.
- Film and rehearsal footage is reference for how bodies move. The strikes are designed, not replayed.
- A duel must not start every time.

## The strike system
- **Eight lines, one per direction key, each with its parry.** The blade travels towards the held key: forward = head; forward+right, right, back+right = high, middle, side to the right; back = down at the hip; back+left = leg; left, forward+left = middle, high to the left.
- **The pose at each touch is always the same per line and role.** So any line goes into any other one, struck by the same man or by the one who parried: 8 from guard, 128 transitions, 8 ways back to guard, 8 strikes that land. The game never searches for a pose.
- Both men play the same frame of two clips: `BOTH_STRIKES_ONE` (239693) and `BOTH_STRIKES_TWO` (251781), 12088 frames each at 30 a second. `ext_data/filmduel/strikes.fdl` says which frames are which strike.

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
- **Moods** of 3.5 to 7.5 s: press, wait and counter, trick, recover, finish. `ByMood` gives the odds of everything he does. Mace presses and counters, Sidious tricks and evades.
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
