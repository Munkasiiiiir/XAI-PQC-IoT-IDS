# Deletion curves: local-SHAP order vs random order (8 seeds)

| Dataset / task | Local AUC drop | Random AUC drop | Gap | Local drop@10 | Random drop@10 |
|---|---:|---:|---:|---:|---:|
| ToN-IoT / binary | 0.0074 | 0.0140 | -0.0066 | 0.0020 | 0.0190 |
| ToN-IoT / multiclass | 0.8501 | 0.4534 | +0.3967 | 0.9053 | 0.3080 |
| UNSW-NB15 / binary | 0.2106 | 0.0568 | +0.1538 | 0.1840 | 0.0243 |
| UNSW-NB15 / multiclass | 0.6119 | 0.2954 | +0.3165 | 0.6550 | 0.2008 |
| Edge-IIoTset / binary | 0.4881 | 0.0914 | +0.3967 | 0.5271 | 0.0319 |
| Edge-IIoTset / multiclass | 0.7788 | 0.3444 | +0.4344 | 0.8129 | 0.2460 |

AUC drop is the k-averaged predicted-class probability drop over k=1,3,5,10,20,30.
Positive gap means local SHAP order removes decision-critical features faster than random.
