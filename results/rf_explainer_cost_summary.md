# Paired LightGBM vs Random-Forest TreeSHAP cost (seed 42, ToN-IoT, 200 alerts)

Both explainers were timed in one process on the same alert rows, alternating order between repeats, so the ratios are insensitive to session load. Random-Forest trees are shared across classes, so it has no single-class number; its all-class cost is compared both with LightGBM all-class (like for like) and with the alerted-class attribution the alert path actually needs. Absolute values remain host-dependent.

| Task | K | LGBM alerted (ms) | LGBM all (ms) | RF all (ms) | RF / LGBM all | RF / LGBM alerted |
|---|---:|---:|---:|---:|---:|---:|
| binary | 1 | 2.28 | 2.28 | 66.69 | 29.2x | 29.2x |
| multiclass | 10 | 2.16 | 21.89 | 474.30 | 21.3x | 215.4x |

| Task | LGBM trees | LGBM leaves/tree | RF trees | RF nodes/tree | LGBM infer (ms) | RF infer (ms) |
|---|---:|---:|---:|---:|---:|---:|
| binary | 300 | 63 | 200 | 1041 | 0.0213 | 0.0077 |
| multiclass | 4000 | 59 | 250 | 4758 | 0.1912 | 0.0153 |

- binary: per-repeat RF/LGBM-all ratio 29.24 (SD 0.71); RF/alerted 29.24 (SD 0.71); alert order [True, False, True].
- multiclass: per-repeat RF/LGBM-all ratio 21.32 (SD 2.95); RF/alerted 215.40 (SD 32.30); alert order [True, False, True].
