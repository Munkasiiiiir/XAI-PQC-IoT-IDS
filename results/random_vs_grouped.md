# Random versus grouped split (8 seeds, mean +/- SD)

Random split from `_pre_grouped_archive/results/findings_all.json`; grouped split
from `results/findings_all.json`. Multi-class metric is macro-F1; binary is F1.
Same seeds and hyperparameters; only the split changed.

| Dataset | Task | Model | Random | Grouped | Change |
|---|---|---|---:|---:|---:|
| ToN-IoT | binary | LightGBM | 0.9987 +/- 0.0001 | 0.9976 +/- 0.0004 | -0.0010 |
| ToN-IoT | binary | Random Forest | 0.9987 +/- 0.0001 | 0.9975 +/- 0.0004 | -0.0011 |
| ToN-IoT | multiclass | LightGBM | 0.9543 +/- 0.0016 | 0.8192 +/- 0.0016 | -0.1351 |
| ToN-IoT | multiclass | Random Forest | 0.9533 +/- 0.0014 | 0.9023 +/- 0.0701 | -0.0510 |
| UNSW-NB15 | binary | LightGBM | 0.9577 +/- 0.0008 | 0.9559 +/- 0.0004 | -0.0019 |
| UNSW-NB15 | binary | Random Forest | 0.9615 +/- 0.0008 | 0.9574 +/- 0.0006 | -0.0041 |
| UNSW-NB15 | multiclass | LightGBM | 0.5927 +/- 0.0077 | 0.6238 +/- 0.0054 | +0.0311 |
| UNSW-NB15 | multiclass | Random Forest | 0.5847 +/- 0.0091 | 0.6099 +/- 0.0073 | +0.0252 |
| Edge-IIoTset | binary | LightGBM | 0.9695 +/- 0.0008 | 0.9696 +/- 0.0008 | +0.0001 |
| Edge-IIoTset | binary | Random Forest | 0.9801 +/- 0.0005 | 0.9802 +/- 0.0005 | +0.0001 |
| Edge-IIoTset | multiclass | LightGBM | 0.8312 +/- 0.0015 | 0.8488 +/- 0.0018 | +0.0175 |
| Edge-IIoTset | multiclass | Random Forest | 0.8297 +/- 0.0014 | 0.8704 +/- 0.0025 | +0.0406 |
