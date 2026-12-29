#!/bin/bash
# Short quota periods, session-only signing and batch-size timings. Run on an idle machine as root (Linux cgroup v1).
set -e; cd "$(dirname "$0")"
for i in 0 1 2 3 4 5 6 7 8 9; do for p in "sesauth sauth" "batchlin blin" "cap2 capp"; do set -- $p; [ -e tim/$2_0$i.json ] || python3 $1.py $i; done; done
