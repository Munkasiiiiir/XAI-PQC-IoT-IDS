# Paired seed differences (LightGBM minus Random Forest)

Eight paired seeds per dataset/task. Diff = LightGBM - Random Forest on the same seed.

| Dataset | Task | Metric | Mean diff | SD diff | 95% CI | LGBM wins |
|---|---|---|---:|---:|---|---:|
| Edge-IIoTset | binary | f1 | -0.0106 | 0.0011 | [-0.0115, -0.0097] | 0/8 |
| Edge-IIoTset | binary | macro_f1 | -0.0234 | 0.0029 | [-0.0258, -0.0210] | 0/8 |
| Edge-IIoTset | multiclass | macro_f1 | +0.0015 | 0.0012 | [+0.0004, +0.0025] | 7/8 |
| ToN-IoT | binary | f1 | -0.0000 | 0.0001 | [-0.0001, +0.0001] | 2/8 |
| ToN-IoT | binary | macro_f1 | -0.0000 | 0.0002 | [-0.0002, +0.0001] | 3/8 |
| ToN-IoT | multiclass | macro_f1 | +0.0010 | 0.0021 | [-0.0007, +0.0028] | 4/8 |
| UNSW-NB15 | binary | f1 | -0.0038 | 0.0010 | [-0.0046, -0.0029] | 0/8 |
| UNSW-NB15 | binary | macro_f1 | -0.0028 | 0.0014 | [-0.0040, -0.0016] | 0/8 |
| UNSW-NB15 | multiclass | macro_f1 | +0.0080 | 0.0062 | [+0.0028, +0.0132] | 8/8 |

Reading: interval including zero means the eight seeds do not separate the models on that metric. Multi-class differences are small positive on all three datasets; binary differences favour Random Forest on UNSW-NB15 and Edge-IIoTset.
