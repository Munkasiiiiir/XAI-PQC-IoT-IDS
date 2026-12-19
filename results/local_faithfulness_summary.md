# Local-alert TreeSHAP occlusion (8 seeds)

Per-alert top-5 features replaced with the training median (numeric) or training mode (ordinal-encoded categorical), compared with a per-alert random-5 control and a fixed global top-5 on the same alerts.

| Dataset / task | Local drop | Local flip | Random-5 drop | Random-5 flip | Global drop | Global flip |
|---|---:|---:|---:|---:|---:|---:|
| ToN-IoT / binary | 0.01498 ± 0.01294 | 0.009 | 0.01057 ± 0.00564 | 0.006 | 0.00245 | 0.001 |
| ToN-IoT / multiclass | 0.92564 ± 0.02126 | 0.951 | 0.22450 ± 0.02632 | 0.229 | 0.87376 | 0.891 |
| UNSW-NB15 / binary | 0.10746 ± 0.04631 | 0.053 | 0.00841 ± 0.00621 | 0.011 | 0.09751 | 0.026 |
| UNSW-NB15 / multiclass | 0.57228 ± 0.03307 | 0.764 | 0.07876 ± 0.01912 | 0.171 | 0.51323 | 0.680 |
| Edge-IIoTset / binary | 0.47069 ± 0.02653 | 0.550 | 0.00908 ± 0.00529 | 0.013 | 0.32626 | 0.382 |
| Edge-IIoTset / multiclass | 0.84285 ± 0.01952 | 0.946 | 0.12293 ± 0.02990 | 0.147 | 0.62717 | 0.713 |

Reading: the fair control for local relevance is the per-alert random-5 occlusion, not the fixed global top-5 (choosing each alert's own top-5 makes local>global expected by construction). Larger local than random-5 drop/flip indicates the per-alert attributions rank decision-critical features above chance. Report as measured; do not upgrade global-ranking claims unless the data support it.
