# doit.sh NAME:who:who:take:from:to:contacts:staff ...  capture, skeleton, comparison
cd /tmp/yp; for t in "$@"; do IFS=: read a b c k f g o s <<< $t; echo "== $a"; python3 fit3.py $a $k $f $g $o $s 1 2>&1 | grep "man\|gap\|scaled\|turned" | cut -c1-200; (cd /tmp/duel/w; python3 rt12.py $a 2>&1 | grep "recoil" | cut -c1-200); python3 cmp.py $a $b $c /tmp/yp/c$a.jpg bin > /dev/null; done
