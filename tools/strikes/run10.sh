cd /tmp/fg
for x in "hits h10 3600" "sides r10 4600" "all q10 4600";do set -- $x; python3 forge.py $1 $2 $3 > log_$2 2>&1; (cd /tmp/duel/w; python3 rt.py $2 > /tmp/fg/log_rt_$2 2>&1); (cd c; ./refine $2; ./pro $2 out; ./check $2 out) > log_c_$2 2>&1; done
echo done > run10.done
