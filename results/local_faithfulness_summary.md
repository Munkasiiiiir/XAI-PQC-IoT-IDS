# Local-alert TreeSHAP occlusion (8 seeds)

Per-alert top-5 features replaced with training medians, compared with global top-5 occlusion on the same alerts.

| Dataset / task | Local drop | Local flip | Global drop | Global flip |
|---|---:|---:|---:|---:|
| ToN-IoT / binary | 0.03933 ± 0.02220 | 0.016 | 0.00753 | 0.000 |
| ToN-IoT / multiclass | 0.93236 ± 0.01184 | 0.964 | 0.88797 | 0.913 |
| UNSW-NB15 / binary | 0.10249 ± 0.01782 | 0.049 | 0.09471 | 0.018 |
| UNSW-NB15 / multiclass | 0.56939 ± 0.02589 | 0.771 | 0.49360 | 0.647 |
| Edge-IIoTset / binary | 0.46346 ± 0.01884 | 0.541 | 0.32976 | 0.380 |
| Edge-IIoTset / multiclass | 0.81611 ± 0.02068 | 0.941 | 0.62455 | 0.729 |

Reading: larger local than global drop/flip indicates per-alert attributions identify decision-critical features for those alerts. Report as measured; do not upgrade global-ranking claims unless the data support it.
