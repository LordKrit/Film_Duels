cd /tmp/simt; for m in ${M:-4 5 6 7}; do for k in ${K:-0 1 2 3}; do for s in $(seq ${1:-1} ${2:-6}); do bash sim.sh "$((s*7+k)) $m 120 25 1 $k" | tail -1; done | python3 -c "
import sys,re
a=[list(map(int,re.search(r'hits on (\d+) (\d+), dead (\d+) (\d+), trouble (\d+)',l).groups())) for l in sys.stdin if 'hits on' in l];n=len(a)*2;t=[sum(x[i] for x in a) for i in range(5)]
print({4:'same line',5:'holds block',6:'varied',7:'dodger'}[$m].ljust(12),'difficulty $k','hits/min on player %.1f on him %.1f'%(t[0]/n,t[1]/n),'share %.0f%%'%(100*t[1]/max(1,t[0]+t[1])),'deaths %d:%d'%(t[2],t[3]),'trouble',t[4])"; done; done
