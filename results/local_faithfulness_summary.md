# Local-alert TreeSHAP occlusion (8 seeds)

Per-alert top-5 features replaced with the training median (numeric) or training mode (ordinal-encoded categorical), compared with a per-alert random-5 control and a fixed global top-5 on the same alerts.

| Dataset / task | Local drop | Local flip | Random-5 drop | Random-5 flip | Global drop | Global flip |
|---|---:|---:|---:|---:|---:|---:|
| ToN-IoT / binary | 0.03397 ± 0.02124 | 0.019 | 0.00531 ± 0.00348 | 0.004 | 0.00720 | 0.001 |
| ToN-IoT / multiclass | 0.89654 ± 0.01605 | 0.904 | 0.16577 ± 0.02662 | 0.162 | 0.85400 | 0.871 |
| UNSW-NB15 / binary | 0.10249 ± 0.01782 | 0.049 | 0.00901 ± 0.00355 | 0.012 | 0.09471 | 0.018 |
| UNSW-NB15 / multiclass | 0.56939 ± 0.02589 | 0.771 | 0.08355 ± 0.01756 | 0.183 | 0.49360 | 0.647 |
| Edge-IIoTset / binary | 0.46346 ± 0.01884 | 0.541 | 0.01058 ± 0.00553 | 0.013 | 0.32976 | 0.380 |
| Edge-IIoTset / multiclass | 0.81611 ± 0.02068 | 0.941 | 0.11493 ± 0.01709 | 0.155 | 0.62455 | 0.729 |

Reading: the fair control for local relevance is the per-alert random-5 occlusion, not the fixed global top-5 (choosing each alert's own top-5 makes local>global expected by construction). Larger local than random-5 drop/flip indicates the per-alert attributions rank decision-critical features above chance. Report as measured; do not upgrade global-ranking claims unless the data support it.
