cd /tmp/fg; n(){ case $1 in mk) echo makashi;;dj) echo djemso;;so) echo soresu;;st) echo staff;;m1) echo maul1;;esac; }
if [ $1 = a ]; then python3 forge.py aggr a10 3600 > log_a10 2>&1 && touch raw/a10.done12; for f in st mk dj m1 so; do python3 forge.py aggr a$f 3000 $(n $f) a10 > log_a$f 2>&1 && touch raw/a$f.done12; done
else python3 forge.py all q10 4600 > log_q10 2>&1 && touch raw/q10.done12; for f in dj mk st so m1; do python3 forge.py all q$f 3300 $(n $f) q10 > log_q$f 2>&1 && touch raw/q$f.done12; done; fi
