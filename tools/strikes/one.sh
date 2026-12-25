cd /tmp/fg; python3 forge.py $1 $2 ${3:-3600} 2>&1 | grep -v "^{" | tail -3; cd /tmp/duel/w; python3 rt.py $2 2>&1 | grep -o "wrist bend.*"; cd /tmp/fg/c; ./refine $2; ./pro $2 out
