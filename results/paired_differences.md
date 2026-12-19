# Paired seed differences (LightGBM minus Random Forest)

Eight paired seeds per dataset/task. Diff = LightGBM - Random Forest on the same seed.

| Dataset | Task | Metric | Mean diff | SD diff | NB interval | p (NB) | LGBM wins |
|---|---|---|---:|---:|---|---:|---:|
| Edge-IIoTset | binary | f1 | -0.0106 | 0.0009 | [-0.0111, -0.0102] | 0.0000 | 0/8 |
| Edge-IIoTset | binary | macro_f1 | -0.0237 | 0.0026 | [-0.0250, -0.0224] | 0.0000 | 0/8 |
| Edge-IIoTset | multiclass | macro_f1 | -0.0216 | 0.0020 | [-0.0227, -0.0206] | 0.0000 | 0/8 |
| ToN-IoT | binary | f1 | +0.0001 | 0.0001 | [+0.0001, +0.0002] | 0.0004 | 6/8 |
| ToN-IoT | binary | macro_f1 | +0.0002 | 0.0002 | [+0.0001, +0.0003] | 0.0114 | 5/8 |
| ToN-IoT | multiclass | macro_f1 | -0.0831 | 0.0695 | [-0.1186, -0.0475] | 0.0009 | 3/8 |
| UNSW-NB15 | binary | f1 | -0.0015 | 0.0006 | [-0.0018, -0.0012] | 0.0000 | 0/8 |
| UNSW-NB15 | binary | macro_f1 | +0.0003 | 0.0008 | [-0.0001, +0.0007] | 0.0840 | 4/8 |
| UNSW-NB15 | multiclass | macro_f1 | +0.0139 | 0.0059 | [+0.0108, +0.0169] | 0.0000 | 8/8 |

Reading: the interval and p-value use the Nadeau-Bengio correction for eight overlapping resamples of one shared dataset, so they are not population confidence intervals; a naive t interval over the same differences is narrower. A sign count of 8/8 or 0/8 means the ordering held on every seed.
