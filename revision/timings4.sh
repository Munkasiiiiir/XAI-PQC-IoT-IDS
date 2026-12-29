# items 11 and 7: run alone on an idle machine; skips sessions already saved
cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for i in 0 1 2 3 4 5 6 7 8 9; do [ -s tim/af_0$i.json ] || RXM=tim/m11 RXO=af python3 tses.py $i || exit 1; echo af $i; done
python3 tthread.py && echo TIMINGS4 DONE
