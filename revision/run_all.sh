#!/bin/bash
# tables (default): regenerate every summary, table and figure plus the manuscript and supplement from the stored raw outputs.
# full: repeat every experiment first. Needs the three raw CSV files, RXIDS_PQ (see setup_pqc.sh) and an otherwise idle machine for the timing stage.
set -e; cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RXTIER=MIN
if [ "${1:-tables}" = full ]; then
  [ -d stored ] || { mkdir stored; for x in res pred tim boot.json pc_boot.json cost23.json; do [ ! -e $x ] || mv $x stored/; done; }   # keep the published outputs; rerunning this command resumes
  mkdir -p res pred tim/m tim/s
  python3 prepare_data.py; python3 stamps.py; python3 light.py
  two(){ rm -f res/*.lock; python3 $1 & A=$!; sleep 2; python3 $1 & B=$!; wait $A; wait $B; }   # about 5 GB of RAM for two workers
  two jobs.py; two jobs2.py; two jobs3.py; two 'jobs4.py O K T8 M N R'; python3 jobs5.py; python3 freshsplit.py 42 123 2024 7 13 19 2025 2026; two jobs6.py; python3 boot.py; python3 manifests.py
  python3 tprep.py; for i in 0 1 2 3 4 5 6 7 8 9; do python3 pqc.py $i; python3 tses.py $i; done; python3 mem.py; python3 mem_rf.py; python3 tbase.py; python3 tprep11.py; bash timings4.sh; python3 cost23.py; bash timings6.sh; bash timings7.sh
fi
bash build.sh out
