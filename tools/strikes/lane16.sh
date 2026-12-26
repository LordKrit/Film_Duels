cd /tmp/fg; n(){ case $1 in mk) echo makashi;;dj) echo djemso;;so) echo soresu;;st) echo staff;;m1) echo maul1;;esac; }
for f in $*; do [ -f raw/a$f.s16 ] && continue; touch raw/a$f.s16; case $f in mk|m1) I=1700;; *) I=1300;; esac; ARMS=$ARMS FW=4 python3 forge.py aggr a$f $I $(n $f) a10 > log_a$f 2>&1 && touch raw/a$f.d14; done
