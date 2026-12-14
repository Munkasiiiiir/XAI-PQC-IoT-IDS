# Attribution-baseline occlusion (8 seeds)

Each ranking's top-5 features replaced with the training median (numeric) or mode (categorical) on the same 200 alerts per model.

| Dataset / task | Local drop | Local flip | Gain drop | Gain flip | Perm drop | Perm flip | Random drop | Random flip |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ToN-IoT / binary | 0.0150 | 0.009 | 0.0065 | 0.003 | 0.0062 | 0.000 | 0.0106 | 0.006 |
| ToN-IoT / multiclass | 0.9256 | 0.951 | 0.7727 | 0.770 | 0.7100 | 0.725 | 0.2245 | 0.229 |
| UNSW-NB15 / binary | 0.1075 | 0.053 | 0.0101 | 0.015 | 0.0466 | 0.042 | 0.0084 | 0.011 |
| UNSW-NB15 / multiclass | 0.5723 | 0.764 | 0.5239 | 0.686 | 0.5325 | 0.718 | 0.0788 | 0.171 |
| Edge-IIoTset / binary | 0.4707 | 0.550 | 0.3231 | 0.448 | 0.1695 | 0.207 | 0.0091 | 0.013 |
| Edge-IIoTset / multiclass | 0.8429 | 0.946 | 0.6391 | 0.721 | 0.6996 | 0.763 | 0.1229 | 0.147 |

Reading: each global ranking is a fixed top-5, so it is a stronger control than the per-alert random-5 draw. If local SHAP does not beat gain and permutation occlusion, the local claim is not diagnostic.
