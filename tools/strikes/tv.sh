# tv.sh "mv:moves" or evt step out [form base]  : solve a few of the hard moves and show them
cd /tmp/fg; python3 forge.py $1 a_t${6:-1} 900 $4 $5 2>&1 | grep -i "error\|gap\|Trace"; python3 raw.py a_t${6:-1}; N=$(python3 -c "import json;print(json.load(open('/tmp/vp/a_t${6:-1}.json'))['beats'][-1]['t1'])"); bash fv.sh a_t${6:-1} a_t${6:-1} ${7:-0} ${7:-0} 36 $N $2 6 $3
