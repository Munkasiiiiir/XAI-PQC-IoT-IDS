# Deletion curves: local-SHAP order vs random order (8 seeds)

| Dataset / task | Local AUC drop | Random AUC drop | Gap | Local drop@10 | Random drop@10 |
|---|---:|---:|---:|---:|---:|
| ToN-IoT / binary | 0.0061 | 0.0127 | -0.0066 | 0.0014 | 0.0197 |
| ToN-IoT / multiclass | 0.8604 | 0.5186 | +0.3417 | 0.9053 | 0.4027 |
| UNSW-NB15 / binary | 0.2112 | 0.0529 | +0.1583 | 0.1854 | 0.0222 |
| UNSW-NB15 / multiclass | 0.6123 | 0.2826 | +0.3297 | 0.6441 | 0.1813 |
| Edge-IIoTset / binary | 0.4993 | 0.0877 | +0.4116 | 0.5331 | 0.0303 |
| Edge-IIoTset / multiclass | 0.8016 | 0.3551 | +0.4465 | 0.8392 | 0.2441 |

AUC drop is the k-averaged predicted-class probability drop over k=1,3,5,10,20,30.
Positive gap means local SHAP order removes decision-critical features faster than random.
