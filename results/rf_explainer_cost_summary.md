# Paired LightGBM vs Random-Forest TreeSHAP cost (seed 42, ToN-IoT, 200 alerts)

Both explainers were timed in one process on the same alert rows, alternating order between repeats, so the ratios are insensitive to session load. Random-Forest trees are shared across classes, so it has no single-class number; its all-class cost is compared both with LightGBM all-class (like for like) and with the alerted-class attribution the alert path actually needs. Absolute values remain host-dependent.

| Task | K | LGBM alerted (ms) | LGBM all (ms) | RF all (ms) | RF / LGBM all | RF / LGBM alerted |
|---|---:|---:|---:|---:|---:|---:|
| binary | 1 | 2.66 | 2.66 | 70.31 | 26.7x | 26.7x |
| multiclass | 10 | 1.92 | 22.20 | 374.32 | 16.9x | 195.6x |

| Task | LGBM trees | LGBM leaves/tree | RF trees | RF nodes/tree | LGBM infer (ms) | RF infer (ms) |
|---|---:|---:|---:|---:|---:|---:|
| binary | 300 | 63 | 200 | 1043 | 0.0196 | 0.0067 |
| multiclass | 4000 | 59 | 250 | 4771 | 0.2353 | 0.0112 |

- binary: per-repeat RF/LGBM-all ratio 26.66 (SD 2.97); RF/alerted 26.66 (SD 2.97); alert order [True, False, True].
- multiclass: per-repeat RF/LGBM-all ratio 16.88 (SD 0.77); RF/alerted 195.56 (SD 8.76); alert order [True, False, True].
