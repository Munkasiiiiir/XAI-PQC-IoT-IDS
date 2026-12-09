# Research strengthening summary

Post-hoc analyses on saved models and ledgers (no retraining).

## R2 Binary operational analysis (LightGBM, 8-seed mean ± SD)

| Dataset | ROC AUC | PR AUC | ECE | TPR@FPR0.1% | TPR@FPR1% |
|---|---:|---:|---:|---:|---:|
| ToN-IoT | 0.9999 ± 0.0000 | 1.0000 ± 0.0000 | 0.0010 ± 0.0002 | 0.991 ± 0.004 | 1.000 ± 0.000 |
| UNSW-NB15 | 0.9923 ± 0.0003 | 0.9958 ± 0.0001 | 0.0179 ± 0.0009 | 0.822 ± 0.015 | 0.905 ± 0.002 |
| Edge-IIoTset | 0.9923 ± 0.0003 | 0.9985 ± 0.0001 | 0.0405 ± 0.0011 | 0.860 ± 0.002 | 0.890 ± 0.002 |

## R3 Top confusions for weak classes (row-normalised, seed-averaged)

### ToN-IoT
- mitm: recall 0.868; predicted as: dos 0.042, password 0.028, normal 0.022
- xss: recall 0.926; predicted as: ransomware 0.058, injection 0.011, ddos 0.004
- ransomware: recall 0.975; predicted as: xss 0.025, injection 0.000, scanning 0.000

### UNSW-NB15
- backdoor: recall 0.181; predicted as: dos 0.408, analysis 0.362, exploits 0.024
- analysis: recall 0.145; predicted as: backdoor 0.469, dos 0.293, normal 0.081
- dos: recall 0.343; predicted as: backdoor 0.385, analysis 0.147, exploits 0.096
- worms: recall 0.682; predicted as: exploits 0.221, shellcode 0.029, generic 0.025

### Edge-IIoTset
- fingerprinting: recall 0.772; predicted as: port_scanning 0.128, ddos_http 0.081, uploading 0.019
- uploading: recall 0.630; predicted as: ddos_http 0.128, port_scanning 0.070, fingerprinting 0.050
- ddos_http: recall 0.811; predicted as: fingerprinting 0.064, sql_injection 0.052, uploading 0.029
- sql_injection: recall 0.749; predicted as: ddos_http 0.096, password 0.056, xss 0.031

## R4 Alert-path budget, detect -> explain -> sign (ms, 8-seed means)

| Dataset | Task | Inference | TreeSHAP | ML-DSA sign | Total | SHAP share |
|---|---|---:|---:|---:|---:|---:|
| ToN-IoT | binary | 0.025 | 3.50 | 12.44 | 15.97 | 21.9% |
| ToN-IoT | multiclass | 0.321 | 30.34 | 12.44 | 43.11 | 70.4% |
| UNSW-NB15 | binary | 0.013 | 4.40 | 12.44 | 16.86 | 26.1% |
| UNSW-NB15 | multiclass | 0.242 | 44.45 | 12.44 | 57.13 | 77.8% |
| Edge-IIoTset | binary | 0.013 | 2.59 | 12.44 | 15.05 | 17.2% |
| Edge-IIoTset | multiclass | 0.369 | 30.27 | 12.44 | 43.09 | 70.3% |
