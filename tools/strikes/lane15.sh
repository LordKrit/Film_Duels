# lane15.sh a|b
cd /tmp/fg; n(){ case $1 in mk) echo makashi;;dj) echo djemso;;so) echo soresu;;st) echo staff;;m1) echo maul1;;esac; }
w(){ while [ ! -f raw/$1.d14 ]; do sleep 2; done; }
one(){ [ -f raw/$2.s14 ] && return; touch raw/$2.s14; case $4 in makashi|maul1) W=0;I=1900;; *) W=1;I=1250;; esac; WARM=$W python3 forge.py $1 $2 $I $4 $5 > log_$2 2>&1 && touch raw/$2.d14; }
P=$(pgrep -f "forge.py $2 $3"); while [ -n "$P" ] && kill -0 $P 2>/dev/null; do sleep 2; done; grep -q "^touch gap" log_$3 && touch raw/$3.d14
if [ $1 = a ]; then for f in st mk dj so m1; do one all q$f 0 $(n $f) q10; done; for f in m1 so dj mk st; do one aggr a$f 0 $(n $f) a10; one hits h$f 0 $(n $f) h10; done;  for f in m1 so dj mk st; do w r10; one sides r$f 0 $(n $f) r10; done
else for f in st mk dj so m1; do one hits h$f 0 $(n $f) h10; one aggr a$f 0 $(n $f) a10; done; for f in st mk dj so m1; do w r10; one sides r$f 0 $(n $f) r10; done; for f in m1 so dj mk; do one all q$f 0 $(n $f) q10; done; fi
