cd /tmp/fg; for f in "$@";do case $f in mk) n=makashi;;dj) n=djemso;;so) n=soresu;;st) n=staff;;m1) n=maul1;;esac
for x in "hits h 2600" "sides r 3300" "all q 3300";do set -- $x; [ -f raw/$2$f.done ] || { python3 forge.py $1 $2$f $3 $n ${2}10 > log_$2$f 2>&1 && touch raw/$2$f.done; };done;done
