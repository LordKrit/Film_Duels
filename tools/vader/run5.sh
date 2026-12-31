exec 9>/tmp/fg/lock; flock -n 9 || { echo already running; exit 1; }
cd /tmp/fg; bash run4.sh
python3 bout.py /tmp/simt/v4/b_obiwan_1.log obiwan Obiwan_Exile 5000 30000 q1.mp4 "Vader against Obi-Wan   |   fought by the game code, sizes as in the game" > q1.log 2>&1
python3 bout.py /tmp/simt/v4/b_luke_1.log luke luke_rotj 5000 27000 q2.mp4 "Vader against Luke   |   fought by the game code, sizes as in the game" > q2.log 2>&1
echo ok > q.done
