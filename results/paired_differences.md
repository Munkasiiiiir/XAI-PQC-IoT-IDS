# Paired seed differences (LightGBM minus Random Forest)

Eight paired seeds per dataset/task. Diff = LightGBM - Random Forest on the same seed.

| Dataset | Task | Metric | Mean diff | SD diff | Split interval | LGBM wins |
|---|---|---|---:|---:|---|---:|
| Edge-IIoTset | binary | f1 | -0.0106 | 0.0009 | [-0.0114, -0.0099] | 0/8 |
| Edge-IIoTset | binary | macro_f1 | -0.0237 | 0.0026 | [-0.0258, -0.0215] | 0/8 |
| Edge-IIoTset | multiclass | macro_f1 | -0.0216 | 0.0020 | [-0.0233, -0.0199] | 0/8 |
| ToN-IoT | binary | f1 | +0.0001 | 0.0001 | [+0.0000, +0.0002] | 6/8 |
| ToN-IoT | binary | macro_f1 | +0.0002 | 0.0002 | [+0.0000, +0.0004] | 5/8 |
| ToN-IoT | multiclass | macro_f1 | -0.0831 | 0.0695 | [-0.1411, -0.0250] | 3/8 |
| UNSW-NB15 | binary | f1 | -0.0015 | 0.0006 | [-0.0020, -0.0010] | 0/8 |
| UNSW-NB15 | binary | macro_f1 | +0.0003 | 0.0008 | [-0.0003, +0.0010] | 4/8 |
| UNSW-NB15 | multiclass | macro_f1 | +0.0139 | 0.0059 | [+0.0089, +0.0188] | 8/8 |

Reading: the interval is split-to-split variability on one shared dataset, not a population confidence interval; the eight resamples are not independent. A sign count of 8/8 or 0/8 means the ordering held on every seed.
