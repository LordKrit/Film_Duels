# Vader, read picture by picture (seconds in the clip)
Grip read by eye. "est." = partly hidden, position is my estimate.

| Clip | Time | Hand | What he does |
|---|---|---|---|
| Kenobi 3 | 127.0-128.6 | one | walks in, blade low in front, lifts it upright beside the helmet |
| Kenobi 3 | 128.9-130.5 | one | two cuts with an almost straight arm, contacts about 0.45 s apart, then draws back low and drives in again |
| Kenobi 3 | 143.7-144.8 | one | stands upright and pins the other blade to the ground |
| Kenobi 3 | 145.8-146.8 | one | from low, up past the helmet, straight down |
| Kenobi 3 | 149.4-151.0 | one | holds a lock from above, then hammers it: contacts about 0.25 s apart |
| Kenobi 3 | 153.1-155.0 | one | walks the lock forward, other arm hanging |
| Kenobi 6 | 58.7-60.3 | one | arm flung wide behind him, trunk follows; free hand shoves |
| Kenobi 6 | 75.1-75.6 | one | low contact, blade straight back up in about 9 pictures |
| Kenobi 6 | 77.8-79.1 | one, est. | turns his whole body in close, far shot |
| Kenobi 6 | 112.5-114.6 | both, est. | short blows from chest height, close-up, hands out of picture |
| Kenobi 6 | 162.6-163.2 | one | free hand raised for the Force, blade low at his side |
| Empire | 29.9-33.6 | both, then one | lights it at the belt, lifts it, stretches one arm to the guard |
| Empire | 38.9-41.4 | one | knocks the blade away, wheel behind him with the trunk turned off, back in guard after about 1.2 s |
| Empire | 62.1-63.2 | one | holds Luke off with the arm stretched out |
| Empire | 73.7-75.6 | one | circles Luke's blade out of his hands |
| Empire | 145.5-147.5 | both, est. | burst at close range |
| Empire | 219.8-228.4 | both, est. | drives Luke back with one heavy blow after another |
| SC 38 | 113.4-114.6 | both | winds up beside the helmet, trunk drops into the cut |
| SC 38 | 149.0-151.2 | one, est. | wheel behind his back between blows |
| SC 38 | 199.6-201.3 | one | fist and shoulder with the free side, then a cut across |
| SC 38 | 240.2-242.1 | both, then one | two-handed wind-up, ends on one arm |
| Shadow Lord | 29.2-30.0 | both | leans into the lock, about 17 degrees forward |
| Shadow Lord | 100.7-101.4 | both | parry in front of the chest |
| Shadow Lord | 106.1-108.6 | both, then one | against three: guard at the helmet, short answers |
| Shadow Lord | 111.6-112.1 | both | hands at the chest, only the blade goes from one side to the other |
| Shadow Lord | 123.2-125.0 | one | one arm holds off the Jedi on his right, free hand chokes the one on his left |

# Second pass (29 Dec): distance and clean-up
Hip to hip, metres: guard 1.55-1.59 (was 2.13), touch 1.30 (1.66), two-handed push 1.25-1.31, lock 0.98 (1.29), walking in 1.84 (2.19).
Blades never pass through each other (was 9 times). On the real bodies: 0 blades through a man in all three duels.
New: hammer blows with small wind-ups, the one-armed lock, the Empire wheel (blade down, round behind, over).

Run: `PAS=1500 THR=9000 bash all.sh`, then `python3 mfilm.py vk1 out.mp4 Vader Obi-Wan vader_kenobi Obiwan_Exile red blue 90`.
`rtm.py` puts a duel on a model's own skeleton by joint name, `mesh.c` draws it, `mchk.py` checks blades against the bodies.
rtm.py needs `tools/w/jk.py` and `tag.py` from the Film_Duels repo, and the models (not included). Paths at the top of the files.

# Third pass (29 Dec): one to one with the film
Six shots rebuilt frame by frame, both men, at film speed: guard (Empire 750-805), wheel (Empire 884-996), press (Empire 4206-4273), hold (Kenobi 3, 3675-3720), answer (Kenobi 6, 2053-2078), heavy (SC 38, 5764-5804). `data/s_*_fit.npz`.
Blades read by eye (`shots/shotkeys.py`), bodies tracked, depth estimated from arm reach, blade length and the touches. Chest turn read by eye.
What the film shows about his arm (four one-handed shots together, last pass in brackets): hand nearly still 36 % of the time (6 %), hand speed against the chest 0.70 m/s (1.2), hips 0.15 m/s (0.6).
The wheel is in front of the chest: right shoulder leads, wrist and forearm turn the blade, chest opens 40 to 68 degrees and closes again.
Run: `python3 shot.py wheel`, then `python3 final.py wheel`.

## In the game (29 Dec)
`game/` holds everything that turns the shots into the full set: the set (`vset.py`), the hand without flips (`armdp.py`, `bridge.py`, `touchback.py`), the export (`exportv.py`) and the change in the duel code (`vader_form.diff`).
Order: base.py, touchfit.py 0/1, go_v.sh, vrt2.sh, sneak.py, then all.sh.

# Fourth pass (31 Dec): his true size, his own legs, a lower hand
- The game draws Vader at 113 % (his npc files), Obi-Wan at 101, Luke at 95. `world4.py` solves everything in Vader's own scale, so blades meet at those sizes. The two men are set (1.13 + 1) / 2 times as far apart by the duel code.
- `legs4.py`: own feet. Narrow, tall, one long step into a blow, then he stands. Knees 20 degrees at rest (footage 24).
- Trunk is one block: -3 degrees to gather, 11 into a blow (15 with both hands), 1 at rest. Hips turn with the chest.
- Film guard: hilt 25 cm below the shoulders (in his own scale), not 13. The tracker puts his shoulders 12 to 15 cm too low under the cape; `UP` in shot.py corrects it.
- No blade through the helmet: the trunk gives way.
Order: base.py, touchfit.py 0 / 1 (join touch0.pkl and touch1.pkl), run5.sh. Everything with `OWN=1`.

# Fifth pass (31 Dec): the film's motion inside his moves
- Until pass 4 the set only borrowed single poses from the film; the way between them was made up. `caplib.py` now holds 13 captured phrases (30 pictures a second, hilt, blade, chest turn, lean): the six shots of the third pass and seven new ones: whirl, rise, hammer (Kenobi 3), lunge, low (Kenobi 6), wheel38, across (SC 38).
- `mesh5.py` takes every stretch between two fixed poses (guard, touch), looks for the piece of film that fits best, stretches it to the time the game gives and pins both ends. A strike only takes a real blow: enough travel, 8.6 m/s at the landing. `vset.py` then follows it frame by frame.
- One-handed strikes on film motion: 440 of 510 (wheel of SC 38 265, hammer 93, low 42, press 36). Parries 416 of 510. All waits in guard use the small sway of the Empire guard.
- No fitting film: most low cuts from his right, about half of the two-handed pushes, some parries. They keep pass 4.
- Speed profile of a swing: pass 4 already had the film's; what changed is the path. Blade travel per strike 2.6 -> 3.4 m, blade at the touch 12-13 -> 13 m/s.
Order: caplib.py, mesh5.py 11 1.7, run5.sh (never two at once: they share files). Everything with `OWN=1`.
