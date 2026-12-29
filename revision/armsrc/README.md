# Instruction counts

1. `bash armsrc/build.sh` builds QEMU with its instruction-count plugin, OpenSSL 3.5.5 for 64-bit Arm and the C harnesses in `$RXIDS_ARM` (default `~/arm`).
2. `python3 armsrc/export.py` writes the stored seed-42 models and 200 alerts each as plain files (run `tprep.py` first, it creates `tim/m/`).
3. `python3 armsrc/icount.py` counts instructions with Callgrind (x86-64) and QEMU (64-bit Arm, Cortex-A72 model) and writes `icount.json`.

A count is (run with N operations - run with none) / N. Signing counts vary slightly between runs because ML-DSA repeats a random number of attempts. The counts say nothing about cache misses, clock rate or energy. They are not device timings.
