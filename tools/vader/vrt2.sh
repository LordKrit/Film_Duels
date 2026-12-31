export ARMSTEP=10 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
m=${1:-vader_kenobi}
python3 -c "import vrt;vrt.run(0,'$m')" > lr0 2>&1 & python3 -c "import vrt;vrt.run(1,'$m')" > lr1 2>&1 & wait
grep -hv "grip\|^left" lr0 lr1
