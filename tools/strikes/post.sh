# post.sh SET... : onto the skeleton, elbows, checks
for t in "$@";do cd /tmp/duel/w; python3 rt12.py $t > /tmp/fg/log_rt_$t 2>&1; grep "common\|sink" /tmp/fg/log_rt_$t | cut -c1-160; cd /tmp/fg/c; ./refine $t; ./ej3 $t o;done
