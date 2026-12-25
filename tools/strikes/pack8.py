import zipfile,os,shutil,re
o='/mnt/user-data/outputs/fd/';p='/tmp/duel/new/v3_film_duels.pk3';os.chdir('/tmp/duel/out')
F=['models/players/_humanoid/pal_f9.gla','models/players/_humanoid/_humanoid.gla','models/players/_humanoid/plag_face9.gla','models/players/_humanoid/animation.cfg','ext_data/filmduel/rots_office.fdl','ext_data/filmduel/strikes.fdl']
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for f in F:z.write(f)
print(zipfile.ZipFile(p).testzip(),os.path.getsize(p));shutil.copy(p,o+'zzz_zz_zz_zz_zz_film_duels.pk3')
n=os.path.getsize(p);b=open(o+'2 Install Film Duels.bat',newline='').read();b,c=re.subn(r'"!S1!"=="\d+"','"!S1!"=="%d"'%n,b);assert c==1;open(o+'2 Install Film Duels.bat','w',newline='').write(b)
shutil.copy('/tmp/hx9/sq2.dll',o+'MovieDuels-RendMD-rend2_x86_64.dll');n=os.path.getsize('/tmp/hx9/sq2.dll');b=open(o+'2 Install Film Duels.bat',newline='').read();b,c=re.subn(r'"!S2!"=="\d+"','"!S2!"=="%d"'%n,b);assert c==1;open(o+'2 Install Film Duels.bat','w',newline='').write(b)
q=[x.filename for x in zipfile.ZipFile(o+'src_film_duels.zip').infolist()]
with zipfile.ZipFile('/tmp/duel/new/src.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in q:z.write('/tmp/b9/'+f,f)
shutil.copy('/tmp/duel/new/src.zip',o+'src_film_duels.zip')
r='''FILM DUELS (experimental), 25 Dec 2026, eighth version: real swings, light and heavy strikes, an opponent with rhythm and combinations

Start:   3 Play Film Duels.bat     (the normal game stays as it is: g_filmCombat is 0 there)

HOW A DUEL STARTS
You fight as always in Movie Duels. When blades clash with Mace / Palpatine / Sidious, a duel can grow out of it:
35 % for the first clash, more with every further clash. Afterwards there are about 6 seconds of normal fighting.
(g_filmStart 0: every attack starts one)

STRIKES   the blade travels towards the key you hold
  attack + forward            straight down on the head
  attack + forward + right    high, to the right          attack + forward + left    high, to the left
  attack + right              middle, to the right        attack + left              middle, to the left
  attack + back + right       side, to the right          attack + back + left       low, at the leg
  attack + back               down at the hip             attack alone               a different one every time
  attack again around the touch: the next strike goes on straight from the last one

LIGHT AND HEAVY
  tap attack                  a light or middling strike, quick
  keep attack pressed         a heavy one, if you are already in a row of strikes: 35 % more damage, costs his guard
                              more and pushes him back. Parried in time it costs you more as well.
  He does the same: his combinations start light and end heavy. Before a heavy one he may hold the blade
  behind him for a moment. That is when to step aside.

MOVING LEFT AND RIGHT   (A and D)
  attack + left / right       a side step attack: you step off his line and strike in the same move
                              (also with forward or back held: high or low)
  block + left / right        you parry on the move, round him
  left / right alone          in the pauses you circle him, for as long as you hold the key.
                              Attack out of it at any time.
  He does all of this as well, Sidious more than Mace.
  In the side camera, left and right go into and out of the picture. g_filmCamera 0 puts the camera
  behind you: then they are left and right on the screen.

DRIVING HIM BACK
  attack + forward, or being on top: every strike drives him back half a metre.
  Whoever is losing gives ground, you as well: strikes in a row, counters and hits decide who drives.

DEFENCE
  block                       hold it, or tap it just before the blades meet (perfect)
  perfect block + attack      counter: the next strike is yours

EVADE   without attack and without block, as he strikes
  crouch                      duck under the blade (high and middle strikes)
  back                        spring back, or lean back
  left or right               slip aside (strikes from above and at the leg)
  jump                        leap over a low strike
  back + left / right         a full turn away
  If the move does not help against that strike, he takes one that does.
  Several in a row cost guard, and each one takes a little longer to come.
  attack right after it       he strikes straight out of the evasion

GIVING GROUND   while nobody strikes
  back                        go back low, he comes after you
  back + left / right         go back with a full turn
  keep holding back           you step out of the duel, each with his own twirl

OUT OF A CLASH   as the blades meet, in a blade lock, or in a pause
  kick key (+button13)        kick in the belly
  use                         the hilt in his face
  Force push                  push (20 Force)
  He flies back with his arms out. Attack or forward: you go after him. Otherwise he twirls into his stance.

HEAT
  Every counter and every push forward makes the duel faster and harder. A pause cools it down.

FEINT
  tap block while you wind up, and hold the key of another direction: the strike changes sides in mid-swing.
  He is not ready for it as often. It is your best answer to an opponent who parries everything.

THE OPPONENT
  He is always up to something, and changes it every few seconds:
    press              strike after strike, forward
    wait and counter   lets you come, parries, and strikes out of the parry
    trick              feints, evades, kicks, the Force
    recover            his guard is low: he backs off and gets it back
    finish             your guard is low: everything he has
  Mace presses and counters, from above. Sidious tricks and evades, from the sides.
  He learns: the same strike again and again gets parried just in time, and answered.
  He also learns which strike you like to throw after which. Change your combinations.
  If you parry or dodge by rhythm, he breaks it: the blade stays behind him a moment longer.
  Mace and Sidious each have their own combinations, and keep the ones that work against you.
  If you only hold block, he feints and kicks. If you only get out of the way, he holds back and feints.
  Standing still or circling gives both of you some guard back, so do not let him rest.
  How good he is follows the difficulty of the game (or set g_filmSkill).

NEW PARRIES
  Now and then a strike is caught with the blade hanging from one hand, or behind the back in a turn.
  attack right after the touch: your own strike comes straight out of it.

BREAKING HIS STANCE
  - wear his guard down: first an overhead strike can bring him down on one knee
  - parry his counter just in time
  - win a blade lock
  He stands open: attack now, and nothing stops that strike (one and a half times the damage).
  It follows the combat mode (g_SerenityJediEngineMode):
    0   his stance breaks (his counter only when his guard is under 60)
    1   an opponent can also lose his saber (15 %)
    2   also a short slow motion, and a worn out opponent (fatigue 13 or more) loses his saber 1 time in 3

BLADE LOCK
  In a heated duel, on high strikes, when both press on. Press attack again and again, hold forward.
  The winner breaks his stance, kicks him, or hits him with the hilt (press kick or use to choose).

CONSOLE
  filmduel spawn          Mace against Palpatine, the whole 38 second film duel. Look at free floor.
  filmduel                you play it with the opponent in front of you
  filmduel stop

SETTINGS
  g_filmCombat 0/1/2      off / Mace and Sidious / any two with one saber each. Change it before loading a map.
  g_filmStart 1/0         out of a clash, by chance / every attack
  g_filmChance 35         chance (%) for the first clash
  g_filmRest 6            seconds of normal fighting after a duel
  g_filmTempo 1           speed of the strikes (0.5 to 1.5)
  g_filmDamage 25         a strike that nobody parried
  g_filmChain 65          how often (%) an NPC goes on striking
  g_filmSkill 0           how good he is: 0 by the difficulty of the game, 1 easy .. 5 master
  g_filmDebug 0/1         writes in the console what he is up to and what he has learned about you
  g_filmCamera 1          side camera while you are in a duel
  g_filmStrikes 1/0       the strikes / phrases of the film
'''
open(o+'READ ME.txt','w',newline='').write(r.replace('\n','\r\n'))
old=o+'film_duels_src.zip';t='/tmp/duel/new/tools8.zip';a=zipfile.ZipFile(old);new={}
for f in ['mind8.cpp','parries8.cpp','step8.cpp','patch8.py','apx.py','legs.py','headm.py','steps_r9.py','canon.py','canon.npz','forge.py','met.py','dv.py','drawp.py']:new['strikes/'+f]='/tmp/fg/'+f
for f in ['all.json','land.json']:new['strikes/'+f]='/tmp/vp/'+f.replace('all','q10')
new['strikes/sides.json']='/tmp/vp/r10.json'
for f in ['export.py','demo2.py','demo4.py','demo5.py','demo6.py','demo7.py','demo8.py','land10.py','through10.py','clear10.py','fgr.py','fgv.py','rt.py']:new['w/'+f]='/tmp/duel/w/'+f
for f in ['sim.cpp','mk.sh','sim.sh','rs.py','stat.py','pick2.py','pick3.py','pick4.py','brain8.sh','trav.py','seg.py']:new['test/'+f]='/tmp/simt/'+f
new['test/h2.cpp']='/tmp/hx9/h2.cpp'
for f in ['rig.h','refine.c','check.c','armcheck.c','armline.c','order.c','ejump.c','pro.c','bladeaxis.h','legchk.c']:new['c/'+f]='/tmp/fg/c/'+f
for f in ['strikes','rots_office']:new[f'out/ext_data/filmduel/{f}.fdl']=f'/tmp/duel/out/ext_data/filmduel/{f}.fdl'
with zipfile.ZipFile(t,'w',zipfile.ZIP_DEFLATED) as z:
    for i in a.infolist():
        if i.filename not in new:z.writestr(i,a.read(i))
    for k,v in new.items():z.write(v,k)
a.close();shutil.copy(t,old);print(os.path.getsize(t))
