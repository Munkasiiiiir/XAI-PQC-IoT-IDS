#!/bin/bash
# Resource-capped host, compiled scoring and envelope-size timings. Run on an idle machine as root (Linux cgroup v1). Instruction counts are separate: armsrc/README.md
set -e; cd "$(dirname "$0")"
[ -e tim/ct.ok ] || { python3 ctree.py build || exit 1; touch tim/ct.ok; }
for i in $(seq 0 9); do [ -e tim/cap_0$i.json ] || python3 cap.py cpu $i; [ -e tim/ct_0$i.json ] || python3 ctree.py run $i; [ -e tim/kenv_0$i.json ] || python3 kenv.py $i; done
[ -e tim/capmem.ok ] || { python3 cap.py mem; touch tim/capmem.ok; }
