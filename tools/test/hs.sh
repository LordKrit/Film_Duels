# hs.sh seed secs skill player A B [C] : a fight, and what was in it
cd /tmp/simt; TAIL=4000 bash sim2.sh $1 $2 /tmp/simt/h$1.log 1 2 $3 $4 $5 $6 $7 > h$1.txt 2>&1; tail -1 h$1.txt; grep -a "film duel:" h$1.txt | grep -av "npc:" | sed 's/.*film duel: //;s/(.*//' | sort | uniq -c | sort -nr | awk '{n=$1;$1="";printf "%s x%d;",$0,n}'; echo; grep -c "^#" h$1.log
