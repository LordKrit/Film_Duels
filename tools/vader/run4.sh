cd /tmp/fg; export OWN=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
bash go_v.sh > go.log 2>&1; bash vrt2.sh vader_kenobi > r1.log 2>&1
(python3 sneak.py 0 > sn0 2>&1 & python3 sneak.py 1 > sn1 2>&1 & wait)
bash vrt2.sh vader_kenobi > r2.log 2>&1; bash post.sh vader_kenobi > p2.log 2>&1; echo ok > r4.done
rm -f r5.done; bash vrt2.sh agen_kolar > a1.log 2>&1; bash post.sh agen_kolar > ap.log 2>&1; python3 exportv.py > exp.log 2>&1; python3 gap.py > gap.log 2>&1; echo ok > r5.done
