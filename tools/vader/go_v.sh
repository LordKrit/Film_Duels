export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 repair.py 0 > rp0 2>&1 & python3 repair.py 1 > rp1 2>&1 & wait
grep -h "round\|his strikes\|left at" rp0 rp1; tail -n1 rp0 rp1 | grep -i error
