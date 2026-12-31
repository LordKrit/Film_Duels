m=${1:-vader_kenobi}
for w in 0 1;do python3 br_only.py $w $m;python3 touchback.py $w $m;done | grep -v "grip\|^left"
